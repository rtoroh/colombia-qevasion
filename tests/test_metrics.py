from colombia_qevasion.models.metrics import evaluate_predictions


def test_perfect_predictions():
    metrics = evaluate_predictions(["A", "B", "A", "B"], ["A", "B", "A", "B"])
    assert metrics["macro_f1"] == 1.0
    assert metrics["accuracy"] == 1.0


def test_macro_f1_penalizes_minority_class():
    metrics = evaluate_predictions(
        ["A", "A", "A", "B"],
        ["A", "A", "A", "A"],
        labels=["A", "B"],
    )
    assert metrics["accuracy"] == 0.75
    assert metrics["macro_f1"] < 0.8
    assert metrics["per_class"]["B"]["recall"] == 0.0
