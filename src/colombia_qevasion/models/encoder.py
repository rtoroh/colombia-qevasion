"""Fine-tuning de encoders transformer (BETO, RoBERTa-BNE, mDeBERTa, XLM-R).

Uso tipico:
    python -m colombia_qevasion.models.encoder \
        --dataset data/processed/qa_dataset.csv \
        --model dccuchile/bert-base-spanish-wwm-cased \
        --task clarity --out-dir outputs/beto_clarity

Requiere ``pip install -e '.[ml]'``. El codigo corrige los problemas del
script original de QEvasion: importa pandas, no trata el DataFrame como dict
y es compatible con distintas versiones de transformers.
"""

from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .. import config
from ..logging_utils import get_logger, setup_logging
from .metrics import evaluate_predictions
from .split import grouped_split, leave_one_president_out

LOGGER = get_logger(__name__)


def _label_column(task: str) -> str:
    if task == "clarity":
        return "clarity_label"
    if task == "evasion":
        return "evasion_label"
    raise ValueError("task debe ser 'clarity' o 'evasion'.")


def _text(df: pd.DataFrame, separator: str) -> list[str]:
    return (df["question"].fillna("").astype(str) + separator + df["answer"].fillna("").astype(str)).tolist()


def _training_arguments(
    output_dir: Path, seed: int, epochs: int, batch_size: int, lr: float, weight_decay: float
) -> Any:
    from transformers import TrainingArguments

    kwargs: dict[str, Any] = {
        "output_dir": str(output_dir),
        "learning_rate": lr,
        "per_device_train_batch_size": batch_size,
        "per_device_eval_batch_size": batch_size,
        "num_train_epochs": epochs,
        "weight_decay": weight_decay,
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "macro_f1",
        "greater_is_better": True,
        "logging_steps": 50,
        "seed": seed,
        "report_to": "none",
        "save_total_limit": 2,
    }
    parameters = inspect.signature(TrainingArguments.__init__).parameters
    kwargs["eval_strategy" if "eval_strategy" in parameters else "evaluation_strategy"] = "epoch"
    return TrainingArguments(**kwargs)


def _trainer_kwargs(tokenizer: Any) -> dict[str, Any]:
    from transformers import Trainer

    parameters = inspect.signature(Trainer.__init__).parameters
    if "processing_class" in parameters:
        return {"processing_class": tokenizer}
    return {"tokenizer": tokenizer}


