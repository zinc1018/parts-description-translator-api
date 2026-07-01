from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = Path(os.getenv("PARTS_TRANSLATOR_DB_PATH", str(PROJECT_ROOT / "data" / "parts_translator.sqlite3")))
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
SEED_PATH = PROJECT_ROOT / "sql" / "seed.sql"
TRANSLATOR_PROVIDER = os.getenv("PARTS_TRANSLATOR_PROVIDER", "mock").lower()
HF_ENDPOINT = os.getenv("PARTS_TRANSLATOR_HF_ENDPOINT", "")
HF_TOKEN = os.getenv("PARTS_TRANSLATOR_HF_TOKEN", "")
