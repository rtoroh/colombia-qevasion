# Fuentes y criterios de recolección

## 1. Principio

Toda fuente debe ser **pública, verificable y atribuible**. El repositorio no
redistribuye texto completo: guarda URL, metadatos, timestamps y extractos cortos
con fines de investigación (ver [`07_legal_etica.md`](07_legal_etica.md)).

## 2. Portales de referencia

| Fuente | Cobertura | Tipo | Estado |
|---|---|---|---|
| `historico.presidencia.gov.co/entrevistas` | Uribe, Santos | Texto oficial con turnos | Semilla |
| `legadouribe.com/entrevistas` | Uribe | Archivo de entrevistas | Semilla |
| `presidencia.gov.co/prensa/Paginas/discursos.aspx` | Duque, Petro | Discursos y comunicados | Semilla |
| `catalogo.senalmemoria.co` | 2002–2026 | Archivo audiovisual | Semilla |
| Canales de YouTube oficiales / medios | 2010–2026 | Video (ASR) | Por inventariar |
| Hemeroteca de medios nacionales | 2002–2026 | Prensa escrita | Por inventariar |

La semilla concreta vive en [`../data/examples/sources_seed.csv`](../data/examples/sources_seed.csv)
y se amplía con `inventory`.

> **Nota de verificación:** las URLs de portales oficiales cambian con frecuencia.
> El inventario registra la URL exacta usada y su fecha de consulta. Si una URL
> deja de responder, se marca `status=error` y se busca el espejo en el archivo
> web o en el catálogo correspondiente.

## 3. Jerarquía de preferencia

1. **Texto oficial con turnos explícitos** (pregunta / respuesta). Máxima fiabilidad
   y menor costo.
2. **Transcripción publicada por el medio** con separación de hablantes.
3. **Video con audio limpio** → ASR + diarización + revisión humana.
4. **Audio de archivo** (Señal Memoria) → mismo flujo, con revisión reforzada.

Se prefiere siempre el texto sobre el ASR cuando ambos existen para el mismo evento.

## 4. Criterios de inclusión

Un par entra al corpus si:

1. El entrevistado es el **presidente en ejercicio** en la fecha de la fuente.
2. La pregunta la formula un **tercero** (periodista, moderador, ciudadano).
3. La pregunta está **dirigida al presidente**.
4. La respuesta tiene al menos **8 palabras** y no es solo un saludo.
5. La fuente tiene **URL, fecha y medio** verificables.
6. El par no es **duplicado** de otro ya incluido (similitud < 0.92).
7. El texto permite identificar **quién pregunta** y **quién responde**.

## 5. Criterios de exclusión

- Entrevistas ficticias, parodias, actuaciones o doblajes.
- Preguntas del presidente a otras personas.
- Respuestas de ministros, voceros o invitados.
- Fragmentos donde el núcleo es inaudible y no hay texto de respaldo.
- Preguntas sobre menores, víctimas identificables o datos personales sensibles.
- Declaraciones sin fuente primaria o atribuidas por terceros.
- Material que ya no está disponible y no puede verificarse por archivo.

## 6. Estrategia por presidente

### 6.1 Álvaro Uribe (2002–2010)

- Base principal: archivo oficial de entrevistas y `legadouribe.com`.
- Ventaja: muchas transcripciones ya separan pregunta y respuesta.
- Riesgo: enlaces antiguos caídos; usar archivo web.

### 6.2 Juan Manuel Santos (2010–2018)

- Base: archivo de presidencia, entrevistas de prensa y video.
- Ventaja: alta disponibilidad de video en YouTube.
- Riesgo: mucha diarización manual por entrevistas con varios invitados.

### 6.3 Iván Duque (2018–2022)

- Base: `presidencia.gov.co`, entrevistas de TV y radio.
- Ventaja: buena calidad de audio y video.
- Riesgo: entrevistas muy largas; segmentar solo la ronda de preguntas.

### 6.4 Gustavo Petro (2022–2026)

- Base: presidencia, YouTube, medios nacionales e internacionales.
- Ventaja: volumen alto de material.
- Riesgo: formatos con múltiples invitados y preguntas cruzadas.

### 6.5 Abelardo de la Espriella (2026)

- Mandato desde el **7 de agosto de 2026**; corte al **11 de diciembre de 2026**.
- Ventana de ~4 meses: cobertura baja esperada.
- Estrategia: priorizar ruedas de prensa y primeras entrevistas; no inventar pares.
- Si no se alcanza la cuota de 150, el déficit se compensa con Uribe y Petro y se
  declara en el informe.

## 7. Registro de fuente

Cada fuente debe registrar:

- `source_id` canónico.
- URL exacta y fecha de consulta.
- Título, medio y fecha de emisión.
- Tipo de fuente.
- Si es video: duración y si tiene subtítulos oficiales.
- Estado (`pending`, `downloaded`, `texto_insuficiente`, `error`).
- Notas sobre calidad de audio, cantidad de hablantes o incidencias.

## 8. Control de duplicados

- Deduplicación por similitud TF-IDF de caracteres sobre la pregunta.
- Umbral 0.92 (configurable en `config/project.yaml`).
- Un duplicado se **marca** (`duplicate_of`), no se borra silenciosamente.
- La decisión final de exclusión se registra en `notes`.

## 9. Sesgos conocidos de la disponibilidad

| Sesgo | Efecto | Mitigación |
|---|---|---|
| Más material reciente | Sobrerrepresentación de Petro | Cuotas por presidente |
| Más video que texto antiguo | Más ASR para Uribe temprano | Priorizar archivo oficial |
| Cobertura mediática desigual | Sesgo de medio y tema | Estratificar por tipo de fuente |
| De la Espriella reciente | Muestra pequeña | Declarar cobertura real |
| Entrevistas amables vs. hostiles | Sesgo de formato | Registrar `venue` y `source_type` |

## 10. Trazabilidad

- `data/interim/inventory.csv`: una fila por fuente con estado.
- `data/raw/fetch_manifest.json`: resultado de cada descarga.
- `transcripts/{source_id}.json`: transcripción con timestamps.
- `pairs.csv`: cada par apunta a su `source_id`.
- `qa_dataset.meta.json`: hashes y conteos del release.
