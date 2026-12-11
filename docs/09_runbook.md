# Runbook de operación

## 1. Requisitos

### 1.1 Núcleo (obligatorio)

- Python ≥ 3.11
- `pandas`, `numpy`, `scikit-learn`, `PyYAML`, `pydantic`, `requests`,
  `beautifulsoup4`, `pdfplumber`, `pytest`

```bash
python -m pip install -e ".[dev]"
```

### 1.2 Extras opcionales

| Extra | Instala | Uso |
|---|---|---|
| `[ml]` | torch, transformers, datasets | Fine-tuning de encoders |
| `[asr]` | faster-whisper, pyannote.audio | Transcripción y diarización |
| `[llm]` | openai | Segmentación y zero-shot |

```bash
python -m pip install -e ".[ml]"
python -m pip install -e ".[asr]"
python -m pip install -e ".[llm]"
```

### 1.3 Verificación

```bash
python scripts/check_environment.py
python -m colombia_qevasion.cli check
```

## 2. Flujo completo (paso a paso)

### Paso 0 — Preparar

```bash
git clone https://github.com/rtoroh/colombia-qevasion.git
cd colombia-qevasion
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
```

### Paso 1 — Inventario

```bash
python -m colombia_qevasion.cli inventory --seed data/examples/sources_seed.csv
```

Salida: `data/interim/inventory.csv` y resumen por presidente/estado.

### Paso 2 — Descarga

```bash
# Prueba sin descargar
python -m colombia_qevasion.cli fetch --inventory data/interim/inventory.csv --limit 5 --dry-run

# Descarga real
python -m colombia_qevasion.cli fetch --inventory data/interim/inventory.csv --out data/raw
```

Si un portal devuelve 403, descarga manualmente y registra el archivo.

### Paso 3 — Transcripción y diarización

Requiere `[asr]` y, para diarización, `HF_TOKEN` con acceso a pyannote.

```bash
export HF_TOKEN=...          # Linux/macOS
$env:HF_TOKEN="..."          # PowerShell

python -m colombia_qevasion.cli transcribe --input data/raw/audio --out data/interim/transcripts --model large-v3 --device cuda
```

Notas:

- `--device auto` elige GPU si existe.
- Sin GPU, `--model small` para pruebas (calidad baja).
- La diarización se ejecuta con `transcribe/diarize.py`; revisa `start`/`end`.

### Paso 4 — Segmentación

```bash
python -m colombia_qevasion.cli segment --input data/interim/transcripts --out data/processed/pairs.csv --method rules
```

Con LLM:

```bash
python -m colombia_qevasion.cli segment --input data/interim/transcripts --out data/processed/pairs_llm.csv --method llm
```

Revisa manualmente los pares con `confidence < 0.7`.

### Paso 5 — Anotación

```bash
python -m colombia_qevasion.cli export-annotation --pairs data/processed/pairs.csv --out annotation/tasks.json
```

1. Importa `tasks.json` en Label Studio con `annotation/labelstudio_config.xml`.
2. Anota con 3 usuarios.
3. Exporta resultados.

```bash
python -m colombia_qevasion.cli import-annotation --results annotation/export.json --out annotations/annotations_long.csv
python -m colombia_qevasion.cli iaa --annotations annotations/annotations_long.csv --out annotations/iaa.json
python -m colombia_qevasion.cli adjudicate --annotations annotations/annotations_long.csv --out annotations/annotations_adjudicated.csv
```

### Paso 6 — Dataset

```bash
python -m colombia_qevasion.cli build --pairs data/processed/pairs.csv --annotations annotations/annotations_adjudicated.csv --out data/processed --name qa_dataset
python -m colombia_qevasion.cli validate --dataset data/processed/qa_dataset.csv --out data/processed/validation.json
```

`build` devuelve código 1 si hay errores.

### Paso 7 — Modelos

```bash
# Baseline obligatorio (CPU)
python -m colombia_qevasion.cli train-sklearn --dataset data/processed/qa_dataset.csv --task clarity --out outputs/sklearn

# Encoder (GPU)
python -m colombia_qevasion.cli train-encoder --dataset data/processed/qa_dataset.csv --model dccuchile/bert-base-spanish-wwm-cased --task clarity --out outputs/beto --epochs 3

# Reporte
python -m colombia_qevasion.cli report --metrics outputs/sklearn --out reports/generated/resultados.md
```

## 3. GPU

### 3.1 Verificar CUDA

```bash
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

### 3.2 Memoria

| Modelo | VRAM mínima | Batch sugerido |
|---|---|---|
| BETO base | 8 GB | 16 |
| RoBERTa-BNE | 8 GB | 16 |
| mDeBERTa-v3 | 12 GB | 8 |
| XLM-R large | 16 GB | 8 |
| LoRA 8B | 24 GB | 2 + gradient accumulation |

Si hay OOM:

```bash
--batch-size 4  # o menos
```

o usa `gradient_accumulation_steps` en `config/models.yaml`.

## 4. Solución de errores

| Error | Causa | Solución |
|---|---|---|
| `ModuleNotFoundError: colombia_qevasion` | Paquete no instalado | `python -m pip install -e .` |
| `No module named faster_whisper` | Falta extra ASR | `pip install -e ".[asr]"` |
| `HF_TOKEN` ausente | Diarización sin token | Crear token con acceso a pyannote |
| `CUDA out of memory` | Batch o modelo grande | Bajar batch, modelo pequeño, acumulación |
| `requests` 403/429 | Bloqueo o límite | Descarga manual, esperar, usar espejo |
| PDF sin texto | Escaneado | OCR (Tesseract, pendiente) |
| `alpha is nan` | Ítems sin ≥ 2 anotaciones | Revisar importación |
| `ValueError: etiqueta inválida` | Etiqueta fuera de taxonomía | Corregir CSV |
| Split con clase única en test | Muy pocos datos | Estratificar o aumentar muestra |
| `UnicodeDecodeError` | Archivo no UTF-8 | Convertir a UTF-8 |

## 5. Reanudación

- Cada etapa escribe archivos por fuente.
- Para reanudar descargas:

```python
import pandas as pd

inv = pd.read_csv("data/interim/inventory.csv")
pending = inv[inv["status"] != "downloaded"]
pending.to_csv("data/interim/inventory_pending.csv", index=False)
```

- Para reanudar transcripción, omite los `source_id` que ya tienen JSON.
- Los archivos se sobrescriben al re-ejecutar la etapa.

## 6. Limpieza

```bash
# Windows
Remove-Item -Recurse -Force data\processed\demo

# Linux/macOS
rm -rf data/processed/demo
```

No borres `data/examples/`: es la semilla versionada.

## 7. Demo como smoke test

```bash
python -m colombia_qevasion.cli demo --out data/processed/demo --n-sources 10 --pairs-per-source 6
```

Debe terminar con `validation_ok: true`. Si falla, revisa los logs.

## 8. Contacto técnico

- Abre un issue con la etiqueta `bug`.
- Incluye salida de `python scripts/check_environment.py`.
- Adjunta el comando exacto y el traceback.
