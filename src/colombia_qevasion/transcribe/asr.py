"""Transcripcion con faster-whisper.

Requiere el extra ``asr``: ``pip install -e '.[asr]'``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from ..logging_utils import get_logger
from ..schema import Turn

LOGGER = get_logger(__name__)
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".mp4", ".mkv", ".webm", ".ogg", ".flac"}


def transcribe_audio(
    path: str | Path,
    model_size: str = "large-v3",
    device: str = "auto",
    compute_type: str | None = None,
    language: str = "es",
    vad_filter: bool = True,
) -> tuple[list[Turn], dict[str, Any]]:
    """Transcribe un archivo y devuelve turnos + metadatos del modelo.

    Los turnos salen con un hablante provisional (``SPEAKER_00``); la
    asignacion real se hace en ``align.py`` con la diarizacion.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Falta faster-whisper. Instala con: pip install -e '.[asr]'") from exc

    if compute_type is None:
        compute_type = "float16" if device in {"cuda", "auto"} else "int8"

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, info = model.transcribe(
        str(path),
        language=language,
        vad_filter=vad_filter,
        word_timestamps=True,
    )

    turns: list[Turn] = []
    for segment in segments:
        text = (segment.text or "").strip()
        if not text:
            continue
        turns.append(
            Turn(
                speaker="SPEAKER_00",
                text=text,
                start=float(segment.start),
                end=float(segment.end),
            )
        )

    metadata = {
        "language": getattr(info, "language", language),
        "language_probability": getattr(info, "language_probability", None),
        "duration": getattr(info, "duration", None),
        "model": model_size,
    }
    LOGGER.info("Transcrito %s (%d segmentos)", Path(path).name, len(turns))
    return turns, metadata


def transcribe_directory(
    input_dir: str | Path,
    out_dir: str | Path,
    model_size: str = "large-v3",
    device: str = "auto",
    language: str = "es",
) -> list[Path]:
    """Transcribe todos los audios de un directorio a JSON de turnos."""
    input_dir = Path(input_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for path in sorted(input_dir.iterdir()):
        if path.suffix.lower() not in AUDIO_EXTENSIONS:
            continue
        turns, metadata = transcribe_audio(
            path,
            model_size=model_size,
            device=device,
            language=language,
        )
        payload = {
            "source_file": str(path),
            "metadata": metadata,
            "turns": [turn.to_dict() for turn in turns],
        }
        target = out_dir / f"{path.stem}.json"
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(target)
    return written


def load_turns(path: str | Path) -> list[Turn]:
    """Carga turnos desde un JSON generado por este modulo."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    raw = payload.get("turns", payload if isinstance(payload, list) else [])
    return [Turn.from_dict(item) for item in raw]


def iter_turn_files(directory: str | Path) -> Iterable[Path]:
    directory = Path(directory)
    yield from sorted(directory.glob("*.json"))
