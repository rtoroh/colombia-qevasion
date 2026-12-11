# Dataset Card — QEvasion Colombia

> **Plantilla.** Completar cuando el corpus real esté construido. La demo
> sintética no es un dataset publicable.

## Identificación

| Campo | Valor |
|---|---|
| Nombre | QEvasion Colombia |
| Versión | {{VERSION}} |
| Fecha | {{FECHA}} |
| Autores | {{AUTORES}} |
| Contacto | {{CONTACTO}} |
| Licencia (anotaciones) | CC BY-NC-SA 4.0 |
| Licencia (código) | MIT |
| Idioma | Español (Colombia) |
| Dominio | Discurso político, entrevistas |

## Descripción

Corpus de pares pregunta-respuesta entre un entrevistador (periodista, moderador
o ciudadano) y el presidente de Colombia en ejercicio, entre el 7 de agosto de
2002 y el 11 de diciembre de 2026.

Cada par incluye:

- pregunta literal del tercero,
- respuesta literal del presidente,
- metadatos de fuente (URL, fecha, medio, timestamps),
- etiqueta de claridad (3 clases),
- etiqueta de técnica de evasión (9–11 clases, condicional),
- banderas de calidad.

## Composición

| Presidente | Período | Pares |
|---|---|---:|
| Álvaro Uribe | 2002–2010 | {{URIBE}} |
| Juan Manuel Santos | 2010–2018 | {{SANTOS}} |
| Iván Duque | 2018–2022 | {{DUQUE}} |
| Gustavo Petro | 2022–2026 | {{PETRO}} |
| Abelardo de la Espriella | 2026 | {{ESPRIELLA}} |
| **Total** | | **{{TOTAL}}** |

### Etiquetas

| Claridad | n | % |
|---|---:|---:|
| Clear Reply | {{CR}} | {{CR_PCT}} |
| Ambiguous | {{AM}} | {{AM_PCT}} |
| Clear Non-Reply | {{CNR}} | {{CNR_PCT}} |

| Evasión | n |
|---|---:|
| Explicit | {{EXPLICIT}} |
| Implicit | {{IMPLICIT}} |
| Dodging | {{DODGING}} |
| General | {{GENERAL}} |
| Deflection | {{DEFLECTION}} |
| Partial/half-answer | {{PARTIAL}} |
| Declining to answer | {{DECLINING}} |
| Claims ignorance | {{IGNORANCE}} |
| Clarification | {{CLARIFICATION}} |
| Contradictory | {{CONTRADICTORY}} |
| Diffusion | {{DIFFUSION}} |

## Formatos

- `qa_dataset.csv` — UTF-8, una fila por par.
- `qa_dataset.jsonl` — una línea JSON por par.
- `qa_dataset.meta.json` — hashes, conteos y validación.
- `split/train.csv`, `split/test.csv` — split agrupado por fuente.

## Recolección

- Fuentes públicas: archivos oficiales, prensa, YouTube, archivo audiovisual.
- Texto oficial cuando existe; ASR (Whisper large-v3) + diarización (pyannote)
  cuando no.
- Segmentación híbrida con verificación humana.
- Deduplicación por similitud TF-IDF (umbral 0.92).

## Anotación

- 3 anotadores ciegos por ítem.
- Codebook v{{CODEBOOK_VERSION}}.
- Alpha de Krippendorff: {{ALPHA_CLARIDAD}} (claridad), {{ALPHA_EVASION}} (evasión).
- Adjudicación por mayoría + adjudicador humano.

## Usos previstos

- Clasificación de claridad de respuestas.
- Clasificación de técnicas de evasión.
- Análisis del discurso político.
- Evaluación de modelos en español.

## Usos no previstos

- Vigilancia o perfilamiento de personas.
- Moderación automática de discurso político.
- Evaluación de veracidad.
- Publicidad política.
- Decisiones que afecten derechos.

## Sesgos

1. **Disponibilidad:** más material de ciertos presidentes y medios.
2. **Formato:** las entrevistas no son una muestra aleatoria del discurso.
3. **Transcripción:** errores de ASR en material audiovisual.
4. **Anotador:** subjetividad en la frontera `Ambiguous` / `Clear Non-Reply`.
5. **Cobertura:** De la Espriella tiene una ventana de ~4 meses.

## Limitaciones

- No captura gesto, tono ni contexto de la sala.
- Las etiquetas son juicios humanos, no verdad objetiva.
- El corpus no permite inferir intención ni honestidad.
- No se redistribuye el texto completo de terceros.

## Consideraciones éticas

- Sin datos personales sensibles.
- Sin menores ni víctimas identificables.
- Procedimiento de retirada disponible.
- Uso exclusivamente de investigación.

## Licencias y atribución

- Anotaciones y documentación: CC BY-NC-SA 4.0.
- Código: MIT.
- Texto y audiovisual: de sus autores o medios; no se redistribuye.
- Taxonomía: QEvasion (Konstantinos et al., 2024), CC BY-NC-ND 4.0.

## Citación

```bibtex
@misc{colombia_qevasion_2026,
  title  = {QEvasion Colombia: corpus y baselines de evasión de preguntas presidenciales (2002-2026)},
  author = {Equipo QEvasion Colombia},
  year   = {2026},
  url    = {https://github.com/REEMPLAZAR/colombia-qevasion}
}
```

## Mantenimiento

- Versión semántica (`MAJOR.MINOR.PATCH`).
- Cambios de etiquetas → `MAJOR`.
- Nuevos pares sin cambiar taxonomía → `MINOR`.
- Correcciones de metadatos → `PATCH`.

## Contacto

{{CONTACTO}}