def _fit_fold(
    train: pd.DataFrame,
    test: pd.DataFrame,
    model_name: str,
    task: str,
    out_dir: Path,
    seed: int,
    max_length: int,
    epochs: int,
    batch_size: int,
    lr: float,
    weight_decay: float,
) -> dict[str, Any]:
    from datasets import Dataset
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        EarlyStoppingCallback,
        Trainer,
    )

    label_col = _label_column(task)
    labels = sorted(train[label_col].dropna().astype(str).unique())
    label2id = {label: index for index, label in enumerate(labels)}
    id2label = {index: label for label, index in label2id.items()}
    separator = str(config.models_config().get("text", {}).get("separator", " [SEP] "))

    # Validacion interna agrupada por fuente para early stopping.
    inner_test_size = 0.15 if train["split_group"].nunique() >= 4 else 0.25
    fit, validation = grouped_split(train, test_size=inner_test_size, seed=seed)

    tokenizer = AutoTokenizer.from_pretrained(model_name)

    def to_dataset(frame: pd.DataFrame) -> Dataset:
        dataset = Dataset.from_dict(
            {
                "text": _text(frame, separator),
                "label": [label2id[str(value)] for value in frame[label_col].astype(str)],
            }
        )
        return dataset.map(
            lambda batch: tokenizer(batch["text"], truncation=True, max_length=max_length),
            batched=True,
        )

    train_dataset = to_dataset(fit)
    validation_dataset = to_dataset(validation)
    test_dataset = to_dataset(test)

    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=len(labels),
        id2label=id2label,
        label2id=label2id,
    )

    def compute_metrics(eval_prediction: Any) -> dict[str, float]:
        from sklearn.metrics import accuracy_score, f1_score

        logits, true_labels = eval_prediction
        predictions = np.argmax(logits, axis=-1)
        return {
            "macro_f1": float(f1_score(true_labels, predictions, average="macro", zero_division=0)),
            "accuracy": float(accuracy_score(true_labels, predictions)),
        }

    arguments = _training_arguments(
        output_dir=out_dir,
        seed=seed,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        weight_decay=weight_decay,
    )
    trainer = Trainer(
        model=model,
        args=arguments,
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        data_collator=DataCollatorWithPadding(tokenizer),
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
        **_trainer_kwargs(tokenizer),
    )

    trainer.train()
    output = trainer.predict(test_dataset)
    predictions = np.argmax(output.predictions, axis=-1)
    predicted_labels = [id2label[int(index)] for index in predictions]

    metrics = evaluate_predictions(
        test[label_col].astype(str).tolist(),
        predicted_labels,
        labels=labels,
    )
    metrics.update(
        {
            "model": model_name,
            "task": task,
            "n_train": int(len(fit)),
            "n_validation": int(len(validation)),
            "n_test": int(len(test)),
            "seed": seed,
            "max_length": max_length,
        }
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "label_mapping.json").write_text(
        json.dumps({"label2id": label2id, "id2label": id2label}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    pd.DataFrame(
        {
            "pair_id": test["pair_id"].astype(str).tolist(),
            "president": test["president"].astype(str).tolist(),
            "gold": test[label_col].astype(str).tolist(),
            "prediction": predicted_labels,
        }
    ).to_csv(out_dir / "predictions.csv", index=False, encoding="utf-8")

    return metrics


def train_encoder(
    dataset_path: str | Path,
    model_name: str,
    task: str = "clarity",
    out_dir: str | Path = "outputs/encoder",
    seed: int | None = None,
    max_length: int = 384,
    epochs: int | None = None,
    batch_size: int | None = None,
    learning_rate: float | None = None,
    weight_decay: float = 0.01,
    lopo: bool = False,
    allow_unresolved: bool = False,
) -> dict[str, Any]:
    """Entrena un encoder en un split agrupado o en leave-one-president-out.

    Con ``allow_unresolved=False`` (por defecto) bloquea el entrenamiento si el
    dataset contiene filas sin adjudicar (``UNRESOLVED``).
    """
    settings = config.project().get("splits", {})
    seed = int(seed if seed is not None else settings.get("seed", config.seed()))
    epochs = int(epochs if epochs is not None else 5)
    batch_size = int(batch_size if batch_size is not None else 16)
    learning_rate = float(learning_rate if learning_rate is not None else 2e-5)

    df = pd.read_csv(dataset_path, dtype=str).fillna("")
    label_col = _label_column(task)
    unresolved = df[label_col].astype(str) == "UNRESOLVED"
    if unresolved.any() and not allow_unresolved:
        raise ValueError(
            f"El dataset tiene {int(unresolved.sum())} filas sin adjudicar (UNRESOLVED) "
            f"para {task}. Resuélvelas con apply-adjudication o usa --allow-unresolved."
        )
    df = df[(~unresolved) & (df[label_col].astype(str).str.len() > 0)].copy()
    if len(df) < 20:
        raise ValueError(f"Muy pocos ejemplos etiquetados: {len(df)}")

    out_dir = Path(out_dir)
    if lopo:
        folds: dict[str, Any] = {}
        for president, train, test in leave_one_president_out(df):
            fold_dir = out_dir / f"lopo_{president.replace(' ', '_').lower()}"
            LOGGER.info("LOPO | dejando fuera %s | train=%d test=%d", president, len(train), len(test))
            if train[label_col].nunique() < 2:
                LOGGER.warning("Se omite %s: train con una sola clase", president)
                continue
            folds[president] = _fit_fold(
                train,
                test,
                model_name,
                task,
                fold_dir,
                seed,
                max_length,
                epochs,
                batch_size,
                learning_rate,
                weight_decay,
            )
        summary = {
            "model": model_name,
            "task": task,
            "split": "leave_one_president_out",
            "folds": folds,
            "mean_macro_f1": float(np.mean([fold["macro_f1"] for fold in folds.values()])) if folds else None,
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "lopo_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return summary

    train, test = grouped_split(df, seed=seed)
    return _fit_fold(
        train,
        test,
        model_name,
        task,
        out_dir,
        seed,
        max_length,
        epochs,
        batch_size,
        learning_rate,
        weight_decay,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fine-tuning de encoders para QEvasion Colombia")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--model", default="dccuchile/bert-base-spanish-wwm-cased")
    parser.add_argument("--task", choices=["clarity", "evasion"], default="clarity")
    parser.add_argument("--out-dir", default="outputs/encoder")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--max-length", type=int, default=384)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--learning-rate", type=float, default=None)
    parser.add_argument("--lopo", action="store_true", help="Leave-one-president-out")
    args = parser.parse_args(argv)

    setup_logging()
    metrics = train_encoder(
        dataset_path=args.dataset,
        model_name=args.model,
        task=args.task,
        out_dir=args.out_dir,
        seed=args.seed,
        max_length=args.max_length,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        lopo=args.lopo,
    )
    LOGGER.info("Resultado: %s", json.dumps(metrics.get("macro_f1", metrics.get("mean_macro_f1"))))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
