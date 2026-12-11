"""Alineacion de transcripcion ASR con diarizacion."""

from __future__ import annotations

from typing import Iterable

from ..logging_utils import get_logger
from ..schema import Turn
from ..segment.rules import infer_roles

LOGGER = get_logger(__name__)


def _overlap(a: Turn, b: Turn) -> float:
    if a.start is None or a.end is None or b.start is None or b.end is None:
        return 0.0
    return max(0.0, min(a.end, b.end) - max(a.start, b.start))


def assign_speakers(asr_turns: Iterable[Turn], diar_turns: Iterable[Turn]) -> list[Turn]:
    """Asigna a cada segmento ASR el hablante con mayor solapamiento temporal.

    Si no hay solapamiento, usa el turno de diarizacion mas cercano por centro.
    """
    asr = list(asr_turns)
    diar = list(diar_turns)
    if not diar:
        LOGGER.warning("No hay turnos de diarizacion; se conserva SPEAKER_00")
        return asr

    assigned: list[Turn] = []
    for segment in asr:
        best_speaker = segment.speaker
        best_score = -1.0
        for candidate in diar:
            score = _overlap(segment, candidate)
            if score > best_score:
                best_score = score
                best_speaker = candidate.speaker

        if best_score <= 0 and segment.start is not None:
            midpoint = (segment.start + (segment.end or segment.start)) / 2
            nearest = min(
                diar,
                key=lambda item: abs(midpoint - ((item.start or 0) + (item.end or 0)) / 2),
            )
            best_speaker = nearest.speaker

        assigned.append(
            Turn(
                speaker=best_speaker,
                text=segment.text,
                start=segment.start,
                end=segment.end,
                role=segment.role,
            )
        )

    return _merge_consecutive(assigned)


def _merge_consecutive(turns: list[Turn]) -> list[Turn]:
    merged: list[Turn] = []
    for turn in turns:
        if merged and merged[-1].speaker == turn.speaker:
            previous = merged[-1]
            previous.text = f"{previous.text} {turn.text}".strip()
            previous.end = turn.end if turn.end is not None else previous.end
        else:
            merged.append(turn)
    return merged


def align_transcript(
    asr_turns: Iterable[Turn],
    diar_turns: Iterable[Turn],
) -> list[Turn]:
    """Alinea y luego infiere roles presidente/periodista."""
    return infer_roles(assign_speakers(asr_turns, diar_turns))
