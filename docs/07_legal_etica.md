# Legal y ética

## 1. Resumen

| Elemento | Licencia / tratamiento |
|---|---|
| Código | MIT (`LICENSE`) |
| Anotaciones, metadatos y documentación | CC BY-NC-SA 4.0 (`LICENSE-DATA.md`) |
| Texto de entrevistas y discursos | De sus autores o medios; **no se redistribuye** |
| Audio y video | De sus titulares; **no se redistribuye** |
| Dataset QEvasion | CC BY-NC-ND 4.0; solo se usa su taxonomía con citación |

## 2. Derechos sobre el texto

Las entrevistas, ruedas de prensa y discursos están protegidos por derechos de
autor. Este proyecto:

- **No publica** transcripciones completas de medios.
- **No publica** audio ni video.
- Guarda **URL, fecha, medio y timestamps**.
- Publica **extractos cortos** (pregunta y respuesta) con fines de investigación,
  análisis y crítica, amparados en el uso legítimo/justo según jurisdicción.
- Permite a cualquier titular solicitar la retirada de un extracto.

## 3. Licencia del dataset QEvasion

- QEvasion se distribuye bajo **CC BY-NC-ND 4.0**.
- `ND` (NoDerivadas) impide publicar versiones modificadas de *su* dataset.
- Por eso este proyecto:
  - usa su **taxonomía** (las etiquetas no son obras protegidas),
  - **no** copia ni traduce sus ítems,
  - **no** publica un dataset derivado de QEvasion,
  - construye un corpus independiente desde fuentes públicas colombianas.

## 4. Protección de datos

- No se incluyen datos personales de ciudadanos.
- Se excluyen preguntas sobre menores, víctimas identificables o información
  médica.
- Los nombres de periodistas se conservan solo cuando son parte del registro
  público de la entrevista; en caso de duda, se usa el medio.
- No se perfilan individuos ni se infiere ideología.

## 5. Uso responsable

El corpus es para **investigación** en lingüística computacional, análisis del
discurso y evaluación de modelos. **No** debe usarse para:

- vigilancia o seguimiento de personas,
- censura o moderación automatizada de discurso político,
- evaluación de veracidad de declaraciones,
- publicidad política o microsegmentación,
- decisiones que afecten derechos de las personas.

## 6. Sesgos y daño potencial

| Riesgo | Descripción | Mitigación |
|---|---|---|
| Estigmatización | Etiquetar a un presidente como "evasivo" puede leerse como juicio moral | El codebook mide una propiedad discursiva, no la persona |
| Sesgo de selección | Más material de ciertos periodos o medios | Cuotas y reporte de cobertura |
| Sesgo de anotador | Preferencias políticas | Cegamiento, triple anotación, auditoría |
| Error de ASR | Transcripciones imperfectas | Revisión humana y bandera `inaudible` |
| Reidentificación | Nombres en preguntas | Se excluyen datos sensibles |

## 7. Consentimiento y espacio público

- Solo se usa material emitido o publicado (espacio público mediático).
- No se usan filtraciones, conversaciones privadas ni material obtenido ilícitamente.
- No se graban nuevas entrevistas para este proyecto.

## 8. Retirada de contenido

Cualquier titular puede solicitar la eliminación de un extracto. El procedimiento:

1. Abrir un issue o escribir al contacto del repositorio.
2. Identificar `source_id` y `pair_id`.
3. El equipo elimina el extracto en la siguiente versión y documenta la remoción.
4. Se conserva solo el metadato mínimo (URL, fecha) si es necesario para trazabilidad.

## 9. Cumplimiento normativo

- Colombia: Ley 1581 de 2012 (protección de datos personales) y Ley 23 de 1982
  (derechos de autor), con excepciones de uso académico.
- Internacional: Convenio de Berna y doctrina de *fair use* / *fair dealing* según
  jurisdicción.
- Licencias Creative Commons para los elementos propios.

> Este documento no constituye asesoría legal. Antes de publicar un release, el
> equipo debe revisar la normativa vigente y, si es necesario, consultar a un
> abogado.

## 10. Declaración de limitaciones

El corpus no es representativo de todo el discurso presidencial: las entrevistas
son un género específico, mediado por el medio y el formato. Las etiquetas son
juicios humanos sujetos a error. Los resultados no deben extrapolarse a la
personalidad, honestidad o intención de los presidentes.
