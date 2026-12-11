from colombia_qevasion.ingest.parsers import (
    detect_turns,
    html_to_text,
    pdf_to_text,  # noqa: F401  (verificado via import para detectar faltantes)
    transcript_from_text,
)
from colombia_qevasion.schema import normalize_text

OFFICIAL_HTML = """
<html>
<head><title>Entrevista</title></head>
<body>
<nav><a href="/">Inicio</a><a href="/contacto">Contacto</a></nav>
<article>
<h1>Entrevista con el Presidente</h1>
<p>Pregunta Yamid: Senor presidente, ¿cual es la inversion prevista para salud?</p>
<p>Presidente Uribe: La inversion prevista es de tres billones de pesos
y se ejecutara por trimestres con reportes publicos.</p>
<p>Pregunta: ¿Y como se financiara ese presupuesto?</p>
<p>Presidente: Con recursos del presupuesto general y del sistema de salud.</p>
</article>
<script>tracker();</script>
<footer>Derechos reservados</footer>
</body>
</html>
"""

TURN_TEXT = (
    "Pregunta: ¿Cual es la inversion prevista para salud este ano?\n"
    "La cifra fue anunciada en el plan de desarrollo nacional.\n"
    "Presidente: La inversion prevista es de tres billones de pesos\n"
    "y se ejecutara por trimestres con reportes publicos.\n"
)


def test_html_to_text_removes_noise():
    text = html_to_text(OFFICIAL_HTML)
    lowered = text.lower()
    assert "tracker" not in lowered
    assert "inicio" not in lowered
    assert "derechos reservados" not in lowered
    assert "inversion prevista" in lowered


def test_html_to_text_collapses_lines():
    text = html_to_text(OFFICIAL_HTML)
    assert "\n\n" not in text
    for line in text.splitlines():
        assert line == line.strip()
        assert "  " not in line


def test_detect_turns_official_format():
    turns = detect_turns("Pregunta Yamid: ¿Cual es la inversion?\nPresidente: Es de tres billones de pesos.")
    assert len(turns) == 2
    assert turns[0].role == "journalist"
    assert turns[1].role == "president"
    assert turns[0].speaker == "Pregunta Yamid"


def test_detect_turns_continuation_lines_join_previous_turn():
    turns = detect_turns(TURN_TEXT)
    assert len(turns) == 2
    journalist, president = turns
    assert "plan de desarrollo" in journalist.text
    assert "reportes publicos" in president.text


def test_detect_turns_abbreviated_labels():
    turns = detect_turns("Pte.: Seguiremos trabajando.\nPregunta: ¿En que tema?")
    assert [turn.role for turn in turns] == ["president", "journalist"]


def test_detect_turns_without_labels_is_single_unknown_turn():
    turns = detect_turns("Texto plano sin etiquetas de hablante.")
    assert len(turns) == 1
    assert turns[0].role is None
    assert turns[0].speaker == "unknown"


def test_detect_turns_empty_text():
    assert detect_turns("") == []
    assert detect_turns("   \n  ") == []


def test_transcript_from_text():
    turns = transcript_from_text("Discurso sin preguntas.")
    assert len(turns) == 1
    assert turns[0].role == "president"
    assert turns[0].text == normalize_text("Discurso sin preguntas.")
    assert transcript_from_text("   ") == []
