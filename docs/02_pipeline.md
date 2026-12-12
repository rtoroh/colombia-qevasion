# Pipeline técnico

## 1. Vista general

```mermaid
flowchart TD
    S[sources_seed.csv] --> I[inventory]
    I --> F[fetch]
    F -->|HTML/PDF| P[texto + turnos]
    F -->|video/audio| A[ASR + diarización]
    A --> AL[alineación hablante-rol]
    P --> SG[segmentación]
    AL --> SG
    SG --> DD[deduplicación]
    DD --> EX[export Label Studio]
    EX --> AN[anotación x3]
    AN --> IA[IAA]
    IA --> AD[adjudicación]
    AD --> BD[build + validate]
    BD --> SP[split / LOPO]
    SP --> ML[baselines]
    ML --> RP[report]
```

## 2. Contratos por etapa

| Etapa | Entrada | Salida | Invariantes |
|---|---|---|---|
| Inventario | `data/examples/sources_seed.csv` | `data/interim/inventory.csv` | `source_id` único; URL y presidente presentes |
| Descarga | `inventory.csv` | `data/raw/{id}.html/.pdf/.txt` + `fetch_manifest.json` | No se sobrescribe sin registrar estado |
| ASR | audio/video | `data/interim/transcripts/{id}.json` | Turnos con `start`/`end`; idioma `es` |
| Diarización | audio/video | turnos con `speaker` | ≥ 2 hablantes cuando hay entrevistador |
| Alineación | turnos ASR + diarización | turnos con `role` | Un rol por turno; presidente = mayor tiempo |
| Segmentación | turnos JSON | `pairs.csv` | Pregunta y respuesta literales; `pair_id` único |
| Deduplicación | `pairs.csv` | `pairs_dedup.csv` + `duplicates.csv` | Similitud ≥ umbral solo marca, no borra |
| Exportación | pares | `annotation/tasks.json` | Una tarea por par |
| Importación | export Label Studio | `annotations_long.csv` | 3 filas por par |
| IAA | anotaciones largas | `iaa.json` | Alpha por tarea y bootstrap |
| Adjudicación | anotaciones largas | `annotations_adjudicated.csv` | Etiqueta única por par o `UNRESOLVED` |
| Build | pares + adjudicado | `qa_dataset.csv/.jsonl/.meta.json` | Validación sin errores |
| Split | dataset | `train.csv`, `test.csv` | Cero `source_id` compartidos |
| Modelos | dataset | `*.metrics.json` | Métricas reproducibles con semilla |

## 3. Comandos por etapa

### 3.1 Inventario

```bash
python -m colombia_qevasion.cli inventory \
  --seed data/examples/sources_seed.csv \
  --out data/interim/inventory.csv
```

Salida esperada: resumen por presidente, estado y tipo de fuente.

### 3.2 Descarga

```bash
# Verificar sin descargar
python -m colombia_qevasion.cli fetch \
  --inventory data/interim/inventory.csv --limit 10 --dry-run

# Descargar
python -m colombia_qevasion.cli fetch \
  --inventory data/interim/inventory.csv --out data/raw
```

Si un portal bloquea `requests`, usar el navegador para descargar manualmente y
registrar el archivo en `data/raw` con el `source_id` correspondiente.

### 3.3 Transcripción

```bash
python -m colombia_qevasion.cli transcribe \
  --input data/raw/audio \
  --out data/interim/transcripts \
  --model large-v3 --device cuda
```

Notas:

- `--device auto` elige GPU si está disponible.
- En CPU usar `--model small` para pruebas; la calidad baja.
- La diarización se ejecuta aparte con `transcribe/diarize.py` (requiere `HF_TOKEN`).

### 3.4 Segmentación

```bash
python -m colombia_qevasion.cli segment \
  --input data/interim/transcripts \
  --out data/processed/pairs.csv \
  --method rules
```

Con LLM (requiere `OPENAI_API_KEY`):

```bash
python -m colombia_qevasion.cli segment \
  --input data/interim/transcripts \
  --out data/processed/pairs_llm.csv \
  --method llm
```

**Regla de oro:** el LLM propone; un humano verifica. Los pares con `confidence < 0.7`
deben revisarse al 100%.

### 3.5 Anotación

