"""Segmentacion asistida por LLM (opcional).

Requiere el extra ``llm`` y la variable de entorno ``OPENAI_API_KEY``.
Reglas de integridad (D-007):
- El resultado del LLM nunca se usa sin verificacion humana: se exporta a
  Label Studio con la marca ``source=llm`` para revision.
- Pregunta y respuesta deben ser TEXTO LITERAL de la transcripcion
  (subcadena normalizada o similitud >= 0.98); lo inventado se descarta.
- Las transcripciones largas se dividen en bloques por linea de turno.
"""

from __future__ import annotations

import json
import os
import re
from difflib import SequenceMatcher
from typing import Any

from .. import config
from ..logging_utils import get_logger
from ..schema import normalize_text
from .prompt import build_messages

LOGGER = get_logger(__name__)
JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)

LITERAL_MIN_SIMILARITY = 0.98
DEFAULT_CHUNK_CHARS = 12_000


def _parse_json(content: str) -> dict[str, Any]:
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = JSON_BLOCK_RE.search(content)
        if not match:
            raise ValueError("El LLM no devolvio JSON reconocible.") from None
        return json.loads(match.group(0))


def _split_blocks(transcript: str, max_chars: int) -> list[str]:
    """Divide la transcripcion en bloques por linea, sin cortar turnos."""
    blocks: list[str] = []
    current: list[str] = []
    size = 0
    for line in transcript.splitlines():
        line_len = len(line) + 1
        if current and size + line_len > max_chars:
            blocks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += line_len
    if current:
        blocks.append("\n".join(current))
    return [block for block in blocks if block.strip()]


def _similarity_to_transcript(text: str, transcript_norm: str) -> float:
    """Similitud de ``text`` contra el mejor tramo de la transcripcion."""
    if text in transcript_norm:
        return 1.0
    anchor = " ".join(text.split()[:10])
    start = transcript_norm.find(anchor)
    if start == -1:
        window = transcript_norm
    else:
        pad = 80
        window = transcript_norm[max(0, start - pad) : start + len(text) + pad]
    return SequenceMatcher(None, text, window).ratio()


def _is_literal(text: str, transcript_norm: str) -> bool:
    if not text:
        return False
    return _similarity_to_transcript(text, transcript_norm) >= LITERAL_MIN_SIMILARITY


def _request_pairs(client: Any, model_name: str, messages: list[dict[str, str]]) -> list[dict[str, Any]]:
    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
    )
    payload = _parse_json(response.choices[0].message.content or "{}")
    return list(payload.get("pairs", []))


def segment_with_llm(
    transcript: str,
    president: str,
    title: str = "",
    date: str = "",
    model: str | None = None,
    client: Any | None = None,
    max_block_chars: int | None = None,
) -> list[dict[str, Any]]:
    """Segmenta una transcripcion y devuelve pares normalizados y literales.

    Los pares incluyen ``confidence`` para que el revisor priorice. Los pares
    cuyo texto no sea literal de la transcripcion se descartan con aviso.
    """
    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise RuntimeError("Falta el paquete openai. Instala con: pip install -e '.[llm]'") from exc
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("Define OPENAI_API_KEY para usar segmentacion con LLM.")
        client = OpenAI()

    model_name = model or "gpt-4o-mini"
    settings = config.models_config().get("llm", {})
    max_chars = int(
        max_block_chars if max_block_chars is not None else settings.get("chunk_chars", DEFAULT_CHUNK_CHARS)
    )
    blocks = _split_blocks(transcript, max_chars=max_chars)

    raw_pairs: list[dict[str, Any]] = []
    for block in blocks:
        messages = build_messages(block, president=president, title=title, date=date)
        raw_pairs.extend(_request_pairs(client, model_name, messages))

    transcript_norm = normalize_text(transcript)
    pairs: list[dict[str, Any]] = []
    discarded = 0
    for index, item in enumerate(raw_pairs, start=1):
        question = normalize_text(str(item.get("question", "")))
        answer = normalize_text(str(item.get("answer", "")))
        if len(question.split()) < 3 or len(answer.split()) < 5:
            discarded += 1
            continue
        if not _is_literal(question, transcript_norm) or not _is_literal(answer, transcript_norm):
            discarded += 1
            LOGGER.warning("Par descartado (no literal): %.80s / %.80s", question, answer)
            continue
        pairs.append(
            {
                "question_order": int(item.get("question_order", index)),
                "question": question,
                "answer": answer,
                "start_ts": item.get("start_ts"),
                "end_ts": item.get("end_ts"),
                "multiple_questions": bool(item.get("multiple_questions", False)),
                "affirmative_questions": bool(item.get("affirmative_questions", False)),
                "inaudible": bool(item.get("inaudible", False)),
                "confidence": float(item.get("confidence", 0.0)),
                "source": "llm",
            }
        )

    for position, pair in enumerate(pairs, start=1):
        pair["question_order"] = position

    LOGGER.info(
        "LLM devolvio %d pares literales (%d descartados) para %s",
        len(pairs),
        discarded,
        title or president,
    )
    return pairs
