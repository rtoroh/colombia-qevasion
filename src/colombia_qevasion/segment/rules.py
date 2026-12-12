"""Segmentacion basada en reglas sobre turnos de habla.

La regla central es simple y auditable: se abre un par cuando un rol
periodistico formula una pregunta y se cierra cuando aparece la siguiente
pregunta. Todos los turnos del presidente entre ambas preguntas se concatenan
como respuesta. Esto replica la unidad de analisis de QEvasion.
"""

from __future__ import annotations

import hashlib
from typing import Any, Iterable

from .. import config
from ..schema import Turn, normalize_text

QUESTION_ROLES = {
    "journalist",
    "moderator",
    "interviewer",
    "public",
    "citizen",
    "minister",
    "panelist",
}
PRESIDENT_ROLE = "president"

WH_WORDS = (
    "que",
    "como",
    "cual",
    "cuales",
    "cuando",
    "donde",
    "quien",
    "quienes",
    "por que",
    "para que",
    "cuanto",
    "cuanta",
    "cuantos",
    "cuantas",
)

YES_NO_STARTS = (
    "¿es ",
    "¿son ",
    "¿esta ",
    "¿estan ",
    "¿estuvo ",
    "¿estuvieron ",
    "¿ha ",
    "¿han ",
    "¿va ",
    "¿van ",
    "¿puede ",
    "¿podria ",
    "¿cree ",
    "¿considera ",
    "¿tiene ",
    "¿tienen ",
    "¿hubo ",
    "¿sera ",
    "¿seria ",
    "¿acepta ",
    "¿apoya ",
    "¿esta de acuerdo",
    "¿el ",
    "¿la ",
    "¿los ",
    "¿las ",
)


def infer_roles(turns: Iterable[Turn]) -> list[Turn]:
    """Asigna rol 'president' al hablante con mayor tiempo de habla.

    Solo rellena turnos sin rol. En corpus reales la diarizacion y la
    verificacion humana corrigen este supuesto.
    """
    turns = [
        Turn(
            speaker=t.speaker,
            text=normalize_text(t.text),
            start=t.start,
            end=t.end,
            role=t.role,
        )
        for t in turns
    ]
    speaking_time: dict[str, float] = {}
    for turn in turns:
        if turn.role in QUESTION_ROLES:
            continue
        speaking_time[turn.speaker] = speaking_time.get(turn.speaker, 0.0) + turn.duration()

    if speaking_time:
        president = max(speaking_time, key=speaking_time.get)
        for turn in turns:
            if turn.role is None:
                turn.role = PRESIDENT_ROLE if turn.speaker == president else "journalist"
    else:
        for turn in turns:
            if turn.role is None:
                turn.role = "journalist"

    return turns


def is_question(text: str) -> bool:
    """Heuristica: hay signo de interrogacion y al menos tres palabras."""
    cleaned = normalize_text(text)
    return "?" in cleaned and len(cleaned.split()) >= 3


def count_questions(text: str) -> int:
    """Cuenta signos de interrogacion; una pregunta sin signo cuenta como una."""
    return max(1, normalize_text(text).count("?"))


def is_affirmative_question(text: str) -> bool:
    """Heuristica para preguntas de si/no (respuesta afirmativa o negativa)."""
    cleaned = normalize_text(text).lower()
    if not cleaned.startswith("¿"):
        return False

    head = cleaned[:90]
    for word in WH_WORDS:
        if head.startswith(f"¿{word} "):
            return False

    return any(head.startswith(prefix) for prefix in YES_NO_STARTS)


def has_inaudible(text: str) -> bool:
    """Detecta marcas de audio inaudible o corrupcion de transcripcion."""
    lowered = normalize_text(text).lower()
    markers = ("[inaudible]", "(inaudible)", "inaudible", "[ruido]", "[corte]", "???")
    return any(marker in lowered for marker in markers)


def _truncate_words(text: str, limit: int) -> tuple[str, bool]:
    words = text.split()
    if len(words) <= limit:
        return text, False
    return " ".join(words[:limit]), True


