# Registro de decisiones (ADR)

Formato: contexto → decisión → consecuencias. Cada decisión tiene un identificador
estable (`D-XXX`).

---

## D-001 — Replicar QEvasion como marco de referencia

**Contexto:** se pide replicar CLARITY-SemEval-2026 / QEvasion y construir una
versión colombiana.

**Decisión:** adoptar la unidad de análisis y la taxonomía de QEvasion
(`interview_question`, `interview_answer`, 3 clases de claridad, 9 de evasión),
sin copiar su dataset.

**Consecuencias:** comparabilidad conceptual; obligación de citar y respetar
CC BY-NC-ND 4.0; no se publica un derivado de QEvasion.

---

## D-002 — Unidad de análisis: solo preguntas de terceros

**Contexto:** en entrevistas hay preguntas del periodista, del presidente y de
otros invitados.

**Decisión:** solo se anotan preguntas formuladas por un tercero y dirigidas al
presidente. La respuesta incluye todos los turnos del presidente hasta la
siguiente pregunta.

**Consecuencias:** corpus más limpio y comparable; se excluyen monólogos y
discursos sin ronda de preguntas.

---

## D-003 — Tres clases de claridad y nueve de evasión (+2 opcionales)

**Contexto:** la taxonomía de QEvasion tiene 9 clases de evasión; algunos trabajos
añaden `Contradictory` y `Diffusion`.

**Decisión:** mantener las 9 clases base y dejar `Contradictory` y `Diffusion`
como opcionales, sujetas al piloto.

**Consecuencias:** si el piloto muestra soporte < 10, se colapsan o se eliminan y
se documenta.

---

## D-004 — Cuotas por presidente

**Contexto:** la cobertura mediática es desigual.

**Decisión:** cuotas Uribe 750, Santos 700, Duque 650, Petro 850, De la Espriella
150 (total 3.100).

**Consecuencias:** el déficit de De la Espriella se compensa con Uribe y Petro y se
declara. No se inventan pares.

---

## D-005 — De la Espriella con cobertura limitada

**Contexto:** su mandato inicia el 7 de agosto de 2026; el corte es el 11 de
diciembre de 2026 (~4 meses).

**Decisión:** incluirlo con cuota de 150 y reportar la cobertura real.

**Consecuencias:** muestra pequeña; los resultados por presidente se interpretan
con cautela.

---

## D-006 — Fuentes: texto oficial primero, ASR después

**Contexto:** el ASR es costoso y ruidoso; parte del archivo ya tiene texto.

**Decisión:** prioridad a texto oficial con turnos; ASR solo cuando no hay texto.

**Consecuencias:** menor costo y mayor fidelidad; el ASR se reserva para video y
audio de archivo.

---

## D-007 — Segmentación híbrida (reglas + LLM + humano)

**Contexto:** las reglas son deterministas pero rígidas; el LLM es flexible pero
puede inventar.

**Decisión:** reglas como base, LLM como apoyo, verificación humana obligatoria.

**Consecuencias:** el texto debe ser literal; los pares con baja confianza se
revisan al 100%.

---

## D-008 — Consejos de Ministros fuera del corpus principal

**Contexto:** son intervenciones del presidente sin pregunta de un tercero.

**Decisión:** se registran con `source_type=consejo_ministros` pero no generan
pares QA del corpus principal.

**Consecuencias:** se pueden usar para análisis complementario, no para la tarea.

---

## D-009 — Triple anotación ciega

**Contexto:** la tarea es subjetiva en la frontera `Ambiguous` / `Clear Non-Reply`
(hoy `Ambivalent` / `Clear Non-Reply`, ver D-021).

**Decisión:** 3 anotadores independientes por ítem, sin ver etiquetas ajenas.

**Consecuencias:** mayor costo; permite calcular alpha y detectar clases confusas.

---

## D-010 — Alpha de Krippendorff como medida de acuerdo

**Contexto:** hay datos faltantes y más de dos anotadores.

**Decisión:** alpha nominal, con IC bootstrap.

**Consecuencias:** robusto a faltantes; requiere ≥ 2 anotaciones por ítem.

---

## D-011 — Adjudicación por mayoría + adjudicador humano

**Contexto:** la mayoría simple no resuelve empates ni desacuerdos sistemáticos.

**Decisión:** mayoría automática; empates y casos dudosos al adjudicador.

**Consecuencias:** trazabilidad completa de los votos y de la decisión final.

---

## D-012 — Splits agrupados por fuente + LOPO

**Contexto:** una entrevista puede aportar varios pares; separarlos al azar infla
las métricas.

**Decisión:** split principal agrupado por `source_id`/`url`; LOPO como evaluación
de generalización.

**Consecuencias:** métricas más realistas; menos datos efectivos por split.

---

## D-013 — Macro-F1 como métrica principal

**Contexto:** clases desbalanceadas.

