"""Fail-closed configuration; never substitute a mock for a live provider."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
SEED_PATH = PROJECT_ROOT / "sql" / "seed.sql"
MODEL_ID = "Helsinki-NLP/opus-mt-en-fr"


@dataclass(frozen=True)
class Settings:
    database_path: Path
    provider: str
    environment: str
    hf_endpoint: str = ""
    hf_token: str = field(default="", repr=False)
    model_revision: str = ""
    reader_token: str = field(default="", repr=False)
    writer_token: str = field(default="", repr=False)
    allow_mock_write: bool = False

    def __post_init__(self):
        if self.environment not in {"development", "production"}:
            raise ValueError("Invalid environment")
        if self.provider not in {"mock", "huggingface"}:
            raise ValueError("Unknown translation provider")
        if self.environment == "production" and self.provider != "huggingface":
            raise ValueError("Production requires huggingface provider")
        for token in (self.reader_token, self.writer_token):
            if token and (len(token) < 32 or not token.isascii() or any(c.isspace() for c in token)):
                raise ValueError("API role tokens must be distinct random ASCII secrets of at least 32 characters")
        if self.reader_token and self.reader_token == self.writer_token:
            raise ValueError("Read and write tokens must differ")
        if self.provider == "huggingface":
            if not self.hf_token or self.hf_token == "your_token_here":
                raise ValueError("Hugging Face token required")
            if self.hf_token in {self.reader_token, self.writer_token}:
                raise ValueError("Inference and API credentials must differ")
            if not self.reader_token or not self.writer_token:
                raise ValueError("Live provider requires read and write API tokens")
            endpoint = urlsplit(self.hf_endpoint)
            if (endpoint.scheme != "https" or not endpoint.hostname
                or not endpoint.hostname.endswith(".endpoints.huggingface.cloud")
                or endpoint.username is not None or endpoint.password is not None
                or endpoint.port not in (None, 443) or endpoint.query or endpoint.fragment
                or endpoint.path not in ("", "/")):
                raise ValueError("Configure an HTTPS Hugging Face dedicated inference endpoint; legacy/router URLs are not accepted")
            if not re.fullmatch(r"[0-9a-f]{40}", self.model_revision):
                raise ValueError("An approved deployed model commit SHA is required")
        if self.allow_mock_write and (self.provider != "mock" or self.environment != "development" or not self.writer_token):
            raise ValueError("Mock write-back is restricted to explicitly authorized development")

    @classmethod
    def from_env(cls):
        load_dotenv(PROJECT_ROOT / ".env", override=False)
        mock_write = os.getenv("PARTS_TRANSLATOR_ALLOW_MOCK_WRITE", "false").lower()
        if mock_write not in {"true", "false"}:
            raise ValueError("Invalid mock write setting")
        return cls(
            database_path=Path(os.getenv("PARTS_TRANSLATOR_DB_PATH", str(PROJECT_ROOT / "data" / "parts_translator.sqlite3"))),
            provider=os.getenv("PARTS_TRANSLATOR_PROVIDER", "mock").lower(),
            environment=os.getenv("PARTS_TRANSLATOR_ENV", "development").lower(),
            hf_endpoint=os.getenv("PARTS_TRANSLATOR_HF_ENDPOINT", ""),
            hf_token=os.getenv("PARTS_TRANSLATOR_HF_TOKEN", ""),
            model_revision=os.getenv("PARTS_TRANSLATOR_MODEL_REVISION", ""),
            reader_token=os.getenv("PARTS_TRANSLATOR_READER_TOKEN", ""),
            writer_token=os.getenv("PARTS_TRANSLATOR_WRITER_TOKEN", ""),
            allow_mock_write=mock_write == "true",
        )
