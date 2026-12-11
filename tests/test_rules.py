from colombia_qevasion.schema import Turn
from colombia_qevasion.segment.rules import (
    is_affirmative_question,
    segment_turns,
)

ANSWER_ONE = (
    "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres "
    "con reportes publicos de la entidad."
)
ANSWER_TWO = (
    "Vamos a aumentar el presupuesto en cuatro por ciento y el decreto ya fue firmado "
    "por el equipo economico."
)


def _turns():
    return [
        Turn(speaker="P1", role="journalist", text="¿Cual es la inversion prevista?", start=0, end=5),
        Turn(speaker="PRE", role="president", text=ANSWER_ONE, start=6, end=30),
        Turn(speaker="P2", role="journalist", text="¿Va a aumentar el presupuesto?", start=31, end=36),
        Turn(speaker="PRE", role="president", text=ANSWER_TWO, start=37, end=60),
    ]


def test_segment_two_pairs():
    pairs = segment_turns(_turns(), source_id="S1")
    assert len(pairs) == 2
    assert pairs[0]["pair_id"] == "S1-Q001"
    assert pairs[1]["pair_id"] == "S1-Q002"
    assert pairs[0]["question_order"] == 1
    assert "tres billones" in pairs[0]["answer"]


def test_affirmative_question_flag():
    pairs = segment_turns(_turns(), source_id="S1")
    assert pairs[0]["affirmative_questions"] is False  # ¿Cual...? es abierta
    assert pairs[1]["affirmative_questions"] is True  # ¿Va a...? es de si/no


def test_multiple_questions_flag():
    turns = [
        Turn(
            speaker="P1",
            role="journalist",
            text="¿Cual es la inversion? ¿Y como se ejecutara en los municipios?",
            start=0,
            end=6,
        ),
        Turn(speaker="PRE", role="president", text=ANSWER_ONE, start=7, end=30),
    ]
    pairs = segment_turns(turns, source_id="S2")
    assert len(pairs) == 1
    assert pairs[0]["multiple_questions"] is True


def test_short_answer_is_dropped():
    turns = [
        Turn(speaker="P1", role="journalist", text="¿Cual es la inversion prevista?", start=0, end=5),
        Turn(speaker="PRE", role="president", text="No se.", start=6, end=8),
    ]
    assert segment_turns(turns, source_id="S3") == []


def test_president_rhetorical_question_is_not_a_new_pair():
    turns = [
        Turn(speaker="P1", role="journalist", text="¿Cual es la inversion prevista?", start=0, end=5),
        Turn(
            speaker="PRE",
            role="president",
            text="¿Como no vamos a invertir? " + ANSWER_ONE,
            start=6,
            end=30,
        ),
    ]
    pairs = segment_turns(turns, source_id="S4")
    assert len(pairs) == 1
    assert "Como no vamos" in pairs[0]["answer"]


def test_affirmative_heuristic_rejects_open_question():
    assert not is_affirmative_question("¿Cual es la inversion prevista?")
    assert is_affirmative_question("¿Va a aumentar el presupuesto?")
