import pandas as pd
import pytest

from colombia_qevasion.models.sklearn_baseline import run_baseline


def _dataset(rows_per_class: int = 40) -> pd.DataFrame:
    rows = []
    templates = {
        "Clear Reply": "La inversion aprobada es de {n} billones de pesos y se ejecutara por trimestres.",
        "Ambivalent": "Estamos evaluando alternativas y trabajando con las regiones para definir el rumbo.",
        "Clear Non-Reply": "Prefiero hablar de la vision de pais y de la unidad de los colombianos.",
    }
    index = 0
    for label, answer in templates.items():
        for number in range(rows_per_class):
            index += 1
            rows.append(
                {
                    "pair_id": f"P{index:04d}",
                    "source_id": f"S{number % 10:02d}",
                    "split_group": f"S{number % 10:02d}",
                    "president": "Gustavo Petro",
                    "question": f"¿Cual es la inversion en el sector {number}?",
                    "answer": answer.format(n=number % 9 + 1),
                    "clarity_label": label,
                }
            )
    return pd.DataFrame(rows)


def test_baseline_runs_and_reports_metrics(tmp_path):
    metrics = run_baseline(_dataset(), task="clarity", out_dir=tmp_path, seed=7)
    assert 0.0 <= metrics["macro_f1"] <= 1.0
    assert metrics["macro_f1"] > 0.7
    assert (tmp_path / "tfidf_logreg_clarity.metrics.json").exists()


def test_baseline_blocks_unresolved_rows(tmp_path):
    dataset = _dataset()
    dataset.loc[dataset.index[0], "clarity_label"] = "UNRESOLVED"
    with pytest.raises(ValueError, match="UNRESOLVED"):
        run_baseline(dataset, task="clarity", seed=7)
    # Con la bandera explicita entrena excluyendo las filas sin resolver.
    metrics = run_baseline(dataset, task="clarity", out_dir=tmp_path, seed=7, allow_unresolved=True)
    assert 0.0 <= metrics["macro_f1"] <= 1.0
    assert metrics["n_train"] + metrics["n_test"] == len(dataset) - 1
