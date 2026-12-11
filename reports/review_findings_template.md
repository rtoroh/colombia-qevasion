# Plantilla de hallazgos de revisión

Copia este archivo a `reports/review_findings_<revisor>_<fecha>.md` y completa.

- **Revisor:** {{NOMBRE}}
- **Fecha:** {{FECHA}}
- **Commit revisado:** {{COMMIT}}
- **Alcance:** {{ALCANCE}}
- **Tiempo dedicado:** {{TIEMPO}}

## Resumen

| Severidad | Abiertos | Resueltos |
|---|---:|---:|
| Crítica | 0 | 0 |
| Mayor | 0 | 0 |
| Menor | 0 | 0 |
| Sugerencia | 0 | 0 |

**Veredicto:** {{APTO / APTO CON CAMBIOS / NO APTO}}

## Rúbrica

| Dimensión | Puntaje (1–4) | Comentario |
|---|---:|---|
| Claridad metodológica | | |
| Validez de constructo | | |
| Reproducibilidad | | |
| Calidad del código | | |
| Anotación | | |
| Evaluación | | |
| Ética y licencias | | |
| Documentación | | |
| **Total** | | |

## Hallazgos

### R-001 — {{TÍTULO}}

- **Severidad:** crítica / mayor / menor / sugerencia
- **Ubicación:** `archivo`, línea
- **Descripción:** {{QUÉ_ESTÁ_MAL_Y_POR_QUÉ_IMPORTA}}
- **Evidencia:** {{SALIDA_O_FRAGMENTO}}
- **Recomendación:** {{CAMBIO_CONCRETO}}
- **Estado:** abierto / en revisión / resuelto

### R-002 — {{TÍTULO}}

- **Severidad:**
- **Ubicación:**
- **Descripción:**
- **Evidencia:**
- **Recomendación:**
- **Estado:**

## Checklist rápido

- [ ] `pip install -e ".[dev]"` funciona en limpio.
- [ ] `pytest -q` pasa.
- [ ] `demo` termina y valida.
- [ ] La segmentación conserva texto literal.
- [ ] El split agrupa por fuente.
- [ ] El alpha está bien calculado.
- [ ] `evasion` vacío cuando `clarity == Clear Reply`.
- [ ] Sin texto completo de terceros.
- [ ] Sin credenciales.
- [ ] Estado del corpus declarado con honestidad.

## Comentarios generales

{{COMENTARIOS}}

## Recomendación final

{{RECOMENDACIÓN}}
