# Metodología

## 1. Pregunta de investigación

¿Cómo varía la claridad con que los presidentes de Colombia responden las preguntas
de periodistas y ciudadanos entre 2002 y 2026, y qué técnicas de evasión utilizan?

El proyecto no evalúa veracidad ni calidad moral del discurso. Evalúa una propiedad
discursiva observable: **si la respuesta aborda o elude el núcleo de la pregunta**.

## 2. Unidad de análisis

Un **par pregunta-respuesta**:

- La pregunta la formula un tercero (periodista, moderador, ciudadano, panelista).
- La respuesta la da el presidente.
- La respuesta comprende todos los turnos del presidente entre esa pregunta y la
  siguiente pregunta del entrevistador.

Se excluyen:

- Preguntas formuladas por el presidente (aunque aparezcan en la entrevista).
- Respuestas de ministros, voceros o invitados.
- Intervenciones sin pregunta identificable (monólogos, discursos sin ronda de preguntas).
- Preguntas sobre personas privadas o datos personales sensibles.

Esta unidad replica la de QEvasion y permite comparar resultados entre corpus.

## 3. Taxonomía

### 3.1 Claridad (tarea principal)

| Etiqueta | Definición operativa |
|---|---|
| `Clear Reply` | Aborda el núcleo y aporta información sustantiva |
| `Ambivalent` | Toca el tema pero no resuelve el núcleo |
| `Clear Non-Reply` | No aborda el núcleo: cambia de tema, declina o alega ignorancia |

### 3.2 Técnica de evasión (tarea secundaria)

Se anota solo cuando la claridad no es `Clear Reply`. Clases: `Explicit`, `Implicit`,
`Dodging`, `General`, `Deflection`, `Partial/half-answer`, `Declining to answer`,
`Claims ignorance`, `Clarification`. La técnica es **obligatoria en todos los
ítems** y jerárquica: `Explicit` bajo `Clear Reply`; `Implicit`, `Dodging`,
`General`, `Deflection` y `Partial/half-answer` bajo `Ambivalent`;
`Declining to answer`, `Claims ignorance` y `Clarification` bajo
`Clear Non-Reply` (ADR D-021).

La definición completa, ejemplos y árboles de decisión están en
[`../annotation/codebook_es.md`](../annotation/codebook_es.md).

## 4. Muestreo y cobertura

### 4.1 Cuotas objetivo

| Presidente | Período | Cuota |
|---|---|---:|
| Álvaro Uribe | 2002–2010 | 750 |
| Juan Manuel Santos | 2010–2018 | 700 |
| Iván Duque | 2018–2022 | 650 |
| Gustavo Petro | 2022–2026 | 850 |
| Abelardo de la Espriella | ago–dic 2026 | 150 |
| **Total** | | **3.100** |

### 4.2 Estrategia

1. **Prioridad 1 — texto oficial con turnos.** El archivo de Uribe ya contiene
   entrevistas con etiquetas "Pregunta"/"Presidente"; es la fuente más barata y fiable.
2. **Prioridad 2 — prensa escrita.** Entrevistas publicadas con pregunta y respuesta
   separadas.
3. **Prioridad 3 — video/audio.** Transcripción con Whisper large-v3 y diarización con
   pyannote; requiere verificación humana.
4. **Prioridad 4 — archivo audiovisual** (Señal Memoria) para completar vacíos.

### 4.3 Criterios de inclusión

- El entrevistado es el presidente en ejercicio.
- La pregunta es identificable y está dirigida al presidente.
- La respuesta tiene al menos 8 palabras y no es un saludo protocolar.
- La fuente tiene URL, fecha y medio verificables.
- El par no está duplicado de otra entrevista.

### 4.4 Criterios de exclusión

- Entrevistas ficticias, parodias o actuaciones.
- Fragmentos sin pregunta o con audio inaudible en el núcleo.
- Preguntas sobre menores, víctimas identificables o datos personales sensibles.
- Declaraciones atribuidas sin fuente primaria.

### 4.5 Cobertura de De la Espriella

Su mandato comienza el 7 de agosto de 2026. A la fecha de corte (11 de diciembre de
2026) hay ~4 meses de material. Si no se alcanzan 150 pares, el déficit se compensa con
Uribe y Petro y se reporta explícitamente. **No se inventan pares.**

