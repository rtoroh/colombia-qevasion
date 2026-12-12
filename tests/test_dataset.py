import pandas as pd

from colombia_qevasion.dataset.build import build_dataset
from colombia_qevasion.dataset.convert import to_qevasion
from colombia_qevasion.dataset.validate import validate_dataset


def _pairs():
    return pd.DataFrame(
        {
            "pair_id": ["S1-Q001", "S1-Q002", "S2-Q001"],
            "source_id": ["S1", "S1", "S2"],
            "president": ["Alvaro Uribe"] * 3,
            "question": [
                "¿Cual es la inversion en salud?",
                "¿Como va la reforma agraria?",
                "¿Que paso con la seguridad?",
            ],
            "answer": [
                "La inversion es de tres billones de pesos y ya esta aprobada.",
                "Estamos trabajando con las comunidades y evaluando alternativas.",
                "La seguridad mejoro en las ciudades principales este ano.",
            ],
        }
    )


def test_build_assigns_split_group():
    dataset = build_dataset(_pairs(), dedupe=False)
    assert "split_group" in dataset.columns
    assert dataset["split_group"].tolist() == ["S1", "S1", "S2"]


def test_build_preserves_control_columns():
    pairs = _pairs()
    pairs["medio"] = ["Pregunta Yamid", " Semana ", "El Tiempo"]
    pairs["entrevistador"] = ["Yamid Amat", "", "Felipe Zuleta"]
    pairs["formato"] = ["entrevista_tv", "entrevista_prensa", "rueda_prensa"]
    pairs["tema"] = ["salud", "reforma agraria", "seguridad"]
    pairs["tono_pregunta"] = ["neutro", "critico", "neutro"]
    dataset = build_dataset(pairs, dedupe=False)
    for column in ("medio", "entrevistador", "formato", "tema", "tono_pregunta"):
        assert column in dataset.columns
    assert dataset.iloc[0]["medio"] == "Pregunta Yamid"
    assert dataset.iloc[1]["medio"] == "Semana"  # normalizado


def test_build_backfills_missing_control_columns():
    dataset = build_dataset(_pairs(), dedupe=False)
    for column in ("medio", "entrevistador", "formato", "tema", "tono_pregunta"):
        assert column in dataset.columns
        assert (dataset[column] == "").all()


def test_validate_detects_unknown_label():
    dataset = build_dataset(_pairs(), dedupe=False)
    dataset.loc[0, "clarity_label"] = "Etiqueta inventada"
    report = validate_dataset(dataset)
    assert not report.ok
    assert any("invalidas" in error for error in report.errors)


def test_validate_detects_invalid_technique_mapping():
    dataset = build_dataset(_pairs(), dedupe=False)
    dataset["clarity_label"] = ["Clear Reply", "Ambivalent", "Clear Non-Reply"]
    dataset["evasion_label"] = ["Explicit", "Dodging", "General"]  # General no es Clear Non-Reply
    report = validate_dataset(dataset)
    assert not report.ok
    assert any("Mapeo tecnica->claridad" in error for error in report.errors)


def test_validate_detects_technique_without_clarity():
    dataset = build_dataset(_pairs(), dedupe=False)
    dataset["evasion_label"] = ["", "Dodging", ""]
    report = validate_dataset(dataset)
    assert not report.ok
    assert any("sin claridad" in error for error in report.errors)


def test_validate_accepts_full_hierarchy():
    dataset = build_dataset(_pairs(), dedupe=False)
    dataset["clarity_label"] = ["Clear Reply", "Ambivalent", "Clear Non-Reply"]
    dataset["evasion_label"] = ["Explicit", "Partial/half-answer", "Claims ignorance"]
    report = validate_dataset(dataset)
    assert report.ok
    assert not any("Mapeo" in error for error in report.errors)


def test_convert_to_qevasion_columns():
    dataset = build_dataset(_pairs(), dedupe=False)
    dataset["clarity_label"] = ["Clear Reply", "Ambivalent", "Clear Non-Reply"]
    converted = to_qevasion(dataset, task="clarity")
    assert list(converted.columns) == [
        "interview_question",
        "interview_answer",
        "question",
        "label",
    ]
    assert len(converted) == 3
