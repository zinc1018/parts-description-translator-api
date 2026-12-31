from __future__ import annotations

from .models import TranslationPreviewItem, TranslationRunSummary
from .repository import PartsRepository
from .translator import HuggingFaceTranslator, MockFrenchTranslator, TranslationError, Translator


class TranslationWorkflow:
    def __init__(self, repository: PartsRepository, translator: Translator, *, allow_mock_write: bool = False) -> None:
        self.repository = repository
        self.translator = translator
        self.allow_mock_write = allow_mock_write

    def preview(self, limit: int = 10) -> list[TranslationPreviewItem]:
        parts = self.repository.get_pending_parts(limit=limit)
        return [
            TranslationPreviewItem(
                part_number=part.part_number,
                description_en=part.description_en,
                translated_preview=self.translator.translate(part.description_en),
            )
            for part in parts
        ]

    def run(self, limit: int = 10) -> TranslationRunSummary:
        parts = self.repository.get_pending_parts(limit=limit)
        if isinstance(self.translator, MockFrenchTranslator):
            if not self.allow_mock_write:
                raise TranslationError("Mock write-back disabled")
            provenance = ("mock", "mock", "not-applicable", "development-only")
        elif isinstance(self.translator, HuggingFaceTranslator):
            provenance = ("huggingface", self.translator.model_id, self.translator.model_revision,
                          "operator-configured; not provider-attested")
        else:
            raise TranslationError("Unapproved translation provider")
        translations = [(part, self.translator.translate(part.description_en)) for part in parts]
        self.repository.update_translations(translations, *provenance)
        return TranslationRunSummary(
            processed=len(parts),
            updated=len(translations),
            part_numbers=[part.part_number for part, _ in translations],
        )
