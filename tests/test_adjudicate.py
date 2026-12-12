import pandas as pd
import pytest

from colombia_qevasion.annotate.adjudicate import (
    adjudicate_both,
    adjudicate_long,
    majority_vote,
)


def test_majority_simple():
    assert majority_vote(["A", "A", "B"]) == ("A", True)


def test_majority_all_agree():
    assert majority_vote(["A", "A", "A"]) == ("A", True)


def test_majority_tie_two_annotators():
    assert majority_vote(["A", "B"]) == (None, False)


def test_majority_tie_three_way():
    assert majority_vote(["A", "B", "C"]) == (None, False)


def test_majority_ignores_missing():
    assert majority_vote(["A", None, ""]) == ("A", True)


def test_majority_empty():
    assert majority_vote([None, "", None]) == (None, False)


def _long():
    return pd.DataFrame(
        {
            "pair_id": ["P1", "P1", "P1", "P2", "P2", "P2"],
            "annotator": ["ann1", "ann2", "ann3", "ann1", "ann2", "ann3"],
            "clarity_label": ["Clear Reply", "Clear Reply", "Ambivalent", "A", "B", "C"],
            "evasion_label": ["", "", "Dodging", "General", "Deflection", "General"],
        }
    )


def test_adjudicate_long_columns():
    result = adjudicate_long(_long(), label_col="clarity_label", prefix="clarity")
    assert list(result["pair_id"]) == ["P1", "P2"]
    row = result.iloc[0]
    assert row["clarity_label"] == "Clear Reply"
    assert bool(row["clarity_resolved"]) is True
    assert row["clarity_n_raters"] == 3
    assert row["clarity_agreement"] == pytest.approx(2 / 3, abs=1e-4)
    assert "Clear Reply:2" in row["clarity_votes"]
    assert "Ambivalent:1" in row["clarity_votes"]


def test_adjudicate_long_unresolved_on_tie():
    result = adjudicate_long(_long(), label_col="clarity_label", prefix="clarity")
    row = result.iloc[1]
    assert pd.isna(row["clarity_label"])
    assert bool(row["clarity_resolved"]) is False


def test_adjudicate_both_merges_tasks():
    result = adjudicate_both(_long(), enforce_consistency=False)
    assert {"clarity_label", "evasion_label", "clarity_resolved", "evasion_resolved"}.issubset(result.columns)
    # P1: evasion es Dodging por mayoria (solo un valor no vacio).
    p1 = result[result["pair_id"] == "P1"].iloc[0]
    assert p1["evasion_label"] == "Dodging"
    # P2: mayoria 2-1 de General sobre Deflection.
    p2 = result[result["pair_id"] == "P2"].iloc[0]
    assert p2["evasion_label"] == "General"


def test_adjudicate_both_enforces_clear_reply_consistency():
    result = adjudicate_both(_long(), enforce_consistency=True)
    p1 = result[result["pair_id"] == "P1"].iloc[0]
    # Bajo Clear Reply la tecnica es siempre Explicit (jerarquia QEvasion).
    assert p1["evasion_label"] == "Explicit"
    assert bool(p1["evasion_resolved"]) is True


def test_adjudicate_both_clears_explicit_outside_clear_reply():
    df = pd.DataFrame(
        {
            "pair_id": ["P1", "P1", "P1"],
            "annotator": ["ann1", "ann2", "ann3"],
            "clarity_label": ["Ambivalent", "Ambivalent", "Ambivalent"],
            "evasion_label": ["Explicit", "Explicit", "Dodging"],
        }
    )
    result = adjudicate_both(df, enforce_consistency=True)
    row = result.iloc[0]
    assert row["clarity_label"] == "Ambivalent"
    # Explicit solo es valido bajo Clear Reply: se invalida para re-adjudicar.
    assert row["evasion_label"] == ""
    assert bool(row["evasion_resolved"]) is False


def test_adjudicate_both_consistency_disabled_keeps_evasion():
    result = adjudicate_both(_long(), enforce_consistency=False)
    p1 = result[result["pair_id"] == "P1"].iloc[0]
    assert p1["evasion_label"] == "Dodging"
