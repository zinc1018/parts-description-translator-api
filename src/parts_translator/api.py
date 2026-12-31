from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import SCHEMA_PATH, SEED_PATH, Settings
from .repository import PartsRepository, TranslationConflict
from .translator import HuggingFaceTranslator, MockFrenchTranslator, TranslationError
from .workflow import TranslationWorkflow


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(title="Parts Description Translator API")
    translator = (
        HuggingFaceTranslator(settings.hf_endpoint, settings.hf_token, settings.model_revision)
        if settings.provider == "huggingface" else MockFrenchTranslator()
    )
    repository = PartsRepository(settings.database_path)
    repository.initialize_database(
        schema_sql=SCHEMA_PATH.read_text(encoding="utf-8"),
        seed_sql=SEED_PATH.read_text(encoding="utf-8") if settings.environment == "development" else None,
    )
    workflow = TranslationWorkflow(repository, translator, allow_mock_write=settings.allow_mock_write)
    bearer = HTTPBearer(auto_error=False)

    def role(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> str:
        received = credentials.credentials.encode("utf-8") if credentials else b""
        if received:
            if settings.writer_token and secrets.compare_digest(received, settings.writer_token.encode()):
                return "writer"
            if settings.reader_token and secrets.compare_digest(received, settings.reader_token.encode()):
                return "reader"
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})

    def require_writer(current_role: str = Depends(role)):
        if current_role != "writer":
            raise HTTPException(403, "Write permission required")
        if settings.provider == "mock" and not settings.allow_mock_write:
            raise HTTPException(403, "Mock write-back disabled")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/parts/pending", dependencies=[Depends(role)])
    def pending_parts(limit: int = Query(default=10, ge=1, le=100)):
        return repository.get_pending_parts(limit=limit)

    @app.post("/translate/preview", dependencies=[Depends(role)])
    def preview_translation(limit: int = Query(default=10, ge=1, le=100)):
        try:
            items = workflow.preview(limit=limit)
        except TranslationError:
            raise HTTPException(502, "Translation provider unavailable or returned invalid data") from None
        return {"count": len(items), "items": items}

    @app.post("/translate/run", dependencies=[Depends(require_writer)])
    def run_translation(limit: int = Query(default=10, ge=1, le=100)):
        try:
            return workflow.run(limit=limit)
        except TranslationError:
            raise HTTPException(502, "Translation provider unavailable or returned invalid data") from None
        except TranslationConflict:
            raise HTTPException(409, "Parts changed concurrently; preview again") from None

    return app


app = create_app(Settings.from_env())
