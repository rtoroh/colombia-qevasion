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
