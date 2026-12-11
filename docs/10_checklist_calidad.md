# Checklist de calidad

Checklist operativa por etapa. Cada casilla debe estar verificada antes de
avanzar. Los ítems marcados (B) son **bloqueantes**.

## 1. Inventario

- [ ] (B) Cada fuente tiene `source_id` único.
- [ ] (B) Cada fuente tiene `president` en la lista canónica.
- [ ] (B) Cada fuente tiene `url` o justificación de ausencia.
- [ ] (B) Cada fuente tiene `source_type` válido.
- [ ] `date` en ISO 8601 cuando se conoce.
- [ ] `status` coherente con el archivo local.
- [ ] Sin duplicados de URL en el mismo presidente.
- [ ] Resumen de cobertura por presidente generado.

## 2. Descarga

- [ ] (B) Cada archivo se asocia a un `source_id`.
- [ ] (B) `fetch_manifest.json` registra estado y fecha.
- [ ] (B) No se guardan credenciales ni cookies.
- [ ] Texto extraído ≥ 30 palabras o `status=texto_insuficiente`.
- [ ] HTML limpio (sin scripts, estilos ni navegación).
- [ ] PDF con texto seleccionable (o marcado para OCR).
- [ ] Video/audio con duración registrada.

## 3. Transcripción

- [ ] (B) Idioma detectado es `es`.
- [ ] (B) Cada turno tiene `start` y `end`.
- [ ] (B) `source_id` coincide con el nombre del archivo.
- [ ] (B) Modelo ASR registrado (`large-v3`).
- [ ] Diarización con ≥ 2 hablantes cuando hay entrevistador.
- [ ] Rol asignado (`journalist` / `president`).
- [ ] Fragmentos inaudibles marcados.
- [ ] Muestra de 20 turnos verificada contra el audio.

## 4. Segmentación

- [ ] (B) `question` y `answer` son texto literal.
- [ ] (B) Cada par tiene `pair_id` único.
- [ ] (B) La pregunta es de un tercero y está dirigida al presidente.
- [ ] (B) La respuesta es del presidente, no de un ministro.
- [ ] (B) Respuestas ≥ 8 palabras.
- [ ] Preguntas retóricas del presidente no abren pares.
- [ ] `question_order` sigue el orden de la fuente.
- [ ] Banderas (`multiple_questions`, `affirmative_questions`, `inaudible`) asignadas.
- [ ] `start_ts`/`end_ts` presentes cuando hay audio.
- [ ] Muestra de 50 pares revisada por humano.

## 5. Deduplicación

- [ ] (B) Duplicados marcados con `duplicate_of`.
- [ ] (B) No se borran sin registrar.
- [ ] Umbral aplicado (0.92).
- [ ] Revisión manual de la franja 0.85–0.95.
- [ ] Duplicados entre presidentes revisados (posibles preguntas repetidas).

## 6. Anotación

- [ ] (B) 3 anotadores por ítem.
- [ ] (B) Cegamiento entre anotadores.
- [ ] (B) `clarity_label` siempre presente.
- [ ] (B) `evasion_label` vacío si `clarity == Clear Reply`.
- [ ] (B) Etiquetas dentro de la taxonomía.
- [ ] Piloto de 100 ítems completado.
- [ ] Codebook versión registrada por lote.
- [ ] Formación de anotadores documentada.
- [ ] Tiempo por ítem dentro del rango (45–75 s).

## 7. IAA y adjudicación

- [ ] (B) Alpha calculado por tarea.
- [ ] (B) Alpha ≥ 0.60 (o limitación declarada).
- [ ] (B) Empates resueltos por adjudicador.
- [ ] (B) Consistencia claridad↔evasión aplicada.
- [ ] Alpha por clase calculado.
- [ ] IC bootstrap reportado.
- [ ] Acuerdo unánime (3/3) reportado.
- [ ] Registro de adjudicación completo.

## 8. Dataset

- [ ] (B) `dataset.validate` sin errores.
- [ ] (B) Sin pares con pregunta o respuesta vacía.
- [ ] (B) `split_group` definido para todas las filas.
- [ ] (B) Sin duplicados no marcados en el conjunto final.
- [ ] `qa_dataset.csv`, `.jsonl` y `.meta.json` generados.
- [ ] Hash del dataset registrado.
- [ ] Conteo por presidente, claridad y evasión.
- [ ] Cobertura vs. cuota reportada.

## 9. Splits y modelos

- [ ] (B) Ningún `split_group` en train y test a la vez.
- [ ] (B) Semilla fija.
- [ ] (B) Macro-F1 reportado con IC.
- [ ] (B) Tamaño de test y soporte por clase reportados.
- [ ] Baseline de mayoría ejecutado.
- [ ] TF-IDF ejecutado sin GPU.
- [ ] Encoder ejecutado en el mismo split.
- [ ] LOPO ejecutado (si hay datos suficientes).
- [ ] Matriz de confusión incluida.
- [ ] Análisis de 50 errores.

## 10. Documentación y release

- [ ] (B) README con estado real del corpus.
- [ ] (B) Licencias y aviso de atribución.
- [ ] (B) Sin texto completo de terceros en el repo.
- [ ] (B) Sin credenciales en el repo.
- [ ] Metodología, pipeline, esquema y fuentes documentados.
- [ ] Guía de revisor actualizada.
- [ ] Informe técnico y dataset card.
- [ ] Registro de decisiones actualizado.
- [ ] CI verde.
- [ ] Revisión externa registrada.

## 11. Criterios de liberación

Un release público requiere:

1. Todos los ítems (B) verificados.
2. Alpha ≥ 0.60 documentado.
3. Revisión externa sin hallazgos críticos abiertos.
4. Dataset card con limitaciones y sesgos.
5. Procedimiento de retirada activo.

## 12. Registro de verificación

| Fecha | Etapa | Verificador | Resultado | Notas |
|---|---|---|---|---|
| | | | | |
