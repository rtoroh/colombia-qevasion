# Esquema de datos

Este documento fija el contrato de columnas de cada artefacto. Cualquier cambio
rompe compatibilidad y debe registrarse en [`11_decisiones.md`](11_decisiones.md).

## 1. `sources_seed.csv` / `inventory.csv`

Una fila por fuente (entrevista, rueda de prensa, debate).

| Columna | Tipo | Obligatoria | Descripción |
|---|---|---|---|
| `source_id` | str | Sí | Identificador único, p. ej. `PETRO-0123` |
| `president` | str | Sí | Nombre completo canónico |
| `title` | str | No | Título de la entrevista o programa |
| `date` | date (ISO) | No | Fecha de emisión o publicación |
| `url` | str | No | URL verificable |
| `source_type` | enum | Sí | Ver §1.1 |
| `venue` | str | No | Medio, programa o entidad |
| `status` | enum | Sí | Ver §1.2 |
| `local_path` | str | No | Ruta del archivo descargado |
| `duration_s` | float | No | Duración en segundos (audio/video) |
| `notes` | str | No | Observaciones |

### 1.1 `source_type`

`entrevista_tv`, `entrevista_radio`, `entrevista_prensa`, `rueda_prensa`,
`debate`, `foro`, `consejo_ministros`, `discurso`, `desconocido`.

Los `consejo_ministros` y `discurso` **no** entran al corpus principal de pares
QA: no hay pregunta de un tercero. Se conservan para análisis complementario.

### 1.2 `status`

`pending`, `downloaded`, `texto_insuficiente`, `dry_run`, `error`, `sin_url`.

## 2. Transcripción `transcripts/{source_id}.json`

```json
{
  "source_id": "PETRO-0123",
  "president": "Gustavo Petro",
  "title": "Entrevista en ...",
  "date": "2024-03-15",
  "url": "https://...",
  "source_type": "entrevista_tv",
  "language": "es",
  "asr_model": "large-v3",
  "turns": [
    {"speaker": "SPEAKER_00", "role": "journalist", "text": "...", "start": 0.0, "end": 8.4},
    {"speaker": "SPEAKER_01", "role": "president", "text": "...", "start": 9.1, "end": 47.2}
  ]
}
```

Invariantes:

- `source_id` coincide con el nombre del archivo.
- Cada turno tiene `speaker`, `text` y, si viene de ASR, `start`/`end`.
- `role` puede ser `journalist`, `president` o `unknown`.

## 3. Pares `pairs.csv`

Salida de la segmentación. Es la entrada a la anotación.

| Columna | Tipo | Descripción |
|---|---|---|
| `pair_id` | str | `{source_id}-Q{NNN}`, único |
| `source_id` | str | Fuente de origen |
| `president` | str | Presidente que responde |
| `title` | str | Título de la fuente |
| `date` | date | Fecha de la fuente |
| `url` | str | URL de la fuente |
| `source_type` | str | Tipo de fuente |
| `question_order` | int | Posición de la pregunta en la fuente (1..N) |
| `question` | str | Pregunta literal del tercero |
| `answer` | str | Respuesta literal del presidente (turnos concatenados) |
| `start_ts` | float | Inicio del turno de respuesta (s) |
| `end_ts` | float | Fin del turno de respuesta (s) |
| `multiple_questions` | bool | La intervención contiene varias preguntas |
| `affirmative_questions` | bool | La pregunta admite sí/no |
| `inaudible` | bool | Fragmento relevante inaudible |
| `clarity_label` | str | Vacío hasta anotación |
| `evasion_label` | str | Vacío hasta anotación |
| `notes` | str | Observaciones de segmentación |

Reglas:

- `question` y `answer` **nunca** se parafrasean: son texto literal.
- Si la respuesta tiene menos de `min_answer_words`, el par no se emite.
- Si el presidente hace una pregunta retórica, **no** inicia un par nuevo.

## 4. Anotaciones largas `annotations_long.csv`

Tres filas por par (una por anotador).

| Columna | Tipo | Descripción |
|---|---|---|
| `pair_id` | str | Unidad anotada |
| `annotator` | str | Identificador del anotador (`ann1`, `ann2`, `ann3`) |
| `clarity_label` | str | `Clear Reply` / `Ambivalent` / `Clear Non-Reply` |
| `evasion_label` | str | Técnica; vacío si claridad es `Clear Reply` |
| `multiple_questions` | bool | Bandera |
| `affirmative_questions` | bool | Bandera |
| `inaudible` | bool | Bandera |
| `notes` | str | Comentarios libres |
| `duration_s` | float | Tiempo empleado (control de calidad) |

## 5. Anotaciones adjudicadas `annotations_adjudicated.csv`

Una fila por par, con la decisión final.

| Columna | Tipo | Descripción |
|---|---|---|
| `pair_id` | str | Unidad |
| `clarity_label` | str | Etiqueta final |
| `evasion_label` | str | Etiqueta final (vacía si `Clear Reply`) |
| `clarity_resolved` | bool | `False` si hubo empate sin adjudicador |
| `evasion_resolved` | bool | Ídem |
| `annotator1..3` | str | Votos individuales para trazabilidad |

`adjudicate_both(..., enforce_consistency=True)` limpia automáticamente
`evasion_label` cuando `clarity_label == "Clear Reply"`.

## 6. Dataset final `qa_dataset.csv` / `.jsonl`

Unión de pares y anotaciones adjudicadas.

Columnas: las de `pairs.csv` (excepto que `clarity_label`/`evasion_label` se
rellenan con la decisión adjudicada) más:

| Columna | Tipo | Descripción |
|---|---|---|
| `annotator1` | str | Voto del anotador 1 |
| `annotator2` | str | Voto del anotador 2 |
| `annotator3` | str | Voto del anotador 3 |
| `adjudicated` | bool | `True` si pasó por adjudicación |
| `duplicate_of` | str | `pair_id` del original si es duplicado marcado |
| `split_group` | str | Grupo de split (`source_id` o `url`) |

El `.meta.json` adjunto contiene:

```json
{
  "name": "qa_dataset",
  "created_at": "...",
  "rows": 3100,
  "columns": ["..."],
  "sha256": "...",
  "counts": {"by_president": {}, "by_clarity": {}, "by_evasion": {}},
  "validation": {"ok": true, "errors": [], "warnings": []}
}
```

## 7. Formato QEvasion `QEvasion_co.csv`

Salida de `convert`:

| Columna | Descripción |
|---|---|
| `interview_question` | Pregunta (mapea desde `question`) |
| `interview_answer` | Respuesta (mapea desde `answer`) |
| `question` | Copia de la pregunta; el código original la usa como texto de entrada |
| `label` | Etiqueta de la tarea seleccionada (`clarity` o `evasion`) |

Con `--metadata` se añaden `pair_id`, `president`, `date`, `source_type`,
`split_group`.

## 8. Splits

`data/processed/split/train.csv` y `test.csv` conservan todas las columnas.
Invariante verificada por `models/split.py`: ningún `split_group` aparece en
train y test a la vez.

## 9. Tipos y codificación

- Todos los archivos son **UTF-8**.
- CSV con encabezado, coma y comillas dobles.
- Booleanos como `True`/`False` en CSV y `true`/`false` en JSONL.
- Fechas en ISO 8601 (`YYYY-MM-DD`).
- Ausencia de valor: cadena vacía en CSV, `null` en JSONL.
