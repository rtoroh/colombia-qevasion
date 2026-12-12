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
    assert pairs[0]["pair_id"].startswith("S1-Q")
    assert pairs[1]["pair_id"].startswith("S1-Q")
    assert pairs[0]["pair_id"] != pairs[1]["pair_id"]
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


def test_pair_ids_stable_when_filtering_changes():
    """Re-segmentar con otros umbrales nunca cambia IDs ya anotados."""
    turns = [
        Turn(speaker="P1", role="journalist", text="¿Cual es la inversion prevista?", start=0, end=5),
        Turn(speaker="PRE", role="president", text=ANSWER_ONE, start=6, end=30),
        Turn(speaker="P2", role="journalist", text="¿Va a aumentar el presupuesto?", start=31, end=36),
        Turn(speaker="PRE", role="president", text="No se.", start=37, end=39),
        Turn(speaker="P3", role="journalist", text="¿Que resultado mostro la seguridad?", start=40, end=45),
        Turn(speaker="PRE", role="president", text=ANSWER_TWO, start=46, end=60),
    ]
    ids_amplio = {pair["pair_id"] for pair in segment_turns(turns, source_id="S1", min_answer_words=8)}
    # ANSWER_ONE tiene 20 palabras y ANSWER_TWO 19: con umbral 20 solo sobrevive
    # el primero, y debe conservar el ID que ya fue anotado con umbral 8.
    ids_estricto = {pair["pair_id"] for pair in segment_turns(turns, source_id="S1", min_answer_words=20)}
    assert len(ids_amplio) == 2
    assert len(ids_estricto) == 1
    # El par que sobrevive al filtro estricto conserva el ID que ya fue anotado.
    assert ids_estricto.issubset(ids_amplio)


def test_pair_ids_deterministic():
    first = [pair["pair_id"] for pair in segment_turns(_turns(), source_id="S1")]
    second = [pair["pair_id"] for pair in segment_turns(_turns(), source_id="S1")]
    assert first == second


def test_pair_ids_differ_by_source_and_position():
    same_text = "¿Cual es la inversion prevista?"
    answer = "La inversion prevista es de tres billones de pesos."
    turns = [
        Turn(speaker="P1", role="journalist", text=same_text, start=0, end=5),
        Turn(speaker="PRE", role="president", text=answer, start=6, end=30),
        Turn(speaker="P2", role="journalist", text=same_text, start=31, end=36),
        Turn(speaker="PRE", role="president", text=answer, start=37, end=60),
    ]
    ids = [pair["pair_id"] for pair in segment_turns(turns, source_id="S1")]
    # Misma pregunta repetida en la misma fuente: la posicion desambigua.
    assert ids[0] != ids[1]
    other_source = [pair["pair_id"] for pair in segment_turns(turns[:2], source_id="S2")]
    assert other_source[0].startswith("S2-Q")
    assert other_source[0] != ids[0]


def test_pair_id_changes_if_question_text_changes():
    turns_a = [
        Turn(speaker="P1", role="journalist", text="¿Cual es la inversion prevista?", start=0, end=5),
        Turn(speaker="PRE", role="president", text=ANSWER_ONE, start=6, end=30),
    ]
    turns_b = [
        Turn(
            speaker="P1", role="journalist", text="¿Cual es la inversion prevista este ano?", start=0, end=5
        ),
        Turn(speaker="PRE", role="president", text=ANSWER_ONE, start=6, end=30),
    ]
    id_a = segment_turns(turns_a, source_id="S1")[0]["pair_id"]
    id_b = segment_turns(turns_b, source_id="S1")[0]["pair_id"]
    assert id_a != id_b
