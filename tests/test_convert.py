import pandas as pd
import pytest

from colombia_qevasion.dataset.convert import to_qevasion


def _dataset():
    return pd.DataFrame(
        {
            "pair_id": ["P1", "P2", "P3"],
            "president": ["Alvaro Uribe"] * 3,
            "date": ["2010-02-17"] * 3,
            "url": ["https://example.org/1"] * 3,
            "source_type": ["entrevista_tv"] * 3,
            "question": ["¿P1?", "¿P2?", "¿P3?"],
            "answer": ["R1 con suficientes palabras.", "R2 con suficientes palabras.", "R3."],
            "clarity_label": ["Clear Reply", "Ambivalent", ""],
            "evasion_label": ["", "Dodging", "General"],
        }
    )


def test_clarity_filters_empty_labels():
    out = to_qevasion(_dataset(), task="clarity")
    assert len(out) == 2  # P3 no tiene etiqueta de claridad
    assert out["label"].tolist() == ["Clear Reply", "Ambivalent"]


def test_evasion_task_uses_evasion_column():
    out = to_qevasion(_dataset(), task="evasion")
    assert out["label"].tolist() == ["Dodging", "General"]


def test_metadata_optional():
    base = to_qevasion(_dataset(), task="clarity")
    assert "president" not in base.columns
    with_meta = to_qevasion(_dataset(), task="clarity", include_metadata=True)
    for column in ("pair_id", "president", "date", "url", "source_type"):
        assert column in with_meta.columns


def test_invalid_task_raises():
    with pytest.raises(ValueError, match="task"):
        to_qevasion(_dataset(), task="otra")


def test_missing_label_column_raises():
    df = _dataset().drop(columns=["clarity_label"])
    with pytest.raises(ValueError, match="clarity_label"):
        to_qevasion(df, task="clarity")
