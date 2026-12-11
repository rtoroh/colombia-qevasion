import pandas as pd
import pytest

from colombia_qevasion.models.split import grouped_split, leave_one_president_out


def _dataset(n_groups: int = 8, rows_per_group: int = 3) -> pd.DataFrame:
    rows = []
    for group_index in range(n_groups):
        for row_index in range(rows_per_group):
            rows.append(
                {
                    "pair_id": f"S{group_index}-Q{row_index:03d}",
                    "source_id": f"S{group_index}",
                    "president": "Alvaro Uribe",
                    "question": f"¿Pregunta {group_index}-{row_index}?",
                    "answer": "Una respuesta suficientemente larga para validar.",
                }
            )
    return pd.DataFrame(rows)


def test_grouped_split_no_leakage():
    train, test = grouped_split(_dataset(), group_col="source_id", seed=7)
    overlap = set(train["source_id"]) & set(test["source_id"])
    assert overlap == set()


def test_grouped_split_covers_all_rows():
    data = _dataset()
    train, test = grouped_split(data, group_col="source_id", seed=7)
    assert len(train) + len(test) == len(data)
    assert not set(train["pair_id"]) & set(test["pair_id"])


def test_grouped_split_deterministic():
    data = _dataset()
    train_a, test_a = grouped_split(data, group_col="source_id", seed=42)
    train_b, test_b = grouped_split(data, group_col="source_id", seed=42)
    assert list(test_a["pair_id"]) == list(test_b["pair_id"])
    assert list(train_a["pair_id"]) == list(train_b["pair_id"])


def test_grouped_split_different_seed_changes_test():
    _, test_a = grouped_split(_dataset(n_groups=12), group_col="source_id", seed=1)
    _, test_b = grouped_split(_dataset(n_groups=12), group_col="source_id", seed=2)
    assert list(test_a["pair_id"]) != list(test_b["pair_id"])


def test_grouped_split_requires_two_groups():
    with pytest.raises(ValueError, match="al menos dos grupos"):
        grouped_split(_dataset(n_groups=1), group_col="source_id", seed=7)


def test_grouped_split_missing_column():
    with pytest.raises(ValueError, match="grupo"):
        grouped_split(_dataset().drop(columns=["source_id"]), group_col="source_id", seed=7)


def test_leave_one_president_out_folds():
    data = _dataset()
    data["president"] = ["P1"] * 12 + ["P2"] * 12
    folds = list(leave_one_president_out(data))
    assert {name for name, _, _ in folds} == {"P1", "P2"}
    for name, train, test in folds:
        assert set(test["president"]) == {name}
        assert name not in set(train["president"])


def test_leave_one_president_out_skips_empty_side():
    data = _dataset()
    data["president"] = ["P1"] * len(data)
    folds = list(leave_one_president_out(data))
    assert folds == []
