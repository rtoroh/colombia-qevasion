"""Segmentacion asistida por LLM (opcional).

Requiere el extra ``llm`` y la variable de entorno ``OPENAI_API_KEY``.
El resultado del LLM nunca se usa sin verificacion humana: se exporta a
Label Studio con la marca ``source=llm`` para revision.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from ..logging_utils import get_logger
from ..schema import normalize_text
from .prompt import build_messages

LOGGER = get_logger(__name__)
JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def _parse_json(content: str) -> dict[str, Any]:
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = JSON_BLOCK_RE.search(content)
        if not match:
            raise ValueError("El LLM no devolvio JSON reconocible.")
        return json.loads(match.group(0))


def segment_with_llm(
    transcript: str,
    president: str,
    title: str = "",
    date: str = "",
    model: str | None = None,
    client: Any | None = None,
) -> list[dict[str, Any]]:
    """Segmenta una transcripcion y devuelve pares normalizados.

    Los pares incluyen ``confidence`` para que el revisor priorice.
    """
    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - depende del entorno
            raise RuntimeError(
                "Falta el paquete openai. Instala con: pip install -e '.[llm]'"
            ) from exc
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("Define OPENAI_API_KEY para usar segmentacion con LLM.")
        client = OpenAI()

    model_name = model or "gpt-4o-mini"
    messages = build_messages(transcript, president=president, title=title, date=date)
    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
    )
    payload = _parse_json(response.choices[0].message.content or "{}")

    pairs: list[dict[str, Any]] = []
    for index, item in enumerate(payload.get("pairs", []), start=1):
        question = normalize_text(str(item.get("question", "")))
        answer = normalize_text(str(item.get("answer", "")))
        if len(question.split()) < 3 or len(answer.split()) < 5:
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

    LOGGER.info("LLM devolvio %d pares para %s", len(pairs), title or president)
    return pairs
