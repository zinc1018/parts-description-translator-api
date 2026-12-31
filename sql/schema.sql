CREATE TABLE IF NOT EXISTS parts_catalog (
    id INTEGER PRIMARY KEY,
    part_number TEXT NOT NULL UNIQUE,
    description_en TEXT NOT NULL,
    description_fr TEXT,
    translation_status TEXT NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS translation_audit (
    id INTEGER PRIMARY KEY,
    part_id INTEGER NOT NULL,
    description_en TEXT NOT NULL,
    description_fr TEXT NOT NULL,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    model_revision TEXT NOT NULL,
    provenance TEXT NOT NULL,
    translated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (part_id) REFERENCES parts_catalog(id)
);
