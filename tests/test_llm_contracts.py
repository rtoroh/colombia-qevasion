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
    content = (
        '{"pairs": ['
        '{"question": "¿Cual es la inversion prevista para salud?", "answer": "La inversion prevista es de tres billones de pesos y se ejecutara por trimestres.", "confidence": 0.9, "source": "llm"},'
        '{"question": "corta", "answer": "corta", "confidence": 0.1}'
        "]}"
    )
    pairs = segment_with_llm("transcript", president="P", client=_FakeClient(content))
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
