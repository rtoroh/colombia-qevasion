"""Indices de acuerdo entre anotadores.

Implementacion propia de Krippendorff's alpha (nominal) para evitar
dependencias fragiles y dejar la formula auditable por el revisor.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import pandas as pd

from ..schema import is_missing


def alpha_nominal(units: Sequence[Sequence[str | None]]) -> float:
    """Krippendorff's alpha para datos nominales.

    Args:
        units: lista de unidades; cada unidad es la lista de etiquetas de los
            anotadores. ``None`` o cadena vacia significa "sin anotacion".

    Returns:
        alpha en ``[-1, 1]`` o ``nan`` si no hay unidades comparables.
    """
    rated: list[list[str]] = []
    for unit in units:
        values = [str(value) for value in unit if not is_missing(value)]
        if len(values) >= 2:
            rated.append(values)

    if not rated:
        return float("nan")

    categories = sorted({value for unit in rated for value in unit})
    if len(categories) < 2:
        return 1.0

    index = {category: position for position, category in enumerate(categories)}
    size = len(categories)
    coincidence = np.zeros((size, size), dtype=float)

    for unit in rated:
        m = len(unit)
        for i in range(m):
            for j in range(m):
                if i == j:
                    continue
                coincidence[index[unit[i]], index[unit[j]]] += 1.0 / (m - 1)

    n = float(coincidence.sum())
    if n <= 1:
        return float("nan")

    observed = (n - float(np.trace(coincidence))) / n
    marginals = coincidence.sum(axis=1)
    denominator = n * n - float(np.sum(marginals**2))

    if denominator <= 0:
        return 1.0 if observed == 0 else 0.0

    expected = denominator / (n * (n - 1))
    if expected == 0:
        return 1.0 if observed == 0 else 0.0

    return float(1.0 - observed / expected)


def _pivot(
    df: pd.DataFrame,
    unit_col: str,
    rater_col: str,
    label_col: str,
) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    return df.pivot_table(
        index=unit_col,
        columns=rater_col,
        values=label_col,
        aggfunc="first",
    )


def alpha_from_long(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    label_col: str = "clarity_label",
) -> dict[str, Any]:
    """Calcula alpha y cobertura a partir de un CSV largo de anotaciones."""
    pivot = _pivot(df, unit_col, rater_col, label_col)
    if pivot.empty:
        return {"alpha": float("nan"), "n_units": 0, "n_raters": 0, "coverage": 0.0}

    units = pivot.values.tolist()
    comparable = sum(
        1 for unit in units if len([value for value in unit if not is_missing(value)]) >= 2
    )
    return {
        "alpha": alpha_nominal(units),
        "n_units": int(len(pivot)),
        "n_raters": int(pivot.shape[1]),
        "comparable_units": int(comparable),
        "coverage": float(comparable / len(pivot)) if len(pivot) else 0.0,
    }


def bootstrap_alpha(
    units: Sequence[Sequence[str | None]],
    n_boot: int = 1000,
    seed: int = 20260807,
    confidence: float = 0.95,
) -> dict[str, float]:
    """Intervalo de confianza bootstrap percentil para alpha."""
    rng = np.random.default_rng(seed)
    rated = [
        list(unit)
        for unit in units
        if len([value for value in unit if not is_missing(value)]) >= 2
    ]
    if not rated:
        return {"alpha": float("nan"), "lower": float("nan"), "upper": float("nan")}

    estimates: list[float] = []
    indices = np.arange(len(rated))
    for _ in range(n_boot):
        sample = rng.choice(indices, size=len(indices), replace=True)
        value = alpha_nominal([rated[index] for index in sample])
        if not np.isnan(value):
            estimates.append(value)

    if not estimates:
        return {"alpha": float("nan"), "lower": float("nan"), "upper": float("nan")}

    tail = (1.0 - confidence) / 2.0 * 100.0
    return {
        "alpha": alpha_nominal(rated),
        "lower": float(np.percentile(estimates, tail)),
        "upper": float(np.percentile(estimates, 100.0 - tail)),
        "n_boot": len(estimates),
    }


def pairwise_agreement(
    df: pd.DataFrame,
    unit_col: str = "pair_id",
    rater_col: str = "annotator",
    label_col: str = "clarity_label",
) -> dict[str, dict[str, float]]:
    """Porcentaje de acuerdo bruto para cada par de anotadores."""
    pivot = _pivot(df, unit_col, rater_col, label_col)
    if pivot.empty or pivot.shape[1] < 2:
        return {}

    result: dict[str, dict[str, float]] = {}
    columns = list(pivot.columns)
    for i, left in enumerate(columns):
        for right in columns[i + 1 :]:
            subset = pivot[[left, right]].dropna()
            if subset.empty:
                continue
            agreement = float((subset[left] == subset[right]).mean())
            result[f"{left}__{right}"] = {
                "agreement": agreement,
                "n_units": int(len(subset)),
            }
    return result
