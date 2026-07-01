from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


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
    api_token: str

    def translate(self, text: str, source_language: str = "en", target_language: str = "fr") -> str:
        import httpx

        headers = {"Authorization": f"Bearer {self.api_token}"}
        payload = {
            "inputs": text,
            "parameters": {
                "src_lang": source_language,
                "tgt_lang": target_language,
            },
        }
        response = httpx.post(self.endpoint_url, json=payload, headers=headers, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, list) and data and "translation_text" in data[0]:
            return str(data[0]["translation_text"])
        raise ValueError("unexpected response from translation provider")
