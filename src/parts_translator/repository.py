from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Union

from .models import PartRecord


class TranslationConflict(Exception):
    pass


class PartsRepository:
    def __init__(self, database_path: Union[str, Path]) -> None:
        self.database_path = str(database_path)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database_path)

    def initialize_database(self, schema_sql: str, seed_sql: Optional[str] = None) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            connection.executescript(schema_sql)
            if seed_sql:
                existing_count = connection.execute(
                    "SELECT COUNT(*) FROM parts_catalog"
                ).fetchone()[0]
                if existing_count == 0:
                    connection.executescript(seed_sql)
            connection.commit()
        finally:
            connection.close()

    def get_pending_parts(self, limit: int = 50) -> List[PartRecord]:
        connection = self._connect()
        try:
            rows = connection.execute(
                """
                SELECT id, part_number, description_en, description_fr, translation_status
                FROM parts_catalog
                WHERE translation_status = 'pending'
                ORDER BY id
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        finally:
            connection.close()

        return [
            PartRecord(
                id=row[0],
                part_number=row[1],
                description_en=row[2],
                description_fr=row[3],
                translation_status=row[4],
            )
            for row in rows
        ]

    def update_translations(self, translations, provider: str, model_id: str,
                            revision: str, provenance: str) -> None:
        """Commit the entire batch and its provenance atomically; reject stale rows."""
        connection = self._connect()
        try:
            with connection:
                for part, description_fr in translations:
                    cursor = connection.execute(
                        """UPDATE parts_catalog SET description_fr = ?, translation_status = 'translated'
                           WHERE id = ? AND translation_status = 'pending' AND description_en = ?
                           AND description_fr IS ?""",
                        (description_fr, part.id, part.description_en, part.description_fr),
                    )
                    if cursor.rowcount != 1:
                        raise TranslationConflict("Part changed")
                    connection.execute(
                        """INSERT INTO translation_audit
                           (part_id, description_en, description_fr, provider, model_id, model_revision, provenance)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (part.id, part.description_en, description_fr, provider, model_id, revision, provenance),
                    )
        finally:
            connection.close()
