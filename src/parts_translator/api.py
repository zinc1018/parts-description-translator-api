from __future__ import annotations

from typing import Dict, List, Optional, Union

from fastapi import FastAPI, Query

from .config import DEFAULT_DB_PATH, SCHEMA_PATH, SEED_PATH
from .repository import PartsRepository
from .translator import MockFrenchTranslator
from .workflow import TranslationWorkflow


app = FastAPI(title="Parts Description Translator API")

repository = PartsRepository(DEFAULT_DB_PATH)
repository.initialize_database(
    schema_sql=SCHEMA_PATH.read_text(encoding="utf-8"),
    seed_sql=SEED_PATH.read_text(encoding="utf-8"),
)
workflow = TranslationWorkflow(repository, MockFrenchTranslator())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/parts/pending")
def pending_parts(limit: int = Query(default=10, ge=1, le=100)) -> List[Dict[str, Union[str, int, None]]]:
    parts = repository.get_pending_parts(limit=limit)
    return [
        {
            "id": part.id,
            "part_number": part.part_number,
            "description_en": part.description_en,
            "description_fr": part.description_fr,
            "translation_status": part.translation_status,
        }
        for part in parts
    ]


@app.post("/translate/preview")
def preview_translation(limit: int = Query(default=10, ge=1, le=100)) -> dict[str, object]:
    items = workflow.preview(limit=limit)
    return {
        "count": len(items),
        "items": [
            {
                "part_number": item.part_number,
                "description_en": item.description_en,
                "translated_preview": item.translated_preview,
            }
            for item in items
        ],
    }


@app.post("/translate/run")
def run_translation(limit: int = Query(default=10, ge=1, le=100)) -> dict[str, object]:
    summary = workflow.run(limit=limit)
    return {
        "processed": summary.processed,
        "updated": summary.updated,
        "part_numbers": summary.part_numbers,
    }