def _pair_id(source_id: str, question: str, question_index: int) -> str:
    """ID estable derivado del contenido: hash de fuente + posicion + pregunta.

    La posicion cuenta **todas** las preguntas detectadas (antes de filtrar por
    longitud de respuesta), de modo que cambiar umbrales de filtrado nunca
    renumera pares ya anotados: los sobrevivientes conservan su ID.
    """
    payload = f"{source_id}|{question_index}|{question}".encode("utf-8")
    digest = hashlib.sha1(payload).hexdigest()[:12]
    return f"{source_id}-Q{digest}"


def _build_pair(
    question: str,
    answer: str,
    question_index: int,
    source_id: str,
    start_ts: float | None,
    end_ts: float | None,
    truncated: bool,
) -> dict[str, Any]:
    return {
        "pair_id": _pair_id(source_id, question, question_index),
        "source_id": source_id,
        "question_order": question_index,
        "question": question,
        "answer": answer,
        "start_ts": start_ts,
        "end_ts": end_ts,
        "multiple_questions": count_questions(question) > 1,
        "affirmative_questions": is_affirmative_question(question),
        "inaudible": has_inaudible(question) or has_inaudible(answer),
        "notes": "respuesta_truncada" if truncated else None,
    }


def segment_turns(
    turns: Iterable[Turn],
    source_id: str = "SOURCE",
    min_answer_words: int | None = None,
    min_question_words: int | None = None,
    max_answer_words: int | None = None,
    merge_consecutive_president_turns: bool | None = None,
) -> list[dict[str, Any]]:
    """Convierte turnos en pares pregunta-respuesta.

    Args:
        turns: turnos de la transcripcion.
        source_id: identificador de la fuente, usado para construir ``pair_id``.
        min_answer_words: minimo de palabras de la respuesta para conservar el par.
        min_question_words: minimo de palabras de la pregunta.
        max_answer_words: maximo de palabras; el exceso se trunca y se marca.
        merge_consecutive_president_turns: si es ``False``, cada turno del
            presidente cierra el par. Por defecto se concatenan.

    Returns:
        Lista de diccionarios compatibles con ``QAPair`` (sin metadatos de fuente).
    """
    settings = config.project().get("segmentation", {})
    min_answer = int(
        min_answer_words if min_answer_words is not None else settings.get("min_answer_words", 8)
    )
    min_question = int(
        min_question_words if min_question_words is not None else settings.get("min_question_words", 4)
    )
    max_answer = int(
        max_answer_words if max_answer_words is not None else settings.get("max_answer_words", 900)
    )
    merge_turns = (
        bool(merge_consecutive_president_turns)
        if merge_consecutive_president_turns is not None
        else bool(settings.get("merge_consecutive_president_turns", True))
    )

    prepared = infer_roles(list(turns))

    pairs: list[dict[str, Any]] = []
    question: str | None = None
    question_index = 0  # posicion entre TODAS las preguntas detectadas
    question_start: float | None = None
    answer_parts: list[str] = []
    answer_end: float | None = None

    def flush() -> None:
        nonlocal question, question_start, answer_parts, answer_end
        if question is None:
            return

        answer = normalize_text(" ".join(answer_parts))
        if len(answer.split()) >= min_answer:
            answer, truncated = _truncate_words(answer, max_answer)
            pairs.append(
                _build_pair(
                    question=question,
                    answer=answer,
                    question_index=question_index,
                    source_id=source_id,
                    start_ts=question_start,
                    end_ts=answer_end,
                    truncated=truncated,
                )
            )
        question = None
        question_start = None
        answer_parts = []
        answer_end = None

    for turn in prepared:
        text = normalize_text(turn.text)
        if not text:
            continue

        is_journalist_question = (
            turn.role in QUESTION_ROLES and is_question(text) and len(text.split()) >= min_question
        )

        if is_journalist_question:
            flush()
            question_index += 1
            question = text
            question_start = turn.start
            answer_parts = []
            answer_end = None
            continue

        if turn.role == PRESIDENT_ROLE and question is not None:
            if not merge_turns and answer_parts:
                flush()
                continue
            answer_parts.append(text)
            answer_end = turn.end

    flush()
    return pairs
