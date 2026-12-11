"""Conversion al formato que consume el codigo original de QEvasion."""

from __future__ import annotations

import pandas as pd


def to_qevasion(
    df: pd.DataFrame,
    task: str = "clarity",
    include_metadata: bool = False,
) -> pd.DataFrame:
    """Genera un CSV con las columnas ``interview_question, interview_answer, question, label``.

    Args:
        df: dataset consolidado.
        task: ``clarity`` o ``evasion``.
        include_metadata: si es ``True`` conserva columnas de trazabilidad.
    """
    if task not in {"clarity", "evasion"}:
        raise ValueError("task debe ser 'clarity' o 'evasion'.")

    label_column = "clarity_label" if task == "clarity" else "evasion_label"
    if label_column not in df.columns:
        raise ValueError(f"El dataset no tiene la columna {label_column}.")

    working = df.copy()
    working = working[working[label_column].fillna("").astype(str).str.len() > 0]

    out = pd.DataFrame(
        {
            "interview_question": working["question"].astype(str),
            "interview_answer": working["answer"].astype(str),
            "question": working["question"].astype(str),
            "label": working[label_column].astype(str),
        }
    )

    if include_metadata:
        for column in ("pair_id", "president", "date", "url", "source_type"):
            if column in working.columns:
                out[column] = working[column].values

    return out.reset_index(drop=True)
