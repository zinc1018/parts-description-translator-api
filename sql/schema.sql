CREATE TABLE IF NOT EXISTS parts_catalog (
    id INTEGER PRIMARY KEY,
    part_number TEXT NOT NULL UNIQUE,
    description_en TEXT NOT NULL,
    description_fr TEXT,
    translation_status TEXT NOT NULL DEFAULT 'pending'
);
