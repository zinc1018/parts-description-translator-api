from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class PartRecord:
    id: int
    part_number: str
    description_en: str
    description_fr: Optional[str]
    translation_status: str


@dataclass(frozen=True)
class TranslationPreviewItem:
    part_number: str
    description_en: str
    translated_preview: str


@dataclass(frozen=True)
class TranslationRunSummary:
    processed: int
    updated: int
    part_numbers: List[str]
