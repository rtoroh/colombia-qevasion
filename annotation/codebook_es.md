# Codebook de anotación — QEvasion Colombia

**Versión:** 2.0 (jerárquica, alineada con QEvasion)
**Idioma:** español colombiano
**Unidad de análisis:** un par pregunta-respuesta (`pair_id`)
**Anotadores:** 3 por ítem, ciegos entre sí
**Adjudicador:** 1, resuelve desacuerdos

> Este codebook es una **adaptación operativa** de la taxonomía jerárquica de
> QEvasion (**Thomas** et al., EMNLP Findings 2024, Tabla 4) adoptada también por
> CLARITY-SemEval-2026 (Task 6). La técnica se anota **en todos los ítems** y
> queda determinada por la claridad (jerarquía de dos niveles). Cualquier cambio
> se registra en el historial de versiones.

---

## 1. Qué se anota

Cada ítem contiene:

- `question`: la pregunta formulada por un periodista, moderador o ciudadano.
- `answer`: la respuesta del presidente (todos sus turnos hasta la siguiente pregunta).
- Metadatos: presidente, fecha, medio, URL, timestamps.

Se anotan **dos tareas obligatorias para todo ítem**:

1. **Claridad** (nivel 1): ¿la respuesta contesta la pregunta?
2. **Técnica** (nivel 2, siempre): qué mecanismo describe la respuesta. Bajo
   `Clear Reply` la técnica es siempre `Explicit`.

Además se marcan tres banderas: pregunta múltiple, pregunta de sí/no, fragmento inaudible.

---

## 2. Reglas generales

1. **Lee la pregunta completa antes de leer la respuesta.** La pregunta define qué
   cuenta como respuesta.
2. **No uses conocimiento externo.** No importa si la cifra es verdadera o si el
   presidente cumple lo que promete. Solo importa si la respuesta aborda lo preguntado.
3. **No evalúes veracidad, tono, ideología ni calidad argumentativa.** Un dato falso
   puede ser `Clear Reply`; una respuesta educada puede ser `Clear Non-Reply`.
4. **La respuesta es el turno completo del presidente**, no una frase suelta.
5. **Si la pregunta tiene varias partes**, la respuesta debe abordar el núcleo. Si
   responde una parte y evade otra, es `Ambivalent` + `Partial/half-answer`.
6. **No completes información faltante.** Si el presidente dice "ya lo explicó el
   ministro", eso es evasión, no una respuesta.
7. **La técnica debe ser coherente con la claridad** (ver la jerarquía en §4). Si tu
   técnica candidata no pertenece al grupo de tu claridad, revisa la claridad.
8. **Ante duda genuina entre dos etiquetas**, elige la más cercana y anota la duda en
   `notes` (el adjudicador la revisará). No dejes el campo vacío.

---

## 3. Tarea 1 — Claridad (nivel 1)

### 3.1 `Clear Reply`

**Definición (QEvasion):** la respuesta admite **una sola interpretación**: la
información solicitada se declara de forma explícita y en la forma esperada.

**Criterios para asignarla:**

- Responde la pregunta tal como fue formulada.
- Si pide una cifra, da una cifra (aunque sea aproximada y explícitamente aproximada).
- Si pide una posición, la declara ("sí", "no", "estamos de acuerdo").
- Si pide explicar un hecho, lo explica.
- Puede ser breve e incluso incompleta en detalles, pero no elude el tema.

**Ejemplo ilustrativo (sintético):**

> **P:** ¿Cuál es la inversión prevista para salud en 2024?
> **R:** La inversión prevista es de cuatro billones de pesos y se ejecutará por trimestres.

**Contraejemplo:** "Vamos a invertir mucho más en salud" sin cifra ni compromiso
verificable no es `Clear Reply` si la pregunta pedía una cifra concreta.

---

### 3.2 `Ambivalent`

**Definición (QEvasion):** se ofrece una respuesta que **aparenta ser válida pero
admite múltiples interpretaciones**: toca el tema sin resolver su núcleo.

**Señales típicas:**

- "Estamos evaluando", "estamos trabajando", "hay avances" sin especificar.
- Responde una pregunta distinta pero relacionada.
- Da una cifra que no corresponde a lo preguntado.
- Responde solo una parte de una pregunta con varias partes.
- Cambia el marco ("el verdadero problema es otro") sin responder.
- Condiciona la respuesta a algo que no ocurrió ("si el Congreso aprueba...").
- Insinúa la respuesta sin declararla (requiere inferencia del oyente).

**Ejemplo ilustrativo:**

> **P:** ¿Por qué no ha avanzado la reforma agraria?
> **R:** Estamos trabajando con todos los sectores y evaluando las mejores alternativas para el país.

**Frontera con `Clear Non-Reply`:** si la respuesta menciona el tema pero no aporta
ningún contenido sustantivo sobre él, es `Ambivalent`. Si rehusa abiertamente
responder o ni siquiera aborda el tema, es `Clear Non-Reply`.