## 5. Pipeline

1. **Inventario:** registrar fuentes con metadatos y estado.
2. **Descarga:** HTML/PDF/video; extracción de texto.
3. **Transcripción y diarización:** Whisper large-v3 + pyannote 3.1.
4. **Alineación:** asignar hablante a cada segmento y rol (presidente/periodista).
5. **Segmentación:** reglas + LLM; verificación humana.
6. **Deduplicación:** TF-IDF de caracteres, umbral 0.92.
7. **Anotación:** 3 anotadores ciegos, Label Studio.
8. **IAA y adjudicación:** Krippendorff's alpha; mayoría + adjudicador.
9. **Construcción y validación:** CSV/JSONL con trazabilidad.
10. **Modelado y evaluación:** splits agrupados y leave-one-president-out.

Detalle técnico en [`02_pipeline.md`](02_pipeline.md).

## 6. Anotación

- **3 anotadores** independientes por ítem (triple anotación completa).
- **Cegamiento:** no ven las etiquetas de los demás ni el nombre del presidente en un
  subconjunto de control de 200 ítems.
- **Piloto:** 100 ítems, codebook v1.1.
- **IAA:** Krippendorff's alpha nominal por tarea y por clase.
- **Umbral:** objetivo ≥ 0.67; mínimo 0.60 con plan de mejora.
- **Adjudicación:** mayoria; empates y desacuerdos van al adjudicador.
- **Auditoría:** 20 ítems semanales por el líder metodológico.

## 7. Evaluación

- **Split principal:** agrupado por fuente (`source_id`), 80/20. Evita que la misma
  entrevista caiga en train y test.
- **Generalización:** leave-one-president-out (LOPO).
- **Métrica principal:** macro-F1, con intervalos bootstrap al 95%.
- **Métricas secundarias:** accuracy, precision/recall/F1 por clase, matriz de confusión.
- **Baselines:** zero-shot LLM, TF-IDF + regresión logística, BETO, RoBERTa-BNE,
  mDeBERTa-v3, XLM-R y LoRA sobre Llama/Qwen.
- **Techo humano:** acuerdo entre anotadores como cota superior esperada.

Detalle en [`06_plan_evaluacion.md`](06_plan_evaluacion.md).

## 8. Validez

### 8.1 Constructo

La claridad se define por la relación pregunta-respuesta, no por la intención del
hablante. Es una medida observable y replicable, pero no captura toda la retórica
política (ironía, gesto, contexto).

### 8.2 Interna

- Codebook único y versionado.
- Triple anotación y adjudicación.
- Segmentación verificada contra el texto original.
- Splits sin fuga por entrevista.

### 8.3 Externa

- Cobertura de cinco presidentes con orientaciones políticas distintas.
- LOPO mide generalización entre gobiernos.
- Comparación con QEvasion en la misma taxonomía.

### 8.4 Limitaciones

1. **Sesgo de disponibilidad:** hay más material de unos presidentes y medios.
2. **Sesgo de transcripción:** el ASR introduce errores; se mitiga con revisión.
3. **Sesgo de selección:** las entrevistas no son una muestra aleatoria del discurso.
4. **Subjetividad:** la frontera `Ambivalent` / `Clear Non-Reply` es difusa.
5. **Contexto:** el corpus pierde gesto, tono y reacciones de la sala.
6. **Cobertura desigual:** De la Espriella tiene menos material.
7. **Licencias:** no se puede redistribuir el texto completo de terceros.

## 9. Reproducibilidad

- Configuración en `config/*.yaml`.
- Semillas fijas (`20260807`).
- Artefactos con metadatos y conteos.
- Tests unitarios y demo sintética.
- Comandos documentados en [`09_runbook.md`](09_runbook.md).
- CI en GitHub Actions.

## 10. Referencias

- Konstantinos et al. (2024). *"I Never Said That": A dataset, taxonomy and baselines
  on response clarity classification.* Findings of EMNLP.
- Repositorio QEvasion: https://github.com/konstantinosftw/Question-Evasion
- Dataset QEvasion: https://huggingface.co/datasets/ailsntua/QEvasion
- Krippendorff, K. (2011). *Computing Krippendorff's alpha-reliability.*
