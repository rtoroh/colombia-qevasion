"""Diarizacion con pyannote.

Requiere el extra ``asr`` y un token de Hugging Face con acceso a
``pyannote/speaker-diarization-3.1``.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..logging_utils import get_logger
from ..schema import Turn

LOGGER = get_logger(__name__)


def diarize_audio(
    path: str | Path,
    token: str | None = None,
    model: str = "pyannote/speaker-diarization-3.1",
) -> list[Turn]:
    """Devuelve turnos con etiqueta de hablante (``SPEAKER_00``...)."""
    try:
        from pyannote.audio import Pipeline
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Falta pyannote.audio. Instala con: pip install -e '.[asr]'") from exc

    token = token or os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")
    if not token:
        raise RuntimeError("Define HF_TOKEN para descargar el pipeline de diarizacion.")

    pipeline = Pipeline.from_pretrained(model, use_auth_token=token)
    output = pipeline(str(path))

    # pyannote 3.x devuelve Annotation; 4.x devuelve DiarizeOutput.
    annotation = getattr(output, "speaker_diarization", output)
    turns: list[Turn] = []
    for segment, _, speaker in annotation.itertracks(yield_label=True):
        turns.append(
            Turn(
                speaker=str(speaker),
                text="",
                start=float(segment.start),
                end=float(segment.end),
            )
        )

    LOGGER.info("Diarizado %s (%d turnos)", Path(path).name, len(turns))
    return turns
