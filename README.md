# QEvasion Colombia

[![CI](https://github.com/rtoroh/colombia-qevasion/actions/workflows/ci.yml/badge.svg)](https://github.com/rtoroh/colombia-qevasion/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230.svg)](https://github.com/astral-sh/ruff)

Pipeline reproducible para construir, anotar y evaluar un corpus de **evasión de preguntas** de los presidentes de Colombia entre 2002 y 2026.

El proyecto adapta la tarea y la taxonomía de [QEvasion / CLARITY-SemEval-2026](https://github.com/konstantinosftw/Question-Evasion) al español colombiano:

- **Tarea 1 — Claridad:** `Clear Reply`, `Ambivalent`, `Clear Non-Reply`.
- **Tarea 2 — Técnica (obligatoria en todos los ítems):** 9 clases jerárquicas del paper (`Explicit` bajo `Clear Reply`; ver [`config/taxonomy.yaml`](config/taxonomy.yaml) y ADR D-021).

> **Estado:** el repositorio contiene el pipeline completo y una **demo sintética validada**. La recolección del corpus real de 3.100 pares es la siguiente fase (ver [`docs/12_plan_trabajo.md`](docs/12_plan_trabajo.md)). La demo no contiene citas reales: usa plantillas marcadas como sintéticas.

---

## Inicio rápido (5 minutos, sin GPU ni red)

```bash
python -m pip install -e ".[dev]"
python -m colombia_qevasion.cli demo --out data/processed/demo
```

Esto genera 40 entrevistas ficticias, las segmenta con las reglas reales, simula 3 anotadores, calcula Krippendorff's alpha, adjudica, construye el dataset y entrena el baseline TF-IDF. Al final imprime un resumen y escribe:

```
data/processed/demo/
├── transcripts/                 # 40 transcripciones sintéticas con turnos
├── processed/
│   ├── pairs.csv                # pares segmentados
│   ├── annotations_long.csv     # 3 anotadores por par
│   ├── annotations_adjudicated.csv
│   ├── iaa.json                 # alpha de claridad y evasión
│   └── qa_dataset.csv           # dataset consolidado
├── metrics/                     # métricas de los baselines
├── report.md                    # tabla comparativa
└── demo_summary.json
```

Verificación rápida:

```bash
python -m pytest -q          # 124 tests
python -m pytest -q --cov    # con cobertura (umbral minimo: 55%)
python -m colombia_qevasion.cli check
```

---

## Pipeline

```mermaid
flowchart LR
    A[Inventario<br/>sources.yaml] --> B[Descarga<br/>HTML / PDF / video]
    B --> C[ASR<br/>faster-whisper]
    B --> D[Texto oficial<br/>con turnos]
    C --> E[Diarización<br/>pyannote]
    E --> F[Alineación<br/>hablante-rol]
    D --> G[Segmentación<br/>reglas + LLM]
    F --> G
    G --> H[Deduplicación<br/>TF-IDF]
    H --> I[Anotación<br/>Label Studio]
    I --> J[IAA<br/>Krippendorff]
    J --> K[Adjudicación]
    K --> L[Dataset final<br/>CSV + JSONL]
    L --> M[Splits agrupados<br/>+ LOPO]
    M --> N[Baselines<br/>TF-IDF / BETO / LLM]
```

| Etapa | Módulo | Artefacto | Criterio de aceptación |
|---|---|---|---|
| Inventario | `ingest/inventory.py` | `data/interim/inventory.csv` | Toda fuente tiene URL, presidente, fecha y tipo |
| Descarga | `ingest/fetch.py` | `data/raw/*` + `.txt` | Texto extraído ≥ 30 palabras o estado explícito |
| Transcripción | `transcribe/asr.py` | JSON de turnos | Timestamps y detección de español |
| Diarización | `transcribe/diarize.py` | turnos con hablante | ≥ 2 hablantes en material con entrevistador |
| Segmentación | `segment/rules.py`, `segment/llm.py` | `pairs.csv` | Pregunta y respuesta literales, sin inventar texto |
| Anotación | `annotate/*` | CSV largo + adjudicado | 3 anotadores y alpha ≥ 0.67 |
| Dataset | `dataset/build.py` | `qa_dataset.csv/.jsonl` | Validación sin errores |
| Modelos | `models/*` | `*.metrics.json` | Macro-F1 con IC bootstrap |

---

## Estructura del repositorio

```
colombia-qevasion/
├── config/                  # project, taxonomy, sources, models
├── data/
│   ├── examples/            # semillas y ejemplos sintéticos
│   ├── raw/                 # no se versiona (derechos de terceros)
│   ├── interim/
│   └── processed/
├── src/colombia_qevasion/
│   ├── ingest/              # inventario, descarga, parsers
│   ├── transcribe/          # ASR, diarización, alineación
│   ├── segment/             # reglas, LLM, deduplicación
│   ├── annotate/            # Label Studio, IAA, adjudicación
│   ├── dataset/             # build, validate, convert
│   ├── models/              # splits, métricas, baselines
│   ├── cli.py               # interfaz `cqe`
│   └── demo.py              # demo sintética end-to-end
├── annotation/              # codebook, configuración Label Studio, piloto
├── docs/                    # metodología, pipeline, revisión, ética
├── reports/                 # plantillas de informe y dataset card
├── scripts/                 # utilidades (check_environment)
└── tests/                   # 124 pruebas unitarias (CI: Ubuntu + Windows, Python 3.10/3.12)
```

---

## Comandos principales

```bash
# Inventario y descarga
python -m colombia_qevasion.cli inventory --seed data/examples/sources_seed.csv
python -m colombia_qevasion.cli fetch --inventory data/interim/inventory.csv --limit 5 --dry-run

# Transcripción y segmentación (requiere extras)
python -m colombia_qevasion.cli transcribe --input data/raw/audio --out data/interim/transcripts
python -m colombia_qevasion.cli segment --input data/interim/transcripts --out data/processed/pairs.csv

# Anotación
python -m colombia_qevasion.cli export-annotation --pairs data/processed/pairs.csv --out annotation/tasks.json
python -m colombia_qevasion.cli import-annotation --results annotation/export.json --out annotations/long.csv
python -m colombia_qevasion.cli iaa --annotations annotations/long.csv --out annotations/iaa.json
python -m colombia_qevasion.cli adjudicate --annotations annotations/long.csv --out annotations/adjudicated.csv

# Dataset y modelos
python -m colombia_qevasion.cli build --pairs data/processed/pairs.csv --annotations annotations/adjudicated.csv --out data/processed
python -m colombia_qevasion.cli validate --dataset data/processed/qa_dataset.csv
python -m colombia_qevasion.cli convert --dataset data/processed/qa_dataset.csv --out data/processed/QEvasion_co.csv
python -m colombia_qevasion.cli split --dataset data/processed/qa_dataset.csv --out data/processed/split
python -m colombia_qevasion.cli train-sklearn --dataset data/processed/qa_dataset.csv --task clarity
python -m colombia_qevasion.cli train-encoder --dataset data/processed/qa_dataset.csv --model dccuchile/bert-base-spanish-wwm-cased
```

---

## Para revisores

Si tu tarea es **evaluar el pipeline y la metodología**, empieza por:

1. [`docs/08_guia_revisor.md`](docs/08_guia_revisor.md) — qué revisar, cómo verificarlo, rúbrica y red flags.
2. [`docs/01_metodologia.md`](docs/01_metodologia.md) — decisiones metodológicas y justificación.
3. [`docs/10_checklist_calidad.md`](docs/10_checklist_calidad.md) — checklist por etapa.
4. [`reports/review_findings_template.md`](reports/review_findings_template.md) — formato para registrar hallazgos.

Si tu tarea es **planeación y operación**, consulta:

- [`docs/13_recoleccion_datos.md`](docs/13_recoleccion_datos.md) — estrategia de recolección del corpus (capas, descubrimiento, yield pilot, ciclo semanal).
- [`docs/14_infraestructura.md`](docs/14_infraestructura.md) — dónde corre cada etapa (GPU local, Colab, Label Studio, CI) y costos.
- [`docs/15_cronograma_limitantes.md`](docs/15_cronograma_limitantes.md) — cronograma, limitantes y plan fast-track.

La demo está diseñada para que la revisión no dependa de GPU, red ni datos sensibles.

---

## Datos, licencias y ética

- **Código:** MIT (`LICENSE`).
- **Anotaciones y documentación:** CC BY-NC-SA 4.0 (`LICENSE-DATA.md`).
- **Texto de entrevistas y discursos:** pertenece a sus autores o medios. No se redistribuye; se guardan URL, fecha, timestamps y extractos.
- **QEvasion:** se usa su taxonomía con citación. Su licencia CC BY-NC-ND-4.0 no permite redistribuir versiones modificadas de su dataset; este corpus se construye desde fuentes públicas independientes.
- El corpus es para **investigación**. No debe usarse para censura, vigilancia ni evaluación de veracidad.

Ver [`docs/07_legal_etica.md`](docs/07_legal_etica.md).

---

## Citación

```bibtex
@misc{colombia_qevasion_2026,
  title  = {QEvasion Colombia: corpus y baselines de evasión de preguntas presidenciales (2002-2026)},
  author = {Equipo QEvasion Colombia},
  year   = {2026},
  note   = {Repositorio de investigación},
  url    = {https://github.com/rtoroh/colombia-qevasion}
}
```

Citación de la tarea original:

```bibtex
@inproceedings{konstantinos2024never,
  title     = {"I Never Said That": A dataset, taxonomy and baselines on response clarity classification},
  author    = {Thomas, Konstantinos and others},
  booktitle = {Findings of EMNLP},
  year      = {2024}
}
```

---

## Roadmap

| Fase | Estado |
|---|---|
| F0. Réplica QEvasion | Pendiente de ejecutar con GPU |
| F1. Inventario de fuentes | Semilla creada |
| F2. ASR + diarización | Código listo |
| F3. Segmentación | Reglas + LLM listos |
| F4. Anotación | Codebook y Label Studio listos |
| F5. Baselines | TF-IDF validado; encoders listos |
| F6. Informe | Plantillas listas |
