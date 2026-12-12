"""Modelos de datos compartidos por todo el pipeline."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date as Date
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from . import config

WHITESPACE_RE = re.compile(r"\s+")
IN_TAG_RE = re.compile(r"<[^>]+>")


def normalize_text(value: str) -> str:
    """Normaliza espacios y elimina etiquetas HTML residuales."""
    value = IN_TAG_RE.sub(" ", value or "")
    return WHITESPACE_RE.sub(" ", value).strip()


def is_missing(value: Any) -> bool:
    """True para ``None``, ``NaN``, ``NaT`` y cadenas vacias."""
    if value is None:
        return True
    if isinstance(value, float) and value != value:
        return True
    try:
        import pandas as pd

        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() == ""


@dataclass
class Turn:
    """Un turno de habla en una transcripcion."""

    speaker: str
    text: str
    start: float | None = None
    end: float | None = None
    role: str | None = None

    def duration(self) -> float:
        if self.start is not None and self.end is not None and self.end >= self.start:
            return float(self.end - self.start)
        return float(len(self.text.split()))

    def to_dict(self) -> dict[str, Any]:
        return {
            "speaker": self.speaker,
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Turn":
        return cls(
            speaker=str(payload.get("speaker", "unknown")),
            text=str(payload.get("text", "")),
            start=payload.get("start"),
            end=payload.get("end"),
            role=payload.get("role"),
        )


class SourceRecord(BaseModel):
    """Un evento o documento fuente (entrevista, rueda de prensa, debate)."""

    model_config = ConfigDict(extra="ignore")

    source_id: str
    president: str
    title: str = ""
    date: Date | None = None
    url: str = ""
    source_type: str = "desconocido"
    venue: str | None = None
    language: str = "es"
    local_path: str | None = None
    duration_s: float | None = None
    status: str = "pending"
    notes: str | None = None

    @field_validator("date", mode="before")
    @classmethod
    def _blank_date(cls, value: Any) -> Any:
        if value is None or value == "" or value == "NaT":
            return None
        return value

    @field_validator("title", "notes", mode="before")
    @classmethod
    def _clean_optional(cls, value: Any) -> Any:
        if value is None:
            return None
        cleaned = normalize_text(str(value))
        return cleaned or None

    @field_validator("source_type", "status", mode="before")
    @classmethod
    def _clean_required(cls, value: Any) -> str:
        return normalize_text(str(value)) or "desconocido"


class QAPair(BaseModel):
    """Un par pregunta-respuesta listo para anotacion o modelado."""

    model_config = ConfigDict(extra="ignore")

    pair_id: str
    source_id: str
    president: str
    title: str = ""
    date: Date | None = None
    url: str = ""
    source_type: str = "desconocido"
    # Columnas de control del corpus (analisis de sesgo y estratificacion).
    medio: str = ""
    entrevistador: str = ""
    formato: str = ""
    tema: str = ""
    tono_pregunta: str = ""
    question_order: int = 1
    question: str
    answer: str
    start_ts: float | None = None
    end_ts: float | None = None
    multiple_questions: bool = False
    affirmative_questions: bool = False
    inaudible: bool = False
    clarity_label: str | None = None
    evasion_label: str | None = None
    annotator1: str | None = None
    annotator2: str | None = None
    annotator3: str | None = None
    adjudicated: bool = False
    duplicate_of: str | None = None
    notes: str | None = None

    @field_validator("date", mode="before")
    @classmethod
    def _blank_date(cls, value: Any) -> Any:
        if value is None or value == "" or value == "NaT":
            return None
        return value

    @field_validator("question", "answer", mode="before")
    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return normalize_text(str(value))

    @field_validator("question")
    @classmethod
    def _question_not_empty(cls, value: str) -> str:
        if len(value) < 3:
            raise ValueError("La pregunta esta vacia o es demasiado corta.")
        return value

    @field_validator("answer")
    @classmethod
    def _answer_not_empty(cls, value: str) -> str:
        if len(value) < 3:
            raise ValueError("La respuesta esta vacia o es demasiado corta.")
        return value

    @field_validator("clarity_label")
    @classmethod
    def _valid_clarity(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if value not in config.clarity_labels():
            raise ValueError(f"Etiqueta de claridad invalida: {value!r}")
        return value

    @field_validator("evasion_label")
    @classmethod
    def _valid_evasion(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if value not in config.evasion_labels():
            raise ValueError(f"Etiqueta de evasion invalida: {value!r}")
        return value

    @model_validator(mode="after")
    def _evasion_matches_clarity(self) -> "QAPair":
        """Jerarquia QEvasion: la tecnica debe corresponder a la claridad."""
        if self.evasion_label and self.clarity_label:
            expected = config.evasion_map().get(self.evasion_label)
            if expected is not None and expected != self.clarity_label:
                raise ValueError(
                    f"La tecnica {self.evasion_label!r} no corresponde a la "
                    f"claridad {self.clarity_label!r} (esperado: {expected!r})."
                )
        return self


@dataclass
class ValidationReport:
    """Resultado de validar un dataset."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "stats": self.stats,
        }
