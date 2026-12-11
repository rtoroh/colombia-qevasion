"""Segmentacion de transcripciones en pares pregunta-respuesta."""

from .dedupe import dedupe_records
from .rules import (
    count_questions,
    has_inaudible,
    infer_roles,
    is_affirmative_question,
    is_question,
    segment_turns,
)

__all__ = [
    "count_questions",
    "dedupe_records",
    "has_inaudible",
    "infer_roles",
    "is_affirmative_question",
    "is_question",
    "segment_turns",
]
