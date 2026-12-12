"""Baseline zero-shot con un LLM via API compatible con OpenAI."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from .. import config
from ..logging_utils import get_logger
from .metrics import evaluate_predictions

LOGGER = get_logger(__name__)

SYSTEM_PROMPT = """Eres un anotador experto en discurso politico colombiano.
Clasificas respuestas de presidentes a preguntas de periodistas con la
taxonomia jerarquica de QEvation (Thomas et al., EMNLP Findings 2024).

TAREA 1 - Claridad:
- Clear Reply: responde el nucleo y admite una sola interpretacion.
- Ambivalent: aparenta respuesta valida pero admite varias interpretaciones.
- Clear Non-Reply: no aborda el nucleo; declina, alega ignorancia o pide aclaracion.

TAREA 2 - Tecnica (obligatoria en todos los items):
- Bajo Clear Reply la tecnica es siempre Explicit.
- Bajo Ambivalent: Implicit, Dodging, General, Deflection, Partial/half-answer.
- Bajo Clear Non-Reply: Declining to answer, Claims ignorance, Clarification.
Lista completa: {evasion_labels}

Devuelve exclusivamente JSON:
{{"clarity": "una de las tres etiquetas", "evasion": "una etiqueta", "confidence": 0.0, "rationale": "una frase"}}
"""

USER_PROMPT = """Presidente: {president}
Pregunta: {question}
Respuesta: {answer}
"""


def _parse(content: str) -> dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start, end = content.find("{"), content.rfind("}")
        if start == -1 or end == -1:
            return {}
        try:
            return json.loads(content[start : end + 1])
        except json.JSONDecodeError:
            return {}


def predict_one(
    client: Any,
    question: str,
    answer: str,
    president: str = "",
    model: str | None = None,
    temperature: float = 0.0,
) -> dict[str, Any]:
    """Clasifica un par con el LLM."""
    settings = config.models_config().get("zero_shot", {})
    model = model or settings.get("model", "gpt-4o-mini")
    system = SYSTEM_PROMPT.format(evasion_labels=", ".join(config.evasion_labels()))

    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": USER_PROMPT.format(president=president, question=question, answer=answer),
            },
        ],
    )
    return _parse(response.choices[0].message.content or "{}")


def run_zero_shot(
    df: pd.DataFrame,
    out_dir: str | Path,
    model: str | None = None,
    limit: int | None = None,
    client: Any | None = None,
) -> pd.DataFrame:
    """Ejecuta zero-shot sobre el dataset y guarda predicciones y metricas."""
    settings = config.models_config().get("zero_shot", {})
    model = model or settings.get("model", "gpt-4o-mini")

    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Falta openai. Instala con: pip install -e '.[llm]'") from exc
        if not os.environ.get("OPENAI_API_KEY"):
            raise RuntimeError("Define OPENAI_API_KEY para el baseline zero-shot.")
        client = OpenAI()

    working = df.copy()
    if limit is not None:
        working = working.head(limit)

    rows: list[dict[str, Any]] = []
    for index, row in working.iterrows():
        prediction = predict_one(
            client,
            question=str(row.get("question", "")),
            answer=str(row.get("answer", "")),
            president=str(row.get("president", "")),
            model=model,
            temperature=float(settings.get("temperature", 0.0)),
        )
        rows.append(
            {
                "pair_id": row.get("pair_id"),
                "president": row.get("president"),
                "gold_clarity": row.get("clarity_label"),
                "pred_clarity": prediction.get("clarity"),
                "gold_evasion": row.get("evasion_label"),
                "pred_evasion": prediction.get("evasion"),
                "confidence": prediction.get("confidence"),
                "rationale": prediction.get("rationale"),
            }
        )
        if (index + 1) % 25 == 0:
            LOGGER.info("Zero-shot: %d/%d", index + 1, len(working))

    predictions = pd.DataFrame(rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(out_dir / "zero_shot_predictions.csv", index=False, encoding="utf-8")

    for task, gold, pred in (
        ("clarity", "gold_clarity", "pred_clarity"),
        ("evasion", "gold_evasion", "pred_evasion"),
    ):
        subset = predictions.dropna(subset=[gold, pred])
        if subset.empty:
            continue
        metrics = evaluate_predictions(
            subset[gold].astype(str).tolist(),
            subset[pred].astype(str).tolist(),
        )
        metrics.update({"model": model, "task": task, "split": "all_labelled"})
        (out_dir / f"zero_shot_{task}.metrics.json").write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        LOGGER.info("Zero-shot %s macro-F1=%.3f", task, metrics["macro_f1"])

    return predictions
