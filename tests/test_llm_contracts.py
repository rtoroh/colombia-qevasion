import json

import pytest

from colombia_qevasion import config
from colombia_qevasion.models import zero_shot
from colombia_qevasion.segment.llm import _parse_json, segment_with_llm
from colombia_qevasion.segment.prompt import build_messages


class _FakeCompletions:
    def __init__(self, content):
        self._content = content

    def create(self, **kwargs):
        return type(
            "R", (), {"choices": [type("C", (), {"message": type("M", (), {"content": self._content})()})]}
        )()


class _FakeClient:
    def __init__(self, content):
        self.chat = type("Chat", (), {"completions": _FakeCompletions(content)})()


def test_parse_json_clean():
    assert _parse_json('{"pairs": []}') == {"pairs": []}


def test_parse_json_inside_fences():
    content = 'Aqui esta el resultado:\n```json\n{"pairs": [{"question": "q"}]}\n```'
    assert _parse_json(content) == {"pairs": [{"question": "q"}]}


def test_parse_json_without_json_raises():
    with pytest.raises(ValueError, match="JSON"):
        _parse_json("no hay json aqui")


def test_zero_shot_parse_garbage_returns_empty():
    assert zero_shot._parse("totalmente roto") == {}
    assert zero_shot._parse('ruido {"clarity": "Ambivalent"} mas ruido') == {"clarity": "Ambivalent"}


def test_zero_shot_prompt_contains_taxonomy_labels():
    prompt = zero_shot.SYSTEM_PROMPT.format(evasion_labels=", ".join(config.evasion_labels()))
    for label in config.clarity_labels():
        assert label in prompt, f"Falta la etiqueta de claridad {label} en el system prompt"
    for label in config.evasion_labels():
        assert label in prompt, f"Falta la etiqueta de evasion {label} en el system prompt"


def test_segment_with_llm_filters_short_pairs():
    content = json.dumps(
        {
            "pairs": [
                {
                    "question": "¿Cual es la inversion prevista para salud este ano?",
                    "answer": "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.",
                    "confidence": 0.9,
                    "source": "llm",
                },
                {"question": "corta", "answer": "corta", "confidence": 0.1},
            ]
        }
    )
    pairs = segment_with_llm(TRANSCRIPT, president="P", client=_FakeClient(content))
    assert len(pairs) == 1
    assert pairs[0]["source"] == "llm"
    assert pairs[0]["confidence"] == 0.9
    assert pairs[0]["question_order"] == 1


def test_build_messages_mentions_president_and_date():
    messages = build_messages("texto", president="Petro", title="T", date="2025-10-20")
    assert messages[0]["role"] == "system"
    user_content = messages[-1]["content"]
    assert "Petro" in user_content
    assert "2025-10-20" in user_content
    assert "texto" in user_content


class _ScriptedClient:
    """Cliente falso que responde con contenidos programados y cuenta llamadas."""

    def __init__(self, contents):
        self.calls = 0
        self._contents = list(contents)
        outer = self

        class _Completions:
            def create(self, **kwargs):
                return outer._create(**kwargs)

        class _Chat:
            completions = _Completions()

        self.chat = _Chat()

    def _create(self, **kwargs):
        index = min(self.calls, len(self._contents) - 1)
        self.calls += 1
        content = self._contents[index]
        message = type("M", (), {"content": content})()
        return type("R", (), {"choices": [type("C", (), {"message": message})()]})()


TRANSCRIPT = (
    "Pregunta: ¿Cual es la inversion prevista para salud este ano?\n"
    "Presidente: La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.\n"
    "Pregunta: ¿Que resultado mostro la seguridad en las ciudades?\n"
    "Presidente: La seguridad mejoro en las ciudades principales durante este ano fiscal.\n"
)


def _pair_json(question: str, answer: str) -> str:
    return json.dumps({"pairs": [{"question": question, "answer": answer, "confidence": 0.9}]})


def test_segment_with_llm_discards_non_literal_pairs():
    content = json.dumps(
        {
            "pairs": [
                {
                    "question": "¿Cual es la inversion prevista para salud este ano?",
                    "answer": "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.",
                    "confidence": 0.9,
                },
                {
                    "question": "¿Cual es el monto destinado a salud para el proximo ejercicio fiscal?",
                    "answer": "Anunciamos una cifra millonaria que fortalecera el sector salud del pais.",
                    "confidence": 0.5,
                },
            ]
        }
    )
    client = _ScriptedClient([content])
    pairs = segment_with_llm(TRANSCRIPT, president="P", client=client)
    assert client.calls == 1
    assert len(pairs) == 1
    assert pairs[0]["question"].startswith("¿Cual es la inversion prevista")


def test_segment_with_llm_keeps_near_literal_with_similarity():
    # Cambio minimo de puntuacion/espacios: similitud >= 0.98, se conserva.
    near_literal = _pair_json(
        "¿Cual es la inversion prevista para salud este ano?",
        "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres",
    )
    client = _ScriptedClient([near_literal])
    pairs = segment_with_llm(TRANSCRIPT, president="P", client=client)
    assert len(pairs) == 1


def test_segment_with_llm_splits_long_transcripts_into_blocks():
    long_transcript = TRANSCRIPT * 30  # ~30 turnos de cada tipo
    contents = [
        _pair_json(
            "¿Cual es la inversion prevista para salud este ano?",
            "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.",
        ),
        _pair_json(
            "¿Que resultado mostro la seguridad en las ciudades?",
            "La seguridad mejoro en las ciudades principales durante este ano fiscal.",
        ),
    ]
    client = _ScriptedClient(contents)
    pairs = segment_with_llm(long_transcript, president="P", client=client, model="test", max_block_chars=300)
    assert client.calls >= 2  # la transcripcion se proceso en varios bloques
    assert len(pairs) >= 2
    orders = [pair["question_order"] for pair in pairs]
    assert orders == sorted(orders)  # renumeradas de forma continua


def test_split_blocks_respects_line_boundaries():
    from colombia_qevasion.segment.llm import _split_blocks

    lines = [f"linea-{i} " + "x" * 40 for i in range(6)]
    transcript = "\n".join(lines)
    blocks = _split_blocks(transcript, max_chars=90)
    assert len(blocks) >= 2
    for block in blocks:
        assert len(block) <= 90 + max(len(line) for line in lines)  # no corta lineas
        for line in lines:
            if line in block:
                assert line in block.splitlines()
    # Ninguna linea pierde contenido.
    assert "".join(sorted(transcript.split())) == "".join(sorted(" ".join(blocks).split()))
