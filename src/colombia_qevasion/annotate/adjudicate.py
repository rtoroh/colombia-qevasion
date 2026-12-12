"""Adjudicacion por mayoria con deteccion de empates."""

from __future__ import annotations

from collections import Counter
from typing import Iterable

import pandas as pd

from ..schema import is_missing


def majority_vote(values: Iterable[str | None]) -> tuple[str | None, bool]:
    """Devuelve ``(etiqueta, resuelto)``.

    Un empate entre las dos etiquetas mas frecuentes se marca como no resuelto.
    """
    clean = [str(value) for value in values if not is_missing(value)]
    if not clean:
        return None, False

    counts = Counter(clean)
    ranking = counts.most_common()
    if len(ranking) > 1 and ranking[0][1] == ranking[1][1]:
        return None, False
    return ranking[0][0], True


def adjudicate_long(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    label_col: str = "clarity_label",
    prefix: str = "clarity",
) -> pd.DataFrame:
    """Colapsa anotaciones largas en una fila por unidad.

    Devuelve columnas: ``unit_col``, ``{prefix}_label``, ``{prefix}_resolved``,
    ``{prefix}_n_raters``, ``{prefix}_agreement`` y ``{prefix}_votes``.
    """
    rows: list[dict[str, object]] = []
    for unit, group in df.groupby(unit_col, sort=False):
        values = list(group[label_col])
        label, resolved = majority_vote(values)
        clean = [str(value) for value in values if not is_missing(value)]
        counts = Counter(clean)
        agreement = counts.most_common(1)[0][1] / len(clean) if clean else 0.0
        rows.append(
            {
                unit_col: unit,
                f"{prefix}_label": label,
                f"{prefix}_resolved": resolved,
                f"{prefix}_n_raters": len(clean),
                f"{prefix}_agreement": round(agreement, 4),
                f"{prefix}_votes": "|".join(f"{key}:{value}" for key, value in sorted(counts.items())),
            }
        )
    return pd.DataFrame(rows)


def adjudicate_both(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    enforce_consistency: bool = True,
) -> pd.DataFrame:
    """Adjudica claridad y tecnica y las une por unidad.

    Con ``enforce_consistency=True`` aplica la jerarquia QEvasion (codebook v2.0):
    bajo ``Clear Reply`` la tecnica se fija en ``Explicit``; una tecnica
    ``Explicit`` votada bajo otra claridad se invalida para re-adjudicacion.
    """
    clarity = adjudicate_long(df, unit_col, rater_col, "clarity_label", "clarity")
    evasion = adjudicate_long(df, unit_col, rater_col, "evasion_label", "evasion")
    result = clarity.merge(evasion, on=unit_col, how="outer")

    if enforce_consistency and "clarity_label" in result.columns:
        clarity_col = result["clarity_label"].fillna("")
        clear = clarity_col == "Clear Reply"
        result.loc[clear, "evasion_label"] = "Explicit"
        result.loc[clear, "evasion_resolved"] = True

        wrong_explicit = (
            (clarity_col != "Clear Reply")
            & (clarity_col != "")
            & (result["evasion_label"].fillna("") == "Explicit")
        )
        result.loc[wrong_explicit, "evasion_label"] = ""
        result.loc[wrong_explicit, "evasion_resolved"] = False

    return result
