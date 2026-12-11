# Índice de documentación

| Documento | Para qué sirve | Audiencia |
|---|---|---|
| [`01_metodologia.md`](01_metodologia.md) | Diseño, validez y limitaciones del estudio | Revisores, investigadores |
| [`02_pipeline.md`](02_pipeline.md) | Etapas, contratos de datos, comandos y tiempos | Ingenieros, revisores técnicos |
| [`03_esquema_datos.md`](03_esquema_datos.md) | Columnas, tipos y formatos de cada artefacto | Ingenieros, anotadores |
| [`04_fuentes.md`](04_fuentes.md) | Portales, criterios de inclusión y cobertura | Revisores, equipo de recolección |
| [`05_protocolo_anotacion.md`](05_protocolo_anotacion.md) | Flujo de anotación, cegamiento y adjudicación | Anotadores, adjudicador |
| [`06_plan_evaluacion.md`](06_plan_evaluacion.md) | Splits, métricas, baselines y análisis de error | Investigadores, revisores |
| [`07_legal_etica.md`](07_legal_etica.md) | Licencias, derechos y uso responsable | Todos |
| [`08_guia_revisor.md`](08_guia_revisor.md) | **Cómo evaluar el pipeline y la metodología** | Revisores externos |
| [`09_runbook.md`](09_runbook.md) | Operación paso a paso, GPU y solución de errores | Equipo técnico |
| [`10_checklist_calidad.md`](10_checklist_calidad.md) | Criterios de aceptación por etapa | Líder de calidad |
| [`11_decisiones.md`](11_decisiones.md) | Registro de decisiones (ADR) | Todos |
| [`12_plan_trabajo.md`](12_plan_trabajo.md) | Cronograma, cuotas y entregables | Coordinación |
| [`13_recoleccion_datos.md`](13_recoleccion_datos.md) | **Estrategia de recolección ("minería")**: capas de datos, descubrimiento, yield pilot, ciclo semanal y compuertas | Equipo de recolección, ingeniería |
| [`14_infraestructura.md`](14_infraestructura.md) | **Dónde corre cada etapa**: GPU local, Colab, Label Studio, CI, entornos Python y costos | Equipo técnico, coordinación |
| [`15_cronograma_limitantes.md`](15_cronograma_limitantes.md) | **Por qué 10–12 semanas**: aritmética de anotación, compuertas, palancas de compresión y plan fast-track | Coordinación, revisores |

## Documentos externos al directorio

- [`../annotation/codebook_es.md`](../annotation/codebook_es.md) — codebook de anotación.
- [`../annotation/pilot_plan.md`](../annotation/pilot_plan.md) — plan del piloto.
- [`../reports/dataset_card.md`](../reports/dataset_card.md) — plantilla de dataset card.
- [`../reports/informe_tecnico.md`](../reports/informe_tecnico.md) — plantilla de informe.
- [`../reports/review_findings_template.md`](../reports/review_findings_template.md) — registro de hallazgos.

## Orden de lectura sugerido

**Revisor externo:** `08` → `01` → `10` → `02` → `06`.

**Anotador:** `codebook_es` → `05` → `pilot_plan`.

**Ingeniero:** `02` → `03` → `09` → `10`.

**Coordinación / planeación:** `12` → `15` → `13` → `14`.

**Investigador que reutiliza el corpus:** `01` → `06` → `13` → `14`.
