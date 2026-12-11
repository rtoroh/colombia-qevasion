# Infraestructura y entorno de ejecución

> Dónde corre cada etapa del pipeline, con qué hardware y a qué costo.
> Principio rector: **el sistema es un pipeline batch, no un servicio 24/7.**
> Ningún componente exige un servidor dedicado permanente; Label Studio corre
> solo durante la fase de anotación.

## 1. Matriz etapa → entorno

| Etapa | Entorno | Requisito real | Costo |
|---|---|---|---|
| Curación, inventario, `fetch` (minería cruda) | PC local (Windows o Linux) | CPU + internet | $0 |
| Segmentación por reglas, dedupe, `build`, `validate` | PC local | pandas/sklearn | $0 |
| ASR (Whisper large-v3) + diarización (pyannote) | GPU NVIDIA local ≥8 GB (ver §2) o Colab T4 | ~5–6 GB VRAM en fp16 | $0 |
| Fine-tuning BETO / XLM-R (baselines) | Colab T4 free o GPU local | 6–12 GB VRAM; horas, no días | $0 |
| Baseline zero-shot (LLM) | API de OpenAI — cero cómputo local | `OPENAI_API_KEY` | ~$3–8 para 3.100 pares |
| Label Studio (anotación) | Docker local (piloto) → VPS 2–4 GB RAM (~$10/mes) solo si hay anotadores remotos | solo durante la anotación | $0–20/mes temporal |
| CI (tests + demo) | GitHub Actions | repositorio público | $0 |
| Datos crudos | Disco local (no se redistribuyen por derechos) | ~30–75 GB si hay mucho video | $0 |

**Costo total realista del proyecto: $0–60 en nube + <$10 de API.**

## 2. GPU local (8 GB): qué cabe y qué no

| Tarea | ¿Cabe en 8 GB? | Notas |
|---|---|---|
| Whisper large-v3 (faster-whisper, fp16) | ✅ | ~5–6 GB VRAM; 10–20x tiempo real |
| pyannote speaker-diarization 3.1 | ✅ | requiere `HF_TOKEN` gratuito |
| BETO base, batch 12–16, seq 384, AMP | ✅ | ajustar batch si hay OOM |
| XLM-R large | ⚠️ justo | batch 6–8 o gradiente acumulado; mejor en Colab T4 |

**Regla práctica**: el ASR corre en local porque el video crudo (30–75 GB) ya
está en disco — subirlo a la nube duplicaría el tiempo. El fine-tuning puede
ir a Colab porque los datos de entrenamiento son un CSV de pocos MB.

## 3. Colab / Kaggle (nube gratuita)

- **Colab free**: T4 de 16 GB. Límites reales: sesiones de ~4 h máx,
  desconexión por inactividad (~90 min), GPU sujeta a disponibilidad, y el
  **disco se borra entre sesiones** → todo debe vivir en Google Drive montado.
- **Kaggle Notebooks** como plan B: 2× T4 y 30 h/semana gratis.
- **Patrón de trabajo**: `qa_dataset.csv` + código en Drive; el notebook instala
  el paquete, monta Drive, entrena y escribe `outputs/` de vuelta a Drive.
  Los checkpoints de BETO (~440 MB) caben en Drive sin problema.

## 4. Python y entornos

- El **núcleo** del paquete funciona en Python 3.10–3.14 (el CI prueba 3.10 y 3.12).
- Los **extras de ML** (`torch`, `faster-whisper`, `pyannote`) requieren un
  entorno dedicado con **Python 3.12**:

  ```powershell
  py -3.12 -m venv .venv312
  .venv312\Scripts\pip install -e ".[dev,ml,asr]"
  ```

- Riesgo documentado: en Python 3.14 el par `pytest-cov`/coverage crashea
  durante la recolección de tests. Workarounds: ejecutar cobertura con
  `py -3.12`, o exportar `COVERAGE_CORE=pytrace` (trazador puro Python, más
  lento pero estable).

## 5. Label Studio

- **Piloto y equipo local**: Docker en la PC de desarrollo, $0.
- **Equipo remoto**: VPS pequeño (2–4 GB RAM, ~$10/mes) con HTTPS y cuentas
  por anotador, activo **solo** durante las semanas de anotación.
- Decisión diferida: se toma cuando se confirme el equipo de anotación.
- El servidor aloja extractos de texto de terceros: acceso autenticado,
  sin distribución pública (ver [`07_legal_etica.md`](07_legal_etica.md)).

## 6. CI (GitHub Actions)

- Job `lint`: `ruff check` + `ruff format --check`.
- Job `test`: matriz **Ubuntu + Windows × Python 3.10/3.12**, cobertura con
  umbral (`pyproject.toml: [tool.coverage.report] fail_under`), smoke test de
  la demo en ubuntu-3.12.
- Windows en CI valida el entorno real de desarrollo (paths, encoding).

## 7. Variables de entorno necesarias

| Variable | Para qué | Dónde se usa |
|---|---|---|
| `HF_TOKEN` | Descargar pyannote diarization 3.1 | `transcribe/diarize.py` |
| `OPENAI_API_KEY` | Segmentación LLM y baseline zero-shot | `segment/llm.py`, `models/zero_shot.py` |
| `COLOMBIA_QEVASION_HOME` | (opcional) fijar raíz del proyecto | `config.py` |

## 8. Setup por fases

```
Fase 1 (recolección + reglas): PC local, venv Python 3.12, $0
Fase 2 (ASR):                  GPU local 8 GB (fp16) → 1–2 días de GPU en sesiones
Fase 3 (anotación):            Docker local (piloto) → VPS temporal solo con equipo remoto
Fase 4 (modelos):              Colab T4 free o GPU local (batch ajustado)
```

## 9. Referencias cruzadas

- Runbook operativo (comandos y errores): [`09_runbook.md`](09_runbook.md).
- Estrategia de recolección: [`13_recoleccion_datos.md`](13_recoleccion_datos.md).
- Cronograma y limitantes: [`15_cronograma_limitantes.md`](15_cronograma_limitantes.md).
