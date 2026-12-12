"""Puente con Label Studio (exportacion de tareas e importacion de resultados).

Soporta cegamiento (D-019): un subconjunto de control se exporta SIN
presidente, fecha, titulo ni URL; el resto sale completo. La asignacion es
aleatoria con semilla del proyecto, por lo que es reproducible.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from .. import config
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

# Campos que revelan la figura politica: se omiten en el subconjunto de control.
IDENTIFYING_FIELDS = ("president", "date", "title", "url", "source_type")

LONG_COLUMNS = (
    "pair_id",
    "annotator",
    "clarity_label",
    "evasion_label",
    "flags",
    "notes",
    "completed_at",
)


def assign_control(
    records: Iterable[dict[str, Any]],
    control_size: int | None = None,
    seed: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Divide registros en ``(control_cegado, completo)`` al azar y reproducible.

    El tamaño por defecto viene de ``annotation.mask_president_subset``.
    """
    settings = config.project().get("annotation", {})
    size = int(control_size if control_size is not None else settings.get("mask_president_subset", 0))
    items = list(records)
    if size <= 0 or not items:
        return [], items

    rng = random.Random(seed if seed is not None else config.seed())
    indexes = list(range(len(items)))
    rng.shuffle(indexes)
    control_positions = set(indexes[:size])
    control = [record for position, record in enumerate(items) if position in control_positions]
    full = [record for position, record in enumerate(items) if position not in control_positions]
    LOGGER.info("Control cegado: %d de %d tareas", len(control), len(items))
    return control, full


def export_tasks(
    records: Iterable[dict[str, Any]],
    out_path: str | Path,
    include_metadata: bool = True,
) -> int:
    """Escribe un JSON de tareas compatible con Label Studio.

    Con ``include_metadata=False`` (tareas cegadas) se omiten presidente, fecha,
    titulo, URL y tipo de fuente: solo ``pair_id``, pregunta y respuesta.
    """
    fields = (
        TASK_FIELDS
        if include_metadata
        else tuple(field for field in TASK_FIELDS if field not in IDENTIFYING_FIELDS)
    )
    tasks: list[dict[str, Any]] = []
    for record in records:
        data = {field: record.get(field) for field in fields}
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
        elif name == "notes":
            text = value.get("text")
            if isinstance(text, list):
                text = " ".join(str(part) for part in text)
            labels["notes"] = str(text or "").strip()
    labels["flags"] = "|".join(sorted(flags))
    return labels


def import_results(results_path: str | Path, out_path: str | Path) -> pd.DataFrame:
    """Convierte un export JSON de Label Studio en CSV largo de anotaciones.

    Columnas de salida: ``pair_id``, ``annotator``, ``clarity_label``,
    ``evasion_label``, ``flags``, ``notes``, ``completed_at``.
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
                    "notes": extracted.get("notes", ""),
                    "completed_at": annotation.get("completed_at"),
                }
            )

    df = pd.DataFrame(rows, columns=list(LONG_COLUMNS))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    LOGGER.info("Importadas %d anotaciones de %d tareas", len(df), len(payload))
    return df
