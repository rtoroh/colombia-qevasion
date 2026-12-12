import pytest
from pydantic import ValidationError

from colombia_qevasion.schema import QAPair, is_missing, normalize_text


def test_normalize_text_collapses_whitespace_and_tags():
    assert normalize_text("  Hola <b>mundo</b>\n\n  ") == "Hola mundo"


def test_is_missing():
    assert is_missing(None)
    assert is_missing(float("nan"))
    assert is_missing("   ")
    assert not is_missing("Clear Reply")


def test_qa_pair_valid():
    pair = QAPair(
        pair_id="S1-Q001",
        source_id="S1",
        president="Alvaro Uribe",
        question="¿Cual es la inversion?",
        answer="La inversion es de tres billones de pesos.",
        clarity_label="Clear Reply",
    )
    assert pair.clarity_label == "Clear Reply"
    assert pair.evasion_label is None


def test_qa_pair_rejects_unknown_label():
    with pytest.raises(ValidationError):
        QAPair(
            pair_id="S1-Q001",
            source_id="S1",
            president="Alvaro Uribe",
            question="¿Cual es la inversion?",
            answer="La inversion es de tres billones de pesos.",
            clarity_label="Respuesta perfecta",
        )


def test_qa_pair_rejects_empty_answer():
    with pytest.raises(ValidationError):
        QAPair(
            pair_id="S1-Q001",
            source_id="S1",
            president="Alvaro Uribe",
            question="¿Cual es la inversion?",
            answer="  ",
        )


def test_qa_pair_accepts_valid_hierarchy():
    pair = QAPair(
        pair_id="S1-Q001",
        source_id="S1",
        president="Alvaro Uribe",
        question="¿Cual es la inversion?",
        answer="La inversion es de tres billones de pesos.",
        clarity_label="Clear Reply",
        evasion_label="Explicit",
    )
    assert pair.evasion_label == "Explicit"


def test_qa_pair_rejects_technique_inconsistent_with_clarity():
    with pytest.raises(ValidationError, match="no corresponde"):
        QAPair(
            pair_id="S1-Q001",
            source_id="S1",
            president="Alvaro Uribe",
            question="¿Cual es la inversion?",
            answer="La inversion es de tres billones de pesos.",
            clarity_label="Clear Reply",
            evasion_label="Dodging",
        )


def test_qa_pair_allows_technique_without_clarity():
    # Sin claridad no se puede verificar la jerarquia: lo detecta validate_dataset.
    pair = QAPair(
        pair_id="S1-Q001",
        source_id="S1",
        president="Alvaro Uribe",
        question="¿Cual es la inversion?",
        answer="La inversion es de tres billones de pesos.",
        evasion_label="Dodging",
    )
    assert pair.clarity_label is None


def test_qa_pair_accepts_control_columns():
    pair = QAPair(
        pair_id="S1-Q001",
        source_id="S1",
        president="Alvaro Uribe",
        question="¿Cual es la inversion?",
        answer="La inversion es de tres billones de pesos.",
        medio="Pregunta Yamid",
        entrevistador="Yamid Amat",
        formato="entrevista_tv",
        tema="salud",
        tono_pregunta="neutro",
    )
    assert pair.medio == "Pregunta Yamid"
    assert pair.tono_pregunta == "neutro"