**Decisión:** macro-F1 con IC bootstrap; accuracy como referencia.

**Consecuencias:** se penaliza ignorar clases minoritarias.

---

## D-014 — Baseline TF-IDF obligatorio

**Contexto:** no todos los revisores tienen GPU.

**Decisión:** TF-IDF + LogisticRegression como baseline offline y prueba de humo.

**Consecuencias:** cualquier revisor puede reproducir el pipeline mínimo.

---

## D-015 — Corrección de bugs del código original

**Contexto:** `encoder_train.py` de QEvasion tenía `pd` sin importar y usaba
`dataset["train"]` sobre un DataFrame.

**Decisión:** corregir en `models/encoder.py` y documentarlo.

**Consecuencias:** el fine-tuning funciona; se mantiene la compatibilidad de
columnas.

---

## D-016 — Licencias separadas para código y datos

**Contexto:** el código y las anotaciones tienen regímenes distintos; el texto de
terceros no se puede redistribuir.

**Decisión:** MIT para código; CC BY-NC-SA 4.0 para anotaciones y documentación;
texto y audiovisual no se redistribuyen.

**Consecuencias:** claridad legal; el dataset público contiene extractos y
metadatos, no transcripciones completas.

---

## D-017 — Demo sintética como contrato de integración

**Contexto:** los revisores no siempre tienen GPU, red o acceso a datos.

**Decisión:** una demo genera transcripciones sintéticas, segmenta, simula
anotadores, calcula IAA, construye dataset y entrena TF-IDF.

**Consecuencias:** revisión en < 5 minutos; los textos están marcados como
sintéticos y no se usan como corpus.

---

## D-018 — Español como idioma del proyecto

**Contexto:** el equipo y los revisores son hispanohablantes; el corpus es
colombiano.

**Decisión:** documentación, codebook y mensajes en español; nombres de código y
columnas en inglés para compatibilidad con QEvasion.

**Consecuencias:** menor fricción para anotadores; interoperabilidad con el
ecosistema.

---

## D-019 — Cegamiento parcial del nombre del presidente

**Contexto:** la figura política puede sesgar la etiqueta.

**Decisión:** en 200 ítems de control se oculta nombre y fecha.

**Consecuencias:** permite medir sesgo de figura; requiere instrumentación en
Label Studio.

---

## D-020 — No inventar pares para alcanzar cuotas

**Contexto:** la presión por llegar a 3.100 puede tentar a rellenar.

**Decisión:** la cobertura real se reporta; el déficit se compensa y se declara.

**Consecuencias:** corpus más pequeño pero honesto; el informe explica la brecha.

---

## D-021 — Taxonomía jerárquica v2.0 alineada con QEvasion

**Contexto:** la taxonomía v1.0 describía `Explicit` como rechazo a responder
(que en realidad es `Declining to answer`), marcaba la técnica como condicional,
usaba `Ambiguous` en lugar de `Ambivalent` y mantenía `Contradictory` y
`Diffusion` en el núcleo. La revisión previa al piloto pidió alineación exacta
con Thomas et al. (EMNLP Findings 2024, Tabla 4), el dataset
`ailsntua/QEvasion` y CLARITY-SemEval-2026 Task 6.

**Decisión:** adoptar la jerarquía de dos niveles con técnica **obligatoria en
todos los ítems**: `Explicit` bajo `Clear Reply`; `Implicit`, `Dodging`,
`General`, `Deflection` y `Partial/half-answer` bajo `Ambivalent`;
`Declining to answer`, `Claims ignorance` y `Clarification` bajo
`Clear Non-Reply`. Renombrar `Ambiguous` → `Ambivalent` (rename duro, sin
alias). `Contradictory` y `Diffusion` salen del núcleo a una sección
`extended` desactivada. El mapeo técnica→claridad se valida en `schema.py`
(validador de modelo) y `dataset/validate.py` (error de dataset); bajo
`Clear Reply` la adjudicación fija la técnica en `Explicit`.

**Consecuencias:** el dataset es directamente comparable con QEvasion y
SemEval-2026; la regla de consistencia se invierte (antes se vaciaba la técnica
bajo `Clear Reply`, ahora siempre es `Explicit`); los CSV antiguos con
`Ambiguous` quedan invalidados por diseño (no hay corpus real anotado todavía;
solo la demo sintética, que se regenera).

**Alternativas consideradas:** (a) alias de entrada `Ambiguous`→`Ambivalent`
(descartado: invita a inconsistencia silenciosa); (b) eliminar
`Contradictory`/`Diffusion` por completo (descartado: conservan trabajo de
definición útil como extensión exploratoria).

**Fecha:** 2026-12-11

---

## Plantilla para nuevas decisiones

```markdown
## D-0XX — Título

**Contexto:** ...

**Decisión:** ...

**Consecuencias:** ...

**Alternativas consideradas:** ...

**Fecha:** YYYY-MM-DD
```
