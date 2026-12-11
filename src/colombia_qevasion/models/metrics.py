"""Metricas de clasificacion y bootstrap."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np


def evaluate_predictions(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Macro-F1, exactitud, metricas por clase y matriz de confusion."""
    from sklearn.metrics import (
        accuracy_score,
        confusion_matrix,
        precision_recall_fscore_support,
        f1_score,
    )

    y_true = [str(value) for value in y_true]
    y_pred = [str(value) for value in y_pred]
    if not y_true:
        raise ValueError("No hay etiquetas para evaluar.")

    label_list = list(labels) if labels is not None else sorted(set(y_true) | set(y_pred))
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=label_list,
        zero_division=0,
    )

    per_class = {
        label: {
            "precision": float(precision[index]),
            "recall": float(recall[index]),
            "f1": float(f1[index]),
            "support": int(support[index]),
        }
        for index, label in enumerate(label_list)
    }

    return {
        "n": len(y_true),
        "macro_f1": float(f1_score(y_true, y_pred, labels=label_list, average="macro", zero_division=0)),
        "weighted_f1": float(
            f1_score(y_true, y_pred, labels=label_list, average="weighted", zero_division=0)
        ),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "labels": label_list,
        "per_class": per_class,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=label_list).tolist(),
    }


def bootstrap_macro_f1(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    labels: Sequence[str] | None = None,
    n_boot: int = 1000,
    seed: int = 20260807,
    confidence: float = 0.95,
) -> dict[str, float]:
    """Intervalo bootstrap percentil para macro-F1."""
    from sklearn.metrics import f1_score

    y_true = [str(value) for value in y_true]
    y_pred = [str(value) for value in y_pred]
    label_list = list(labels) if labels is not None else sorted(set(y_true) | set(y_pred))

    rng = np.random.default_rng(seed)
    indices = np.arange(len(y_true))
    estimates: list[float] = []
    for _ in range(n_boot):
        sample = rng.choice(indices, size=len(indices), replace=True)
        values_true = [y_true[index] for index in sample]
        values_pred = [y_pred[index] for index in sample]
        estimates.append(
            float(f1_score(values_true, values_pred, labels=label_list, average="macro", zero_division=0))
        )

    tail = (1.0 - confidence) / 2.0 * 100.0
    return {
        "macro_f1": float(f1_score(y_true, y_pred, labels=label_list, average="macro", zero_division=0)),
        "lower": float(np.percentile(estimates, tail)),
        "upper": float(np.percentile(estimates, 100.0 - tail)),
        "n_boot": n_boot,
    }
