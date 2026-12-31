import tempfile
import unittest
from pathlib import Path

from src.parts_translator.repository import PartsRepository
from src.parts_translator.translator import MockFrenchTranslator
from src.parts_translator.workflow import TranslationWorkflow


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_SQL = (PROJECT_ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
SEED_SQL = (PROJECT_ROOT / "sql" / "seed.sql").read_text(encoding="utf-8")


class WorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "parts.sqlite3"
        self.repository = PartsRepository(self.database_path)
        self.repository.initialize_database(SCHEMA_SQL, SEED_SQL)
        self.workflow = TranslationWorkflow(self.repository, MockFrenchTranslator(), allow_mock_write=True)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_preview_returns_pending_parts(self) -> None:
        preview_items = self.workflow.preview(limit=5)

        self.assertEqual(len(preview_items), 2)
        self.assertEqual(preview_items[0].translated_preview, "[FR] Hydraulic pressure hose assembly")

    def test_run_updates_pending_parts(self) -> None:
        summary = self.workflow.run(limit=5)
        pending_after = self.repository.get_pending_parts(limit=10)

        self.assertEqual(summary.processed, 2)
        self.assertEqual(summary.updated, 2)
        self.assertEqual(len(pending_after), 0)


if __name__ == "__main__":
    unittest.main()
