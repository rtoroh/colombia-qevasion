"""Baseline TF-IDF + regresion logistica.

Es el baseline que corre sin GPU y sirve como prueba de humo del pipeline.
No reemplaza a los encoders transformer, pero permite verificar que el
dataset, los splits y las metricas funcionan de punta a punta.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .. import config
from ..logging_utils import get_logger
from .metrics import bootstrap_macro_f1, evaluate_predictions
from .split import grouped_split

LOGGER = get_logger(__name__)


def _label_column(task: str) -> str:
    if task == "clarity":
        return "clarity_label"
    if task == "evasion":
        return "evasion_label"
    raise ValueError("task debe ser 'clarity' o 'evasion'.")


def _text_series(df: pd.DataFrame, separator: str) -> pd.Series:
    return df["question"].fillna("").astype(str) + separator + df["answer"].fillna("").astype(str)


def build_pipeline(seed: int) -> Any:
    """Pipeline TF-IDF palabra + caracter con regresion logistica balanceada."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline

    features = FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=1,
                    max_features=60_000,
                    sublinear_tf=True,
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    min_df=1,
                    max_features=60_000,
                    sublinear_tf=True,
                ),
            ),
        ]
    )
    classifier = LogisticRegression(
        max_iter=2_000,
        class_weight="balanced",
        random_state=seed,
    )
    return Pipeline([("features", features), ("classifier", classifier)])


def run_baseline(
    df: pd.DataFrame,
    task: str = "clarity",
    out_dir: str | Path | None = None,
    seed: int | None = None,
    test_size: float | None = None,
    name: str = "tfidf_logreg",
    allow_unresolved: bool = False,
) -> dict[str, Any]:
    """Entrena, evalua y (opcionalmente) guarda artefactos del baseline.

    Con ``allow_unresolved=False`` (por defecto) bloquea el entrenamiento si el
    dataset contiene filas sin adjudicar (``UNRESOLVED``).
    """
    settings = config.project().get("splits", {})
    seed = int(seed if seed is not None else settings.get("seed", config.seed()))
    separator = str(config.models_config().get("text", {}).get("separator", " [SEP] "))
    label_col = _label_column(task)

    if label_col not in df.columns:
        raise ValueError(f"El dataset no tiene la columna {label_col}.")

    unresolved = df[label_col].fillna("").astype(str) == "UNRESOLVED"
    if unresolved.any() and not allow_unresolved:
        raise ValueError(
            f"El dataset tiene {int(unresolved.sum())} filas sin adjudicar (UNRESOLVED) "
            f"para {task}. Resuélvelas con apply-adjudication o usa --allow-unresolved."
        )

    data = df[(~unresolved) & (df[label_col].fillna("").astype(str).str.len() > 0)].copy()
    data = data[data["question"].fillna("").astype(str).str.len() > 0]
    data = data[data["answer"].fillna("").astype(str).str.len() > 0]
    if len(data) < 12:
        raise ValueError(f"Muy pocos ejemplos etiquetados para {task}: {len(data)}")

    train, test = grouped_split(data, test_size=test_size, seed=seed)
    if train[label_col].nunique() < 2:
        raise ValueError("El conjunto de entrenamiento quedo con una sola clase.")

    pipeline = build_pipeline(seed)
    pipeline.fit(_text_series(train, separator), train[label_col].astype(str))
    predictions = pipeline.predict(_text_series(test, separator))

    labels = sorted(data[label_col].astype(str).unique())
    metrics = evaluate_predictions(test[label_col].astype(str), predictions, labels=labels)
    metrics["bootstrap"] = bootstrap_macro_f1(
        test[label_col].astype(str),
        predictions,
        labels=labels,
        n_boot=300,
        seed=seed,
    )
    metrics.update(
        {
            "model": name,
            "task": task,
            "split": "grouped_by_source",
            "n_train": int(len(train)),
            "n_test": int(len(test)),
            "seed": seed,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    LOGGER.info(
        "%s | %s | macro-F1=%.3f | acc=%.3f | n_test=%d",
        name,
        task,
        metrics["macro_f1"],
        metrics["accuracy"],
        metrics["n_test"],
    )

    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{name}_{task}.metrics.json").write_text(
            json.dumps(metrics, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        predictions_df = test[["pair_id", "president", "question", "answer", label_col]].copy()
        predictions_df["prediction"] = predictions
        predictions_df.to_csv(out_dir / f"{name}_{task}.predictions.csv", index=False, encoding="utf-8")

    return metrics
