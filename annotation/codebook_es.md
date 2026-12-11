# Codebook de anotación — QEvasion Colombia

**Versión:** 1.0 (borrador para piloto)
**Idioma:** español colombiano
**Unidad de análisis:** un par pregunta-respuesta (`pair_id`)
**Anotadores:** 3 por ítem, ciegos entre sí
**Adjudicador:** 1, resuelve desacuerdos

> Este codebook es una **adaptación operativa** de la taxonomía de QEvasion
> (Konstantinos et al., EMNLP 2024). Las definiciones se calibraron durante el
> piloto de 100 ítems y cualquier cambio se registra en el historial de versiones.

---

## 1. Qué se anota

Cada ítem contiene:

- `question`: la pregunta formulada por un periodista, moderador o ciudadano.
- `answer`: la respuesta del presidente (todos sus turnos hasta la siguiente pregunta).
- Metadatos: presidente, fecha, medio, URL, timestamps.

Se anotan **dos tareas**:

1. **Claridad** (obligatoria): ¿la respuesta contesta la pregunta?
2. **Técnica de evasión** (condicional): solo si la claridad **no** es `Clear Reply`.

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
   responde una parte y evade otra, probablemente sea `Ambiguous` + `Partial/half-answer`.
6. **No completes información faltante.** Si el presidente dice "ya lo explicó el
   ministro", eso es evasión, no una respuesta.
7. **Ante duda genuina entre dos etiquetas**, elige la más cercana y anota la duda en
   `notes` (el adjudicador la revisará). No dejes el campo vacío.

---

## 3. Tarea 1 — Claridad

### 3.1 `Clear Reply`

**Definición:** la respuesta aborda el núcleo de la pregunta y ofrece la información
solicitada, de forma directa y sin ambigüedad relevante.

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

### 3.2 `Ambiguous`

**Definición:** la respuesta toca el tema de la pregunta, pero no resuelve su núcleo.
Ofrece generalidades, respuestas parciales, condicionales o reformulaciones.

**Señales típicas:**

- "Estamos evaluando", "estamos trabajando", "hay avances" sin especificar.
- Responde una pregunta distinta pero relacionada.
- Da una cifra que no corresponde a lo preguntado.
- Responde solo una parte de una pregunta con varias partes.
- Cambia el marco ("el verdadero problema es otro") sin responder.
- Condiciona la respuesta a algo que no ocurrió ("si el Congreso aprueba...").

**Ejemplo ilustrativo:**

> **P:** ¿Por qué no ha avanzado la reforma agraria?
> **R:** Estamos trabajando con todos los sectores y evaluando las mejores alternativas para el país.

**Frontera con `Clear Non-Reply`:** si la respuesta menciona el tema pero no aporta
ningún contenido sustantivo sobre él, es `Ambiguous`. Si ni siquiera menciona el tema
y se va a otro asunto, es `Clear Non-Reply`.

---

### 3.3 `Clear Non-Reply`

**Definición:** la respuesta no aborda el núcleo de la pregunta. Cambia de tema,
declina responder, alega ignorancia o responde sobre algo distinto.

**Señales típicas:**

- "Prefiero hablar de...", "mejor hablemos de...".
- "Esa pregunta la responden los técnicos".
- "No tengo los datos", "no puedo confirmarlo".
- Agradecimientos, arengas o mensajes de unidad sin relación con la pregunta.
- Ataque al entrevistador o al medio en lugar de responder.

**Ejemplo ilustrativo:**

> **P:** ¿Quién es el responsable de la infraestructura vial?
> **R:** Prefiero hablar de la visión de país y del trabajo conjunto por las regiones.

---

### 3.4 Árbol de decisión — Claridad

```
¿La respuesta aborda el núcleo de la pregunta?
├── Sí, de forma directa y con información sustantiva .......... Clear Reply
└── No
    ├── ¿Menciona el tema pero no lo resuelve? ................. Ambiguous
    └── ¿No aborda el tema / cambia de asunto / declina? ....... Clear Non-Reply
```

Preguntas de control:

1. ¿Puedo escribir en una frase qué respondió el presidente a *esta* pregunta?
2. ¿La respuesta sería aceptable si un ciudadano la recibiera en una rueda de prensa?
3. ¿La respuesta tiene sentido si elimino la pregunta? Si sí, probablemente es evasión.

---

## 4. Tarea 2 — Técnica de evasión

Se anota **solo si** `clarity_label` es `Ambiguous` o `Clear Non-Reply`.
Elige **una** técnica dominante. Si hay varias, la que mejor describa el mecanismo
principal de la evasión.

### 4.1 `Explicit`

El hablante **reconoce explícitamente** que no responderá y suele dar una razón
(fuera de su competencia, información reservada, proceso judicial, etc.).

> "No voy a entrar en ese debate porque hay un proceso en curso."

### 4.2 `Implicit`

La evasión no se declara: se sugiere mediante cambios de foco, condicionales o
información tangencial.

> "Ese es un tema complejo; lo importante es que vamos por buen camino."

### 4.3 `Dodging`

Se esquiva el núcleo con rodeos, anécdotas, digresiones o reformulaciones que no
contestan lo preguntado.

