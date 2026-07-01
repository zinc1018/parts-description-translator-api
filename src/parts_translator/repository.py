from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Union

from .models import PartRecord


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

    def update_translation(self, part_id: int, description_fr: str) -> None:
        connection = self._connect()
        try:
            connection.execute(
                """
                UPDATE parts_catalog
                SET description_fr = ?, translation_status = 'translated'
                WHERE id = ?
                """,
                (description_fr, part_id),
            )
            connection.commit()
        finally:
            connection.close()