---

### 3.3 `Clear Non-Reply`

**Definición (QEvasion):** la respuesta **no aporta la información pedida**: el
hablante rehusa responder abierta o indirectamente, alega ignorancia o pide aclaración.

**Señales típicas:**

- "Esa pregunta la responderá el ministro", "no voy a entrar en ese tema".
- "No tengo los datos", "no puedo confirmarlo", "no sé".
- "¿A qué se refiere exactamente...?" sin responder nada.
- Agradecimientos o arengas que reemplazan por completo la respuesta.

**Ejemplo ilustrativo:**

> **P:** ¿Quién es el responsable de la infraestructura vial?
> **R:** No tengo ese dato a la mano; no podría confirmarlo hoy.

---

### 3.4 Árbol de decisión — Claridad

```
¿La respuesta admite una sola interpretación y declara la información pedida?
├── Sí .......................................................... Clear Reply
└── No
    ├── ¿Aparenta respuesta válida pero admite varias? .......... Ambivalent
    └── ¿Rehusa responder / alega ignorancia / pide aclaración? . Clear Non-Reply
```

Preguntas de control:

1. ¿Puedo escribir en una frase qué respondió el presidente a *esta* pregunta?
2. ¿La respuesta sería aceptable si un ciudadano la recibiera en una rueda de prensa?
3. ¿La respuesta tiene sentido si elimino la pregunta? Si sí, probablemente es evasión.

---

## 4. Tarea 2 — Técnica (nivel 2, obligatoria en todos los ítems)

Elige **una** técnica dominante, **coherente con la claridad asignada**:

| Claridad | Técnicas válidas |
|---|---|
| `Clear Reply` | `Explicit` |
| `Ambivalent` | `Implicit`, `Dodging`, `General`, `Deflection`, `Partial/half-answer` |
| `Clear Non-Reply` | `Declining to answer`, `Claims ignorance`, `Clarification` |

### 4.1 `Explicit` — bajo `Clear Reply`

**Definición (QEvasion):** la información solicitada se declara de forma clara y
directa, en la forma esperada por la pregunta.

> **P:** ¿Cuál es la inversión prevista para salud en 2024?
> **R:** Cuatro billones de pesos.

### 4.2 `Implicit` — bajo `Ambivalent`

La información se insinúa pero no se declara: obtener la respuesta requiere un paso
de inferencia del oyente.

> **P:** ¿Va a aumentar el presupuesto de seguridad?
> **R:** Con lo que se recupere de la corrupción sobraría plata para todo.

### 4.3 `Dodging` — bajo `Ambivalent`

Se ignora la pregunta por completo: no se reconoce y se pasa a otro asunto.

> **P:** ¿Qué opina de la crisis en la cárcel de Modelo?
> **R:** Permítame contarle una anécdota de mi visita al municipio.

### 4.4 `General` — bajo `Ambivalent`

La información dada es demasiado general o carece de la especificidad pedida.

> **P:** ¿Cuántas viviendas se construirán este año?
> **R:** Las necesarias para dignificar a las familias colombianas.

### 4.5 `Deflection` — bajo `Ambivalent`

Se inicia sobre el tema de la pregunta pero se desvía el foco hacia un punto
distinto del preguntado.

> **P:** ¿Por qué aumentaron los homicidios en el Caribe?
> **R:** El Caribe ha recibido una inversión histórica en turismo.

### 4.6 `Partial/half-answer` — bajo `Ambivalent`

Se ofrece solo una parte de la información solicitada. (En SemEval-2026 la clase
se abrevia como `Partial`.)

> **P:** ¿Cuánto se invertirá y en qué municipios?
> **R:** Vamos a invertir en los municipios más pobres. (No dice cuánto.)

### 4.7 `Declining to answer` — bajo `Clear Non-Reply`

Se reconoce la pregunta y se rehusa responder, directa o indirectamente, en ese
momento.

> **P:** ¿Discutirá la reforma política con el Congreso?
> **R:** No voy a profetizar lo que va a pasar en el Congreso.

### 4.8 `Claims ignorance` — bajo `Clear Non-Reply`

El hablante afirma no saber, no recordar o no disponer de la información solicitada.

> **P:** ¿Cuál es la cifra exacta del déficit?
> **R:** No tengo esa cifra a la mano; no podría confirmarla.

### 4.9 `Clarification` — bajo `Clear Non-Reply`

No se aporta la información y se pide aclaración o reformulación de la pregunta.

> **P:** ¿Va a subir los impuestos?
> **R:** ¿A qué se refiere exactamente cuando dice "subir"?

> **Nota:** `Contradictory` y `Diffusion` **no** forman parte del núcleo de 9
> clases. Quedan en la sección `extended` de `config/taxonomy.yaml` como
> extensión exploratoria, desactivada para el piloto.

---

## 5. Banderas