> "Permítame contarle una anécdota de mi visita al municipio..."

### 4.4 `General`

Se responde con generalidades o principios abstractos aplicables a casi cualquier
pregunta, sin datos ni compromisos concretos.

> "Estamos comprometidos con la transparencia y con el bienestar de todos."

### 4.5 `Deflection`

Se redirige la conversación hacia otro tema, actor o agenda.

> "Hoy quiero hablar de las oportunidades para los jóvenes."

### 4.6 `Partial/half-answer`

Se responde solo una parte de la pregunta, o se responde una pregunta distinta
relacionada.

> **P:** ¿Cuánto se invertirá y en qué municipios?
> **R:** Vamos a invertir en los municipios más pobres. (No dice cuánto.)

### 4.7 `Declining to answer`

Se rechaza responder de forma directa, remitiendo a terceros, a otro momento o a un
comunicado, sin dar una razón sustantiva.

> "Esa pregunta la responderá el ministro en su momento."

### 4.8 `Claims ignorance`

Se afirma no saber, no recordar o no tener la información.

> "No tengo esa cifra a la mano; no podría confirmarla."

### 4.9 `Clarification`

Se pide aclaración, reformulación o más contexto en lugar de responder.

> "¿A qué se refiere exactamente cuando dice 'ajuste'?"

### 4.10 `Contradictory` (opcional)

La respuesta contiene afirmaciones que se contradicen entre sí o con la pregunta,
dejando ambigua la posición del hablante.

> "Nunca hemos dicho que se vaya a cerrar; pero sí vamos a reorganizar la entidad."

### 4.11 `Diffusion` (opcional)

La respuesta diluye la responsabilidad o la información entre múltiples actores,
procesos o instancias, sin fijar una respuesta.

> "Eso depende de los ministerios, las gobernaciones, los alcaldes y las comunidades."

> **Nota:** `Contradictory` y `Diffusion` se mantienen como clases opcionales. El
> piloto decidirá si se conservan o se colapsan en `Ambiguous`/`General`.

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
reconocimiento y el núcleo queda sin responder, es `Ambiguous`.

### 6.2 Pregunta con varias partes

Se evalúa el **núcleo**. Si hay dos preguntas independientes y solo se responde una,
`Ambiguous` + `Partial/half-answer`. Si se responden ambas, `Clear Reply`.

### 6.3 Respuesta "sí, pero..."

Un "sí" seguido de condiciones que vacían el compromiso es `Ambiguous`. Un "sí" claro
seguido de contexto es `Clear Reply`.

### 6.4 Ataque al medio o al entrevistador

No es una respuesta. Si sustituye la respuesta, es `Clear Non-Reply` + `Deflection`
(o `Explicit` si reconoce que no responderá).

### 6.5 Respuesta sobre el proceso, no sobre el fondo

"Ya está en trámite", "el decreto se firmó" puede ser `Clear Reply` si la pregunta era
sobre el estado del trámite. Si la pregunta pedía contenido y solo se responde con el
procedimiento, es `Ambiguous`.

### 6.6 Pregunta capciosa o presupuesta

Si el presidente rechaza la premisa y explica por qué, es `Clear Reply` (responde a la
pregunta de fondo). Si solo rechaza sin explicar, `Ambiguous`.

### 6.7 Transcripción defectuosa

Si el fragmento clave es inaudible, marca `inaudible` y anota `Ambiguous` con nota.
No adivines el contenido.

---

## 7. Procedimiento en Label Studio

1. Lee la pregunta y la respuesta completas.
2. Asigna `clarity` (obligatorio).
3. Si `clarity != Clear Reply`, asigna `evasion` (obligatorio).
4. Marca las banderas que apliquen.
5. Si tienes una duda, escríbela en el campo `notes` del ítem.
6. No consultes a otros anotadores durante la tarea.
7. No busques la entrevista original: anota solo con el texto provisto.
8. Tiempo objetivo: 45–75 segundos por ítem.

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

## 9. Resumen de etiquetas

| Tarea | Etiqueta | Cuándo |
|---|---|---|
| Claridad | `Clear Reply` | Responde el núcleo con información sustantiva |
| Claridad | `Ambiguous` | Toca el tema pero no lo resuelve |
| Claridad | `Clear Non-Reply` | No aborda el núcleo o cambia de tema |
| Evasión | `Explicit` | Reconoce que no responderá y explica |
| Evasión | `Implicit` | Evade sin declararlo |
| Evasión | `Dodging` | Rodeos, anécdotas, digresiones |
| Evasión | `General` | Generalidades y principios abstractos |
| Evasión | `Deflection` | Redirige a otro tema o actor |
| Evasión | `Partial/half-answer` | Responde solo una parte |
| Evasión | `Declining to answer` | Rechaza o remite a terceros |
| Evasión | `Claims ignorance` | Alega no saber o no tener el dato |
| Evasión | `Clarification` | Pide aclaración en lugar de responder |
| Evasión | `Contradictory` | Se contradice y deja la posición ambigua |
| Evasión | `Diffusion` | Diluye responsabilidad entre actores |

---

## Historial de versiones

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-11 | Borrador inicial para piloto |
