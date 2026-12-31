import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

# Isolate even the module-level ASGI application from any developer catalog.
with tempfile.TemporaryDirectory() as import_dir, patch(
    "src.parts_translator.config.Settings.from_env"
) as import_settings:
    from src.parts_translator.config import Settings
    import_settings.return_value = Settings(Path(import_dir) / "import.sqlite3", "mock", "development")
    from src.parts_translator.api import create_app
from src.parts_translator.config import Settings
from src.parts_translator.repository import PartsRepository, TranslationConflict
from src.parts_translator.translator import HuggingFaceTranslator, TranslationError

READER = "r" * 40
WRITER = "w" * 40
REVISION = "a" * 40
ENDPOINT = "https://example.us-east-1.aws.endpoints.huggingface.cloud"


def auth(token):
    return {"Authorization": "Bearer " + token}


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "catalog.sqlite3"
        self.settings = Settings(self.path, "mock", "development", reader_token=READER, writer_token=WRITER)

    def live(self):
        return Settings(self.path, "huggingface", "development", ENDPOINT,
                        "test-inference-token", REVISION, READER, WRITER)

    def audit(self):
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT provider, model_revision, provenance FROM translation_audit").fetchall()

    def test_invalid_config(self):
        for changes in (
            {"provider": "typo"}, {"environment": "production"}, {"reader_token": WRITER},
            {"writer_token": "short"}, {"allow_mock_write": True, "writer_token": ""},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.settings, **changes)

    def test_live_required_values_and_legacy_endpoint(self):
        for changes in (
            {"hf_token": ""}, {"hf_token": "your_token_here"}, {"hf_token": WRITER},
            {"model_revision": "main"}, {"reader_token": ""},
            {"hf_endpoint": "https://api-inference.huggingface.co/models/Helsinki-NLP/opus-mt-en-fr"},
            {"hf_endpoint": "https://router.huggingface.co/hf-inference/models/Helsinki-NLP/opus-mt-en-fr"},
            {"hf_endpoint": "https://evil.endpoints.huggingface.cloud.example.org"},
            {"hf_endpoint": "http://example.endpoints.huggingface.cloud"},
            {"hf_endpoint": ENDPOINT + "?secret=abc"},
            {"hf_endpoint": "https://user@example.endpoints.huggingface.cloud"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.live(), **changes)

    def test_read_write_roles_and_mock_blocked(self):
        with TestClient(create_app(self.settings)) as client:
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/parts/pending").status_code, 401)
            self.assertEqual(client.post("/translate/preview", headers=auth("wrong")).status_code, 401)
            self.assertEqual(client.get("/parts/pending", headers=auth(READER)).status_code, 200)
            self.assertEqual(client.post("/translate/preview", headers=auth(READER)).json()["count"], 2)
            self.assertEqual(client.post("/translate/run").status_code, 401)
            self.assertEqual(client.post("/translate/run", headers=auth(READER)).status_code, 403)
            self.assertEqual(client.post("/translate/run", headers=auth(WRITER)).status_code, 403)
            self.assertEqual(self.audit(), [])

    def test_explicit_mock_development_write(self):
        with TestClient(create_app(replace(self.settings, allow_mock_write=True))) as client:
            self.assertEqual(client.post("/translate/run", headers=auth(WRITER)).json()["updated"], 2)
        self.assertEqual(self.audit(), [("mock", "not-applicable", "development-only")] * 2)

    def test_production_does_not_seed(self):
        with TestClient(create_app(replace(self.live(), environment="production"))) as client:
            self.assertEqual(client.get("/parts/pending", headers=auth(READER)).json(), [])

    @patch("src.parts_translator.translator.httpx.post")
    def test_live_write_provenance(self, post):
        post.return_value = httpx.Response(200, json=[{"translation_text": "Joint hydraulique"}])
        with TestClient(create_app(self.live())) as client:
            response = client.post("/translate/run", headers=auth(WRITER))
            self.assertEqual(response.json()["updated"], 2)
        self.assertEqual(self.audit(), [("huggingface", REVISION, "operator-configured; not provider-attested")] * 2)
        self.assertEqual(post.call_args.kwargs["json"].keys(), {"inputs"})
        self.assertFalse(post.call_args.kwargs["follow_redirects"])
        self.assertFalse(post.call_args.kwargs["trust_env"])

    @patch("src.parts_translator.translator.httpx.post")
    def test_upstream_failure_rolls_back_entire_batch(self, post):
        post.side_effect = [httpx.Response(200, json={"translation_text": "Joint"}),
                            httpx.Response(401, text="private details")]
        with TestClient(create_app(self.live())) as client:
            result = client.post("/translate/run", headers=auth(WRITER))
            self.assertEqual(result.status_code, 502)
            self.assertNotIn("private details", result.text)
            self.assertEqual(len(client.get("/parts/pending", headers=auth(READER)).json()), 2)
        self.assertEqual(self.audit(), [])

    def test_stale_row_rolls_back_batch(self):
        create_app(self.settings)
        repo = PartsRepository(self.path)
        parts = repo.get_pending_parts()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE parts_catalog SET description_en = 'changed' WHERE id = ?", (parts[1].id,))
        with self.assertRaises(TranslationConflict):
            repo.update_translations([(p, "Joint") for p in parts], "mock", "mock", "n/a", "test")
        self.assertEqual(len(repo.get_pending_parts()), 2)
        self.assertEqual(self.audit(), [])


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.translator = HuggingFaceTranslator(ENDPOINT, "test-token", REVISION)

    @patch("src.parts_translator.translator.time.sleep")
    @patch("src.parts_translator.translator.httpx.post")
    def test_bounded_retry(self, post, sleep):
        post.side_effect = [httpx.Response(429, headers={"Retry-After": "2"}),
                            httpx.ConnectTimeout("timeout"),
                            httpx.Response(200, json={"translation_text": "Joint"})]
        self.assertEqual(self.translator.translate("Seal"), "Joint")
        self.assertEqual(post.call_count, 3)
        self.assertEqual(sleep.call_args_list[0].args, (2.0,))

    @patch("src.parts_translator.translator.time.sleep")
    @patch("src.parts_translator.translator.httpx.post")
    def test_retry_exhaustion_and_defer(self, post, sleep):
        post.return_value = httpx.Response(503)
        with self.assertRaises(TranslationError):
            self.translator.translate("Seal")
        self.assertEqual(post.call_count, 3)
        post.reset_mock()
        sleep.reset_mock()
        post.return_value = httpx.Response(429, headers={"Retry-After": "120"})
        with self.assertRaises(TranslationError):
            self.translator.translate("Seal")
        post.assert_called_once()
        sleep.assert_not_called()

    @patch("src.parts_translator.translator.httpx.post")
    def test_no_retry_for_auth_redirect_or_ambiguous_timeout(self, post):
        for value in (httpx.Response(401), httpx.Response(302), httpx.ReadTimeout("timeout")):
            with self.subTest(value=value):
                post.reset_mock()
                post.side_effect = [value]
                with self.assertRaises(TranslationError):
                    self.translator.translate("Seal")
                post.assert_called_once()

    @patch("src.parts_translator.translator.httpx.post")
    def test_invalid_responses(self, post):
        for data in ([], {"translation_text": ""}, {"translation_text": 123}, {"translation_text": "[FR] Seal"}, {"error": "failed"}):
            post.return_value = httpx.Response(200, json=data)
            with self.assertRaises(TranslationError):
                self.translator.translate("Seal")
        post.return_value = httpx.Response(200, text="not JSON")
        with self.assertRaises(TranslationError):
            self.translator.translate("Seal")
