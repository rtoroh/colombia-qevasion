import pandas as pd
import pytest

from colombia_qevasion.annotate.adjudicate import (
    adjudicate_both,
    adjudicate_long,
    apply_adjudication_log,
    disagreement_queue,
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
    assert row["clarity_label"] == "UNRESOLVED"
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
    assert row["evasion_label"] == "UNRESOLVED"
    assert bool(row["evasion_resolved"]) is False


def test_constrained_evasion_uses_only_winning_clarity_voters():
    df = pd.DataFrame(
        {
            "pair_id": ["P1", "P1", "P1"],
            "annotator": ["ann1", "ann2", "ann3"],
            "clarity_label": ["Ambivalent", "Ambivalent", "Clear Non-Reply"],
            "evasion_label": ["Dodging", "General", "General"],
        }
    )
    result = adjudicate_both(df)
    row = result.iloc[0]
    # La claridad gana 2-1 (Ambivalent); ann3 voto Clear Non-Reply y su voto de
    # tecnica (General) NO cuenta: Dodging vs General queda empatado 1-1.
    assert row["clarity_label"] == "Ambivalent"
    assert row["evasion_label"] == "UNRESOLVED"


def test_clear_reply_forces_explicit_over_evasion_votes():
    df = pd.DataFrame(
        {
            "pair_id": ["P1", "P1", "P1"],
            "annotator": ["ann1", "ann2", "ann3"],
            "clarity_label": ["Clear Reply", "Clear Reply", "Clear Reply"],
            "evasion_label": ["Dodging", "General", "Explicit"],
        }
    )
    result = adjudicate_both(df)
    row = result.iloc[0]
    assert row["clarity_label"] == "Clear Reply"
    assert row["evasion_label"] == "Explicit"
    assert bool(row["evasion_resolved"]) is True


def test_adjudicate_both_consistency_disabled_keeps_evasion():
    result = adjudicate_both(_long(), enforce_consistency=False)
    p1 = result[result["pair_id"] == "P1"].iloc[0]
    assert p1["evasion_label"] == "Dodging"


def test_disagreement_queue_filters_unresolved():
    result = adjudicate_both(_long())
    queue = disagreement_queue(result)
    # P2 tiene claridad UNRESOLVED (empate A/B/C).
    assert list(queue["pair_id"]) == ["P2"]


def test_apply_adjudication_log_resolves_and_enforces_hierarchy():
    result = adjudicate_both(_long())
    log = pd.DataFrame(
        [
            {
                "fecha": "2026-12-11",
                "pair_id": "P2",
                "clarity_votes": "A:1|B:1|C:1",
                "evasion_votes": "",
                "decision_clarity": "Ambivalent",
                "decision_evasion": "Dodging",
                "adjudicador": "adjudicador1",
                "motivo": "Caso frontera revisado",
                "codebook_version": "2.0",
            }
        ]
    )
    updated, applied = apply_adjudication_log(result, log)
    assert applied == 1
    row = updated[updated["pair_id"] == "P2"].iloc[0]
    assert row["clarity_label"] == "Ambivalent"
    assert row["evasion_label"] == "Dodging"
    assert bool(row["evasion_resolved"]) is True
    assert row["adjudicator"] == "adjudicador1"
    assert row["adjudication_note"] == "Caso frontera revisado"
    # P1 (Clear Reply) queda Explicit por jerarquia.
    p1 = updated[updated["pair_id"] == "P1"].iloc[0]
    assert p1["evasion_label"] == "Explicit"


def test_apply_adjudication_log_ignores_unknown_pairs():
    result = adjudicate_both(_long())
    log = pd.DataFrame([{"pair_id": "ZZZ-Q999", "decision_clarity": "Ambivalent"}])
    updated, applied = apply_adjudication_log(result, log)
    assert applied == 0
    assert updated["pair_id"].tolist() == result["pair_id"].tolist()


def test_apply_adjudication_log_invalidates_explicit_outside_clear_reply():
    result = adjudicate_both(_long())
    log = pd.DataFrame([{"pair_id": "P1", "decision_clarity": "Ambivalent", "decision_evasion": "Explicit"}])
    updated, applied = apply_adjudication_log(result, log)
    assert applied == 1
    p1 = updated[updated["pair_id"] == "P1"].iloc[0]
    assert p1["clarity_label"] == "Ambivalent"
    assert p1["evasion_label"] == "UNRESOLVED"
