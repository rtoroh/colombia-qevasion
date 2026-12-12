import math

import pandas as pd
import pytest

from colombia_qevasion.annotate.adjudicate import majority_vote
from colombia_qevasion.annotate.iaa import alpha_from_long, alpha_nominal


def test_alpha_perfect_agreement():
    assert alpha_nominal([["A", "A"], ["B", "B"], ["C", "C"]]) == pytest.approx(1.0)


def test_alpha_complete_disagreement():
    assert alpha_nominal([["A", "B"]]) == pytest.approx(0.0)


def test_alpha_known_example():
    units = [["A", "A", "A"], ["A", "A", "B"], ["B", "B", "B"]]
    assert alpha_nominal(units) == pytest.approx(0.6)


def test_alpha_ignores_missing_and_single_ratings():
    assert alpha_nominal([["A", None, "A"], [None, "B", None]]) == pytest.approx(1.0)
    assert math.isnan(alpha_nominal([["A", None], [None, None]]))


def test_alpha_from_long_dataframe():
    df = pd.DataFrame(
        {
            "pair_id": ["1", "1", "1", "2", "2", "2", "3", "3", "3"],
            "annotator": ["a", "b", "c"] * 3,
            "clarity_label": [
                "Clear Reply",
                "Clear Reply",
                "Clear Reply",
                "Ambivalent",
                "Ambivalent",
                "Clear Non-Reply",
                "Clear Non-Reply",
                "Clear Non-Reply",
                "Clear Non-Reply",
            ],
        }
    )
    result = alpha_from_long(df)
    assert result["n_units"] == 3
    assert result["n_raters"] == 3
    assert -1.0 <= result["alpha"] <= 1.0


def test_majority_vote_and_tie():
    assert majority_vote(["A", "A", "B"]) == ("A", True)
    assert majority_vote(["A", "B", "C"]) == (None, False)
