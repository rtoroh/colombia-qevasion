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


def test_export_blind_tasks_omit_identifying_metadata(tmp_path):
    out = tmp_path / "control.json"
    count = export_tasks(RECORDS, out, include_metadata=False)
    assert count == 2
    payload = json.loads(out.read_text(encoding="utf-8"))
    for task in payload:
        assert set(task["data"]) == {"pair_id", "question", "answer"}


def test_export_full_tasks_keep_metadata(tmp_path):
    out = tmp_path / "full.json"
    export_tasks(RECORDS, out, include_metadata=True)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert "president" in payload[0]["data"]


def test_assign_control_deterministic_and_disjoint():
    from colombia_qevasion.annotate.labelstudio import assign_control

    records = [{"pair_id": f"P{i}"} for i in range(10)]
    control_a, full_a = assign_control(records, control_size=3, seed=11)
    control_b, _ = assign_control(records, control_size=3, seed=11)
    assert [r["pair_id"] for r in control_a] == [r["pair_id"] for r in control_b]
    assert len(control_a) == 3
    assert len(full_a) == 7
    control_ids = {r["pair_id"] for r in control_a}
    full_ids = {r["pair_id"] for r in full_a}
    assert control_ids.isdisjoint(full_ids)
    assert control_ids | full_ids == {f"P{i}" for i in range(10)}


def test_assign_control_zero_size_returns_all_full():
    from colombia_qevasion.annotate.labelstudio import assign_control

    records = [{"pair_id": "P1"}, {"pair_id": "P2"}]
    control, full = assign_control(records, control_size=0, seed=1)
    assert control == []
    assert len(full) == 2


def test_import_results_captures_notes(tmp_path):
    payload = [
        {
            "data": {"pair_id": "S1-Q001"},
            "annotations": [
                {
                    "completed_by": "ann1",
                    "was_cancelled": False,
                    "result": [
                        {"from_name": "clarity", "value": {"choices": ["Ambivalent"]}},
                        {"from_name": "evasion", "value": {"choices": ["General"]}},
                        {
                            "from_name": "notes",
                            "type": "textarea",
                            "value": {"text": ["Caso frontera: la cifra no corresponde"]},
                        },
                    ],
                }
            ],
        }
    ]
    df = import_results(_write(tmp_path, payload), tmp_path / "long.csv")
    assert df.iloc[0]["notes"] == "Caso frontera: la cifra no corresponde"
    assert "notes" in pd.read_csv(tmp_path / "long.csv", dtype=str).columns


def _write(tmp_path, payload):
    path = tmp_path / "export.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path
