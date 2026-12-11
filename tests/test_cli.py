import json

import pandas as pd

from colombia_qevasion.cli import main


def _write_dataset(tmp_path, name="qa_dataset.csv", clarity="Clear Reply", evasion=""):
    df = pd.DataFrame(
        {
            "pair_id": ["S1-Q001", "S2-Q001", "S3-Q001", "S4-Q001"],
            "source_id": ["S1", "S2", "S3", "S4"],
            "president": ["Alvaro Uribe"] * 4,
            "question": ["¿P1?", "¿P2?", "¿P3?", "¿P4?"],
            "answer": [
                "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.",
                "Estamos trabajando con las comunidades y evaluando alternativas del plan.",
                "La seguridad mejoro en las ciudades principales durante este ano fiscal.",
                "El decreto fue firmado y la entidad ejecutora rinde cuentas cada trimestre.",
            ],
            "clarity_label": [clarity] * 4,
            "evasion_label": [evasion] * 4,
        }
    )
    path = tmp_path / name
    df.to_csv(path, index=False, encoding="utf-8")
    return path


def test_validate_ok_returns_zero(tmp_path):
    dataset = _write_dataset(tmp_path)
    assert main(["validate", "--dataset", str(dataset)]) == 0


def test_validate_invalid_label_returns_one(tmp_path):
    dataset = _write_dataset(tmp_path, clarity="Etiqueta inventada")
    assert main(["validate", "--dataset", str(dataset)]) == 1


def test_validate_writes_report(tmp_path):
    dataset = _write_dataset(tmp_path)
    report = tmp_path / "report.json"
    main(["validate", "--dataset", str(dataset), "--out", str(report)])
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["ok"] is True
    assert payload["stats"]["total"] == 4


def test_split_writes_train_test(tmp_path):
    dataset = _write_dataset(tmp_path)
    out = tmp_path / "split"
    code = main(
        [
            "split",
            "--dataset",
            str(dataset),
            "--out",
            str(out),
            "--group",
            "source_id",
            "--test-size",
            "0.5",
        ]
    )
    assert code == 0
    train = pd.read_csv(out / "train.csv", dtype=str)
    test = pd.read_csv(out / "test.csv", dtype=str)
    assert len(train) + len(test) == 4
    assert not set(train["source_id"]) & set(test["source_id"])


def test_convert_writes_csv(tmp_path):
    dataset = _write_dataset(tmp_path)
    out = tmp_path / "converted.csv"
    code = main(["convert", "--dataset", str(dataset), "--out", str(out), "--task", "clarity"])
    assert code == 0
    converted = pd.read_csv(out, dtype=str)
    assert list(converted.columns) == ["interview_question", "interview_answer", "question", "label"]


def test_report_from_metrics(tmp_path):
    metrics = tmp_path / "m.metrics.json"
    metrics.write_text(
        json.dumps(
            {
                "model": "tfidf_logreg",
                "task": "clarity",
                "split": "grouped_by_source",
                "n_test": 4,
                "macro_f1": 0.75,
                "accuracy": 0.8,
                "per_class": {"Clear Reply": {"precision": 0.8, "recall": 0.7, "f1": 0.75, "support": 4}},
            }
        ),
        encoding="utf-8",
    )
    out = tmp_path / "report.md"
    assert main(["report", "--metrics", str(tmp_path), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "tfidf_logreg" in text
    assert "Clear Reply" in text
