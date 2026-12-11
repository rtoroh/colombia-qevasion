"""Prompts para segmentacion asistida por LLM."""

from __future__ import annotations

from .. import config

SYSTEM_PROMPT = """Eres un asistente de investigacion especializado en discurso politico colombiano.
Tu tarea es segmentar una transcripcion de entrevista o rueda de prensa en pares
pregunta-respuesta. Debes ser literal y conservador: no inventes texto, no
parafrasees y no unas preguntas que esten separadas por otras intervenciones.

Reglas:
1. Solo cuentan las preguntas formuladas por periodistas, moderadores o publico
   y dirigidas al presidente.
2. La respuesta es la suma de los turnos del presidente posteriores a esa
   pregunta y anteriores a la siguiente pregunta.
3. Si la respuesta es menor a {min_answer_words} palabras, descarta el par.
4. Marca multiple_questions=true si la intervencion contiene mas de una pregunta.
5. Marca affirmative_questions=true si la pregunta es de si/no.
6. Marca inaudible=true si hay fragmentos relevantes corruptos.
7. Devuelve exclusivamente JSON valido, sin markdown.
"""

USER_TEMPLATE = """Presidente: {president}
Fuente: {title}
Fecha: {date}

Taxonomia de claridad (solo para contexto, no la apliques aqui):
{clarity_labels}

Transcripcion:
---
{transcript}
---

Devuelve un objeto JSON con esta forma:
{{
  "pairs": [
    {{
      "question_order": 1,
      "question": "texto literal de la pregunta",
      "answer": "texto literal de la respuesta",
      "start_ts": 12.4,
      "end_ts": 48.9,
      "multiple_questions": false,
      "affirmative_questions": false,
      "inaudible": false,
      "confidence": 0.0
    }}
  ]
}}
"""


def build_messages(
    transcript: str,
    president: str,
    title: str = "",
    date: str = "",
) -> list[dict[str, str]]:
    """Construye los mensajes de chat para el segmentador."""
    settings = config.project().get("segmentation", {})
    system = SYSTEM_PROMPT.format(min_answer_words=settings.get("min_answer_words", 8))
    user = USER_TEMPLATE.format(
        president=president,
        title=title,
        date=date,
        clarity_labels=", ".join(config.clarity_labels()),
        transcript=transcript,
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
