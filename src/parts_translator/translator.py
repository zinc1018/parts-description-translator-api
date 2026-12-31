from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

import httpx

from .config import MODEL_ID


class TranslationError(Exception):
    """Sanitized upstream failure; no token, payload or response body."""


class Translator(Protocol):
    def translate(self, text: str, source_language: str = "en", target_language: str = "fr") -> str:
        ...


@dataclass
class MockFrenchTranslator:
    def translate(self, text: str, source_language: str = "en", target_language: str = "fr") -> str:
        return f"[FR] {text}"


@dataclass
class HuggingFaceTranslator:
    endpoint_url: str
    api_token: str = field(repr=False)
    model_revision: str
    model_id: str = MODEL_ID

    def translate(self, text: str, source_language: str = "en", target_language: str = "fr") -> str:
        if (source_language, target_language) != ("en", "fr") or not text.strip():
            raise TranslationError("Invalid translation input")
        # This is a bilingual model; no multilingual language parameters are needed.
        headers = {"Authorization": f"Bearer {self.api_token}", "Accept": "application/json"}
        payload = {"inputs": text}
        for attempt in range(3):
            try:
                response = httpx.post(
                    self.endpoint_url, json=payload, headers=headers,
                    timeout=httpx.Timeout(15.0, connect=5.0),
                    follow_redirects=False, trust_env=False,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout):
                if attempt == 2:
                    raise TranslationError("Translation provider unavailable") from None
                time.sleep(0.5 * 2**attempt)
                continue
            except httpx.HTTPError:
                # Do not replay a request that may have reached the provider.
                raise TranslationError("Translation provider request failed") from None
            if response.status_code in (429, 502, 503, 504) and attempt < 2:
                retry_after = response.headers.get("Retry-After")
                if retry_after is not None:
                    # Never retry earlier than requested; defer on long/unknown delays.
                    if not retry_after.isascii() or not retry_after.isdecimal() or len(retry_after) > 2 or int(retry_after) > 5:
                        raise TranslationError("Translation provider requested a later retry")
                    delay = max(float(retry_after), 0.5 * 2**attempt)
                else:
                    delay = 0.5 * 2**attempt
                time.sleep(delay)
                continue
            if not 200 <= response.status_code < 300:
                raise TranslationError("Translation provider rejected request")
            try:
                data = response.json()
            except ValueError:
                raise TranslationError("Invalid translation response") from None
            if isinstance(data, list) and len(data) == 1:
                data = data[0]
            result = data.get("translation_text") if isinstance(data, dict) else None
            if not isinstance(result, str) or not result.strip() or result.startswith("[FR]"):
                raise TranslationError("Invalid translation response")
            return result.strip()
        raise TranslationError("Translation provider unavailable")
