from __future__ import annotations

from .models import TranslationPreviewItem, TranslationRunSummary
from .repository import PartsRepository
from .translator import Translator


class TranslationWorkflow:
    def __init__(self, repository: PartsRepository, translator: Translator) -> None:
        self.repository = repository
        self.translator = translator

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
        updated_part_numbers: list[str] = []

        for part in parts:
            translated = self.translator.translate(part.description_en)
            self.repository.update_translation(part.id, translated)
            updated_part_numbers.append(part.part_number)

        return TranslationRunSummary(
            processed=len(parts),
            updated=len(updated_part_numbers),
            part_numbers=updated_part_numbers,
        )
