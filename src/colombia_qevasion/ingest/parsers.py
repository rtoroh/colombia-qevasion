"""Extraccion de texto y deteccion de turnos en fuentes HTML/PDF."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup

from ..schema import Turn, normalize_text

QUESTION_LABELS = (
    "pregunta",
    "periodista",
    "entrevistador",
    "moderador",
    "moderadora",
    "panelista",
    "publico",
)
PRESIDENT_LABELS = ("presidente", "presidenta", "pte", "primer mandatario")

TURN_RE = re.compile(
    r"^\s*(?:\*\*)?\s*"
    r"(?P<speaker>"
    r"pregunta(?:\s+[A-Za-zÁÉÍÓÚáéíóúÑñ]+){0,4}"
    r"|periodista(?:\s+[A-Za-zÁÉÍÓÚáéíóúÑñ]+){0,3}"
    r"|entrevistador(?:a)?"
    r"|moderador(?:a)?"
    r"|presidente(?:\s+[A-Za-zÁÉÍÓÚáéíóúÑñ]+){0,4}"
    r"|presidenta"
    r"|pte\.?"
    r")"
    r"\s*(?:\*\*)?\s*[:\-–]\s*"
    r"(?P<text>.+)$",
    re.IGNORECASE,
)

NOISE_TAGS = (
    "script",
    "style",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "noscript",
    "svg",
    "iframe",
)


def html_to_text(html: str) -> str:
    """Extrae el texto principal de un HTML eliminando navegacion y ruido."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(list(NOISE_TAGS)):
        tag.decompose()

    main = soup.find("article") or soup.find("main") or soup.body or soup
    raw = main.get_text("\n", strip=True)
    return _collapse_lines(raw)


def _collapse_lines(text: str) -> str:
    lines = [normalize_text(line) for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def pdf_to_text(path: str | Path) -> str:
    """Extrae texto de un PDF pagina por pagina."""
    try:
        import pdfplumber
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Falta pdfplumber. Instala con: pip install pdfplumber") from exc

    chunks: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                chunks.append(text.strip())
    return "\n\n".join(chunks)


def _role_for(speaker: str) -> str | None:
    lowered = speaker.lower()
    if any(label in lowered for label in PRESIDENT_LABELS):
        return "president"
    if any(label in lowered for label in QUESTION_LABELS):
        return "journalist"
    return None


def detect_turns(text: str) -> list[Turn]:
    """Detecta turnos con etiquetas tipo ``Pregunta:`` / ``Presidente:``.

    Las lineas que no abren un turno se agregan al turno anterior. Si el texto
    no tiene etiquetas, devuelve un unico turno con rol ``None``.
    """
    turns: list[Turn] = []
    current_speaker: str | None = None
    current_role: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer, current_speaker, current_role
        if current_speaker is None:
            return
        body = normalize_text(" ".join(buffer))
        if body:
            turns.append(Turn(speaker=current_speaker, text=body, role=current_role))
        buffer = []

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = TURN_RE.match(stripped)
        if match:
            flush()
            current_speaker = normalize_text(match.group("speaker"))
            current_role = _role_for(current_speaker)
            buffer = [match.group("text")]
        elif current_speaker is not None:
            buffer.append(stripped)
        else:
            buffer.append(stripped)
            current_speaker = "unknown"

    flush()

    if not turns:
        body = normalize_text(text)
        return [Turn(speaker="unknown", text=body, role=None)] if body else []
    return turns


def transcript_from_text(text: str, speaker: str = "president", role: str | None = "president") -> list[Turn]:
    """Convierte texto plano en un unico turno (util para pruebas o discursos)."""
    body = normalize_text(text)
    return [Turn(speaker=speaker, text=body, role=role)] if body else []


def iter_transcript_files(directory: str | Path) -> Iterable[Path]:
    """Itera archivos ``.txt`` y ``.json`` de transcripcion en un directorio."""
    directory = Path(directory)
    yield from sorted(directory.glob("*.txt"))
    yield from sorted(directory.glob("*.json"))
