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


def test_export_annotation_with_control_subset(tmp_path):
    import json as jsonlib

    pairs = tmp_path / "pairs.csv"
    pd.DataFrame(
        {
            "pair_id": [f"S{i}-Q001" for i in range(4)],
            "president": ["Alvaro Uribe"] * 4,
            "question": [f"¿P{i}?" for i in range(4)],
            "answer": ["Una respuesta suficientemente larga."] * 4,
        }
    ).to_csv(pairs, index=False, encoding="utf-8")

    full_path = tmp_path / "tasks_full.json"
    control_path = tmp_path / "tasks_control.json"
    code = main(
        [
            "export-annotation",
            "--pairs",
            str(pairs),
            "--out",
            str(full_path),
            "--control-out",
            str(control_path),
            "--control-size",
            "2",
        ]
    )
    assert code == 0
    full = jsonlib.loads(full_path.read_text(encoding="utf-8"))
    control = jsonlib.loads(control_path.read_text(encoding="utf-8"))
    assert len(full) == 2 and len(control) == 2
    assert all("president" in task["data"] for task in full)
    assert all("president" not in task["data"] for task in control)


def test_train_sklearn_blocks_unresolved(tmp_path):
    dataset = _write_dataset(tmp_path)
    import pytest as _pytest

    df = pd.read_csv(dataset, dtype=str).fillna("")
    df.loc[df.index[0], "clarity_label"] = "UNRESOLVED"
    blocked = tmp_path / "blocked.csv"
    df.to_csv(blocked, index=False, encoding="utf-8")
    with _pytest.raises(ValueError, match="UNRESOLVED"):
        main(
            [
                "train-sklearn",
                "--dataset",
                str(blocked),
                "--task",
                "clarity",
                "--out",
                str(tmp_path / "out"),
            ]
        )


def test_export_disagreements_command(tmp_path):
    adjudicated = pd.DataFrame(
        {
            "pair_id": ["P1", "P2"],
            "clarity_label": ["Clear Reply", "UNRESOLVED"],
            "evasion_label": ["Explicit", "UNRESOLVED"],
            "clarity_votes": ["Clear Reply:3", "A:1|B:1|C:1"],
        }
    )
    src = tmp_path / "adjudicated.csv"
    adjudicated.to_csv(src, index=False, encoding="utf-8")
    out = tmp_path / "queue.csv"
    assert main(["export-disagreements", "--adjudicated", str(src), "--out", str(out)]) == 0
    queue = pd.read_csv(out, dtype=str)
    assert queue["pair_id"].tolist() == ["P2"]


def test_apply_adjudication_command(tmp_path):
    adjudicated = pd.DataFrame(
        {
            "pair_id": ["P1", "P2"],
            "clarity_label": ["Clear Reply", "UNRESOLVED"],
            "evasion_label": ["Explicit", "UNRESOLVED"],
            "clarity_resolved": [True, False],
            "evasion_resolved": [True, False],
        }
    )
    src = tmp_path / "adjudicated.csv"
    adjudicated.to_csv(src, index=False, encoding="utf-8")
    log = tmp_path / "log.csv"
    log.write_text(
        "fecha,pair_id,decision_clarity,decision_evasion,adjudicador,motivo,codebook_version\n"
        "2026-12-11,P2,Ambivalent,Dodging,adjudicador1,Revisado en sesion,2.0\n",
        encoding="utf-8",
    )
    out = tmp_path / "final.csv"
    assert main(["apply-adjudication", "--adjudicated", str(src), "--log", str(log), "--out", str(out)]) == 0
    final = pd.read_csv(out, dtype=str).fillna("")
    p2 = final[final["pair_id"] == "P2"].iloc[0]
    assert p2["clarity_label"] == "Ambivalent"
    assert p2["evasion_label"] == "Dodging"
    assert p2["adjudicator"] == "adjudicador1"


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