| Bandera | Regla |
|---|---|
| `multiple_questions` | La intervención del periodista contiene más de una pregunta diferenciable (más de un "?" o dos preguntas unidas por "y"). |
| `affirmative_questions` | La pregunta es de sí/no: admite "sí" o "no" como respuesta directa. |
| `inaudible` | Hay fragmentos relevantes corruptos o inaudibles en la transcripción. Se conserva el ítem, pero se marca. |

---

## 6. Casos especiales

### 6.1 Respuesta que empieza respondiendo y luego evade

Si la primera parte responde el núcleo y luego cambia de tema, suele ser `Clear Reply`
(la evasión posterior no borra la respuesta). Si la primera parte es solo un
reconocimiento y el núcleo queda sin responder, es `Ambivalent`.

### 6.2 Pregunta con varias partes

Se evalúa el **núcleo**. Si hay dos preguntas independientes y solo se responde una,
`Ambivalent` + `Partial/half-answer`. Si se responden ambas, `Clear Reply` + `Explicit`.

### 6.3 Respuesta "sí, pero..."

Un "sí" seguido de condiciones que vacían el compromiso es `Ambivalent`. Un "sí" claro
seguido de contexto es `Clear Reply` + `Explicit`.

### 6.4 Ataque al medio o al entrevistador

No es una respuesta. Si el ataque **reemplaza** la respuesta sin declarar que no
responderá, es `Ambivalent` + `Dodging` (ignora la pregunta y pasa a otro asunto).
Si además **declara** que no responderá, es `Clear Non-Reply` + `Declining to answer`.

### 6.5 Respuesta sobre el proceso, no sobre el fondo

"Ya está en trámite", "el decreto se firmó" puede ser `Clear Reply` si la pregunta era
sobre el estado del trámite. Si la pregunta pedía contenido y solo se responde con el
procedimiento, es `Ambivalent`.

### 6.6 Pregunta capciosa o presupuesta

Si el presidente rechaza la premisa y explica por qué, es `Clear Reply` + `Explicit`
(responde a la pregunta de fondo). Si solo rechaza sin explicar, `Ambivalent`.

### 6.7 Transcripción defectuosa

Si el fragmento clave es inaudible, marca `inaudible` y anota `Ambivalent` con nota.
No adivines el contenido.

---

## 7. Procedimiento en Label Studio

1. Lee la pregunta y la respuesta completas.
2. Asigna `clarity` (obligatorio).
3. Asigna `evasion` (obligatorio en **todos** los ítems; bajo `Clear Reply` es
   siempre `Explicit`).
4. Verifica la coherencia claridad ↔ técnica con la tabla de §4.
5. Marca las banderas que apliquen.
6. Si tienes una duda, escríbela en el campo `notes` del ítem.
7. No consultes a otros anotadores durante la tarea.
8. No busques la entrevista original: anota solo con el texto provisto.
9. Tiempo objetivo: 45–75 segundos por ítem.

---

## 8. Control de calidad

- **Piloto:** 100 ítems, discusión grupal, ajuste del codebook.
- **Triple anotación ciega** de todos los ítems.
- **Krippendorff's alpha** por tarea y por clase. Objetivo ≥ 0.67; mínimo aceptable 0.60.
- **Adjudicación:** el adjudicador revisa solo desacuerdos y empates.
- **Auditoría:** 20 ítems aleatorios por semana revisados por el líder metodológico.
- **Registro de cambios:** toda modificación al codebook se versiona y exige re-anotar
  los ítems afectados.

---

## 9. Resumen de etiquetas (jerarquía)

| Claridad | Técnica | Cuándo |
|---|---|---|
| `Clear Reply` | `Explicit` | La información pedida se declara directa y en la forma esperada |
| `Ambivalent` | `Implicit` | Se insinúa; requiere inferencia |
| `Ambivalent` | `Dodging` | Ignora la pregunta y pasa a otro asunto |
| `Ambivalent` | `General` | Demasiado general para lo pedido |
| `Ambivalent` | `Deflection` | Inicia en el tema y desvía el foco |
| `Ambivalent` | `Partial/half-answer` | Responde solo una parte |
| `Clear Non-Reply` | `Declining to answer` | Rehusa responder, directa o indirectamente |
| `Clear Non-Reply` | `Claims ignorance` | Alega no saber o no tener el dato |
| `Clear Non-Reply` | `Clarification` | Pide aclaración en lugar de responder |

---

## Historial de versiones

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-11 | Borrador inicial para piloto |
| 2.0 | 2026-12-11 | Jerarquía QEvasion de dos niveles (Thomas et al. 2024): técnica obligatoria en todos los ítems; `Explicit` bajo `Clear Reply`; `Ambiguous` renombrado a `Ambivalent`; descripciones corregidas contra la Tabla 4 del paper; `Contradictory`/`Diffusion` fuera del núcleo (sección `extended`). Ver ADR D-021. |