```bash
python -m colombia_qevasion.cli export-annotation \
  --pairs data/processed/pairs.csv \
  --out annotation/tasks.json

# ... importar Label Studio y anotar ...

python -m colombia_qevasion.cli import-annotation \
  --results annotation/export.json \
  --out annotation/annotations_long.csv

python -m colombia_qevasion.cli iaa \
  --annotations annotation/annotations_long.csv \
  --out annotation/iaa.json

python -m colombia_qevasion.cli adjudicate \
  --annotations annotation/annotations_long.csv \
  --out annotation/annotations_adjudicated.csv
```

### 3.6 Dataset

```bash
python -m colombia_qevasion.cli build \
  --pairs data/processed/pairs.csv \
  --annotations annotation/annotations_adjudicated.csv \
  --out data/processed \
  --name qa_dataset

python -m colombia_qevasion.cli validate \
  --dataset data/processed/qa_dataset.csv \
  --out data/processed/validation.json
```

`build` devuelve código 1 si hay errores de validación (no si solo hay advertencias).

### 3.7 Modelos

```bash
python -m colombia_qevasion.cli split \
  --dataset data/processed/qa_dataset.csv \
  --out data/processed/split

python -m colombia_qevasion.cli train-sklearn \
  --dataset data/processed/qa_dataset.csv \
  --task clarity --out outputs/sklearn

python -m colombia_qevasion.cli train-encoder \
  --dataset data/processed/qa_dataset.csv \
  --model dccuchile/bert-base-spanish-wwm-cased \
  --task clarity --out outputs/beto_clarity

python -m colombia_qevasion.cli report \
  --metrics outputs/sklearn --out reports/generated/resultados.md
```

## 4. Estructura de artefactos

```
data/
├── raw/
│   ├── URIBE-0001.html
│   ├── URIBE-0001.txt
│   └── fetch_manifest.json
├── interim/
│   ├── inventory.csv
│   └── transcripts/
│       └── PETRO-0001.json
└── processed/
    ├── pairs.csv
    ├── qa_dataset.csv
    ├── qa_dataset.jsonl
    ├── qa_dataset.meta.json
    ├── validation.json
    └── split/
        ├── train.csv
        └── test.csv
```

## 5. Reanudación y tolerancia a fallos

- Cada etapa escribe un archivo por fuente, no un único archivo monolítico.
- `fetch_manifest.json` registra el estado de cada descarga.
- Para reanudar, filtrar el inventario por `status != downloaded` y volver a ejecutar.
- La demo y los tests usan directorios temporales: no contaminan el corpus.
- Los archivos existentes se sobrescriben solo si la etapa se ejecuta de nuevo.

## 6. Requisitos de cómputo

| Tarea | CPU | GPU | Tiempo estimado |
|---|---|---|---|
| Demo (320 pares) | 2 núcleos | No | < 1 min |
| Tests | 2 núcleos | No | < 30 s |
| ASR 150 h de audio | 8 núcleos | RTX 4090 / A100 | 5–10 h |
| Diarización 150 h | 8 núcleos | 16 GB VRAM | 100–150 h |
| Segmentación reglas | 2 núcleos | No | minutos |
| Fine-tuning BETO (3.100 pares) | 8 núcleos | 8–16 GB VRAM | 20–40 min por época |
| LoRA 8B | 16 núcleos | 24 GB VRAM | 2–4 h |

Sin GPU se puede:

- ejecutar la demo y los tests,
- usar el baseline TF-IDF,
- segmentar texto oficial ya transcrito,
- exportar/importar anotaciones e calcular IAA.

## 7. Errores frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: colombia_qevasion` | Paquete no instalado | `pip install -e .` |
| `No module named faster_whisper` | Falta extra ASR | `pip install -e '.[asr]'` |
| `HF_TOKEN` ausente | Diarización sin token | Crear token con acceso a pyannote |
| `CUDA out of memory` | Modelo grande | Bajar batch, `--model small`, gradient accumulation |
| `requests` 403 | Portal bloquea bots | Descarga manual y registrar archivo |
| PDF sin texto | PDF escaneado | OCR (pendiente: agregar Tesseract) |
| Alpha `nan` | Sin ítems con ≥ 2 anotaciones | Revisar importación de Label Studio |
| Split con una sola clase en train | Muy pocos datos | Aumentar muestra o estratificar |

## 8. Demo como contrato de integración

La demo (`python -m colombia_qevasion.cli demo`) ejercita **todas** las etapas salvo
descarga, ASR y anotación humana real. Si la demo falla, el contrato de datos entre
módulos está roto en algún lugar verificable. Ver [`08_guia_revisor.md`](08_guia_revisor.md).
