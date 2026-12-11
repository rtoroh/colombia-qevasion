# Plan de trabajo

> **Nota:** este es el plan conservador de 24 semanas. Para la variante
> comprimida (fast-track de 1.000 pares en ~5 semanas, con la aritmética de
> limitantes y las palancas de compresión), ver
> [`15_cronograma_limitantes.md`](15_cronograma_limitantes.md).

## 1. Objetivo y alcance

Construir un corpus de **3.100 pares pregunta-respuesta** de presidentes de
Colombia (2002–2026), anotados en claridad y evasión, con pipeline reproducible,
informe técnico y materiales para revisión externa.

## 2. Estado actual

| Componente | Estado |
|---|---|
| Configuración y taxonomía | ✅ Completo |
| Pipeline (ingesta, ASR, segmentación, anotación, dataset, modelos) | ✅ Código completo |
| Tests unitarios | ✅ 26 pasan |
| Demo sintética | ✅ Funciona y valida |
| Codebook y Label Studio | ✅ v1.0 |
| Documentación | ✅ Completa |
| Corpus real | ⏳ Pendiente |
| Anotación humana | ⏳ Pendiente |
| Métricas con GPU | ⏳ Pendiente |

## 3. Fases

### F0 — Réplica QEvasion (1 semana)

- [ ] Descargar QEvasion y ejecutar su baseline original.
- [ ] Reproducir sus métricas de referencia.
- [ ] Documentar diferencias con este corpus.

**Salida:** `reports/replica_qevasion.md`.

### F1 — Inventario de fuentes (2 semanas)

- [ ] Ampliar `sources_seed.csv` a ≥ 400 fuentes.
- [ ] Verificar URL y estado.
- [ ] Registrar metadatos y cobertura.

**Salida:** `data/interim/inventory.csv` con ≥ 400 filas.

### F2 — Descarga y extracción (3 semanas)

- [ ] Descargar texto oficial y prensa.
- [ ] Extraer texto limpio.
- [ ] Identificar video/audio para ASR.

**Salida:** `data/raw/` + `fetch_manifest.json`.

### F3 — Transcripción y diarización (3 semanas)

- [ ] Whisper large-v3 sobre video/audio.
- [ ] Diarización con pyannote.
- [ ] Revisión de 20 turnos por fuente.

**Salida:** `data/interim/transcripts/*.json`.

### F4 — Segmentación y verificación (2 semanas)

- [ ] Segmentar con reglas + LLM.
- [ ] Revisión humana al 100% de baja confianza.
- [ ] Deduplicar.

**Salida:** `data/processed/pairs.csv` con ≥ 3.100 pares.

### F5 — Piloto de anotación (1 semana)

- [ ] 100 ítems, 3 anotadores.
- [ ] Alpha y ajuste del codebook.
- [ ] Codebook v1.1.

**Salida:** `annotation/pilot_results.json`.

### F6 — Anotación completa (6 semanas)

- [ ] Triple anotación de 3.100 pares.
- [ ] IAA semanal.
- [ ] Adjudicación.

**Salida:** `annotations/annotations_adjudicated.csv`.

### F7 — Dataset y validación (1 semana)

- [ ] Build + validate.
- [ ] Dataset card.
- [ ] Release interno.

**Salida:** `data/processed/qa_dataset.*` + `reports/dataset_card.md`.

### F8 — Modelos y evaluación (3 semanas)

- [ ] TF-IDF, zero-shot, BETO, RoBERTa-BNE, mDeBERTa, XLM-R, LoRA.
- [ ] Splits agrupados y LOPO.
- [ ] Análisis de error.

**Salida:** `outputs/*` + `reports/informe_tecnico.md`.

### F9 — Revisión externa y release (2 semanas)

- [ ] Revisión con [`08_guia_revisor.md`](08_guia_revisor.md).
- [ ] Corrección de hallazgos.
- [ ] Release público.

**Salida:** release v1.0.

## 4. Cronograma (24 semanas)

| Semana | Fase | Hito |
|---|---|---|
| 1 | F0 | Réplica |
| 2–3 | F1 | Inventario |
| 4–6 | F2 | Descarga |
| 7–9 | F3 | ASR |
| 10–11 | F4 | Pares |
| 12 | F5 | Piloto |
| 13–18 | F6 | Anotación |
| 19 | F7 | Dataset |
| 20–22 | F8 | Modelos |
| 23–24 | F9 | Release |

## 5. Equipo y dedicación

| Rol | Personas | Dedicación |
|---|---|---|
| Coordinación | 1 | 50% |
| Ingeniería de datos | 1 | 100% |
| Anotadores | 3 | 50% |
| Adjudicador | 1 | 25% |
| Líder metodológico | 1 | 30% |

## 6. Riesgos

| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| Portales caídos o bloqueados | Alta | Medio | Archivo web, descarga manual |
| ASR de baja calidad | Media | Alto | Revisión humana, `inaudible` |
| Alpha < 0.67 | Media | Alto | Piloto, ajuste de codebook |
| De la Espriella con pocos pares | Alta | Bajo | Compensar y declarar |
| Falta de GPU | Media | Alto | Baseline TF-IDF, nube |
| Restricciones de derechos | Media | Alto | Extractos, no texto completo |
| Retraso en anotación | Media | Medio | Lotes semanales, seguimiento |

## 7. Entregables

1. **Repositorio** con código, tests y documentación.
2. **Dataset** `qa_dataset.csv/.jsonl` + `dataset_card.md`.
3. **Informe técnico** `reports/informe_tecnico.md`.
4. **Materiales de anotación**: codebook, Label Studio, piloto, registro.
5. **Guía de revisor** y plantilla de hallazgos.
6. **Release** con licencias y aviso de atribución.

## 8. Definición de terminado

- [ ] Corpus ≥ 3.100 pares o cobertura declarada.
- [ ] Validación sin errores.
- [ ] Alpha ≥ 0.67 (o limitación documentada).
- [ ] Baselines ejecutados con splits correctos.
- [ ] Informe técnico y dataset card.
- [ ] Revisión externa sin hallazgos críticos abiertos.
- [ ] Release público con licencias.
