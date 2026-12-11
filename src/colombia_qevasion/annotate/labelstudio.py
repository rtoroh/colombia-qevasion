"""Puente con Label Studio (exportacion de tareas e importacion de resultados)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from ..logging_utils import get_logger

LOGGER = get_logger(__name__)

TASK_FIELDS = (
    "pair_id",
    "president",
    "date",
    "title",
    "url",
    "source_type",
    "question",
    "answer",
)


def export_tasks(records: Iterable[dict[str, Any]], out_path: str | Path) -> int:
    """Escribe un JSON de tareas compatible con Label Studio."""
    tasks: list[dict[str, Any]] = []
    for record in records:
        data = {field: record.get(field) for field in TASK_FIELDS}
        data["question"] = str(data.get("question") or "")
        data["answer"] = str(data.get("answer") or "")
        tasks.append({"data": data})

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    LOGGER.info("Exportadas %d tareas a %s", len(tasks), out_path)
    return len(tasks)


def _extract_choices(result: list[dict[str, Any]]) -> dict[str, Any]:
    labels: dict[str, Any] = {}
    flags: list[str] = []
    for item in result:
        name = item.get("from_name")
        value = item.get("value") or {}
        choices = value.get("choices") or []
        if name in {"clarity", "evasion"}:
            labels[name] = choices[0] if choices else None
        elif name == "flags":
            flags.extend(choices)
    labels["flags"] = "|".join(sorted(flags))
    return labels


def import_results(results_path: str | Path, out_path: str | Path) -> pd.DataFrame:
    """Convierte un export JSON de Label Studio en CSV largo de anotaciones.

    Columnas de salida: ``pair_id``, ``annotator``, ``clarity_label``,
    ``evasion_label``, ``flags``, ``completed_at``.
    """
    payload = json.loads(Path(results_path).read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []

    for task in payload:
        data = task.get("data") or {}
        pair_id = data.get("pair_id")
        for annotation in task.get("annotations") or []:
            if annotation.get("was_cancelled"):
                continue
            extracted = _extract_choices(annotation.get("result") or [])
            rows.append(
                {
                    "pair_id": pair_id,
                    "annotator": str(annotation.get("completed_by", "unknown")),
                    "clarity_label": extracted.get("clarity"),
                    "evasion_label": extracted.get("evasion"),
                    "flags": extracted.get("flags", ""),
                    "completed_at": annotation.get("completed_at"),
                }
            )

    df = pd.DataFrame(
        rows,
        columns=[
            "pair_id",
            "annotator",
            "clarity_label",
            "evasion_label",
            "flags",
            "completed_at",
        ],
    )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    LOGGER.info("Importadas %d anotaciones de %d tareas", len(df), len(payload))
    return df
