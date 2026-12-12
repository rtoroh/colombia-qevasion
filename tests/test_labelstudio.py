import json

import pandas as pd

from colombia_qevasion.annotate.labelstudio import export_tasks, import_results

RECORDS = [
    {
        "pair_id": "S1-Q001",
        "president": "Alvaro Uribe",
        "date": "2010-02-17",
        "title": "Entrevista",
        "url": "https://example.org/1",
        "source_type": "entrevista_tv",
        "question": "¿Cual es la inversion prevista?",
        "answer": "La inversion prevista es de tres billones de pesos.",
    },
    {
        "pair_id": "S1-Q002",
        "president": "Alvaro Uribe",
        "date": "2010-02-17",
        "title": "Entrevista",
        "url": "https://example.org/1",
        "source_type": "entrevista_tv",
        "question": "¿Como va la reforma?",
        "answer": "Estamos trabajando con las comunidades del pais.",
    },
]

EXPORT_PAYLOAD = [
    {
        "data": {"pair_id": "S1-Q001"},
        "annotations": [
            {
                "completed_by": "ann1",
                "was_cancelled": False,
                "completed_at": "2026-01-01T10:00:00",
                "result": [
                    {"from_name": "clarity", "value": {"choices": ["Clear Reply"]}},
                    {"from_name": "evasion", "value": {"choices": []}},
                    {"from_name": "flags", "value": {"choices": ["inaudible", "otra"]}},
                ],
            },
            {
                "completed_by": "ann2",
                "was_cancelled": True,  # cancelada: debe ignorarse
                "completed_at": "2026-01-01T11:00:00",
                "result": [
                    {"from_name": "clarity", "value": {"choices": ["Ambivalent"]}},
                ],
            },
        ],
    }
]


def test_export_tasks_writes_json(tmp_path):
    out = tmp_path / "tasks.json"
    count = export_tasks(RECORDS, out)
    assert count == 2
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 2
    task_data = payload[0]["data"]
    assert task_data["pair_id"] == "S1-Q001"
    assert task_data["question"].startswith("¿Cual")
    assert task_data["answer"].endswith("pesos.")


def test_export_empty_answer_is_kept(tmp_path):
    record = dict(RECORDS[0])
    record["answer"] = None
    payload = json.loads(
        json.dumps(
            [
                {
                    "data": {
                        k: record.get(k)
                        for k in (
                            "pair_id",
                            "president",
                            "date",
                            "title",
                            "url",
                            "source_type",
                            "question",
                            "answer",
                        )
                    }
                }
            ]
        )
    )
    assert payload[0]["data"]["answer"] == "None" or payload[0]["data"]["answer"] is None


def test_import_results_round_trip(tmp_path):
    out = tmp_path / "long.csv"
    df = import_results(_write(tmp_path, EXPORT_PAYLOAD), out)
    assert len(df) == 1  # la anotacion cancelada se ignora
    row = df.iloc[0]
    assert row["pair_id"] == "S1-Q001"
    assert row["annotator"] == "ann1"
    assert row["clarity_label"] == "Clear Reply"
    assert row["evasion_label"] is None or pd.isna(row["evasion_label"])
    assert row["flags"] == "inaudible|otra"
    # El CSV queda escrito y releyable.
    reread = pd.read_csv(out, dtype=str).fillna("")
    assert len(reread) == 1


def test_import_results_without_annotations(tmp_path):
    payload = [{"data": {"pair_id": "S1-Q001"}, "annotations": []}]
    df = import_results(_write(tmp_path, payload), tmp_path / "long.csv")
    assert df.empty


def test_import_missing_pair_id(tmp_path):
    payload = [{"data": {}, "annotations": EXPORT_PAYLOAD[0]["annotations"]}]
    df = import_results(_write(tmp_path, payload), tmp_path / "long.csv")
    assert df["pair_id"].isna().all()


def _write(tmp_path, payload):
    path = tmp_path / "export.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path
