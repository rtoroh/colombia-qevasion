# Cronograma, limitantes y plan fast-track

> Por qué el dataset etiquetado toma ~10–12 semanas (y no una semana),
> qué sí cabe en una semana, y las palancas reales de compresión con su
> costo científico. Complementa el plan completo de 24 semanas de
> [`12_plan_trabajo.md`](12_plan_trabajo.md).

## 1. La limitante no es técnica: son horas humanas de lectura

El código restante (correcciones, tooling de discovery, CI) cabe en ~1 semana
de trabajo. El muro es la **anotación**:

| Concepto | Cálculo | Resultado |
|---|---|---|
| Leer 1 par + decidir 2 etiquetas con codebook | ~3 min (pregunta ~30 palabras + respuesta de 150–300 palabras) | — |
| Anotaciones totales | 3.100 pares × 3 anotadores | **9.300 decisiones** |
| Horas de anotación pura | 9.300 × 3 min | **≈465 horas** |
| Adjudicación de desacuerdos (~20%) | ~620 pares × 5–10 min | ≈60–100 h |
| Con 3 anotadores al 50% de dedicación | 465 h ÷ 3 personas ÷ 20 h/sem | **≈8 semanas** |

A esto se suma la construcción del corpus (curación ~1–2 semanas-persona,
ASR + revisión ~2–3 semanas-persona, verificación de segmentación) y las
compuertas de calidad. Resultado: **~10–12 semanas de calendario con un
equipo de 4–5 personas** como el del plan de trabajo.

**No existe herramienta que elimine las 465 horas** sin destruir lo que da
valor científico al corpus: etiquetas de oro con acuerdo inter-anotador medido.

## 2. Compuertas que no se pueden saltar

| Compuerta | Protege | Costo de saltarla |
|---|---|---|
| Piloto de 100 ítems antes de anotar todo | las 465 h de anotación | α < 0.67 descubierto tarde → re-anotar todo |
| Yield pilot antes de comprometer cuotas | el cronograma completo | "3.100" queda como esperanza, no como plan |
| Réplica de QEvasion (F0) | la credibilidad de los baselines | métricas propias sin validación externa |

## 3. Qué SÍ cabe en una semana (arquitectura por capas)

```
Capa cruda (HTML/PDF/audio)  → SIN dependencias: inicia HOY
Capa procesada (pares)       → requiere correcciones + parsers validados
Capa etiquetada (dataset)    → requiere yield pilot + anotadores + piloto de codebook
```

El pipeline es determinista y re-ejecutable: corregir algo después solo obliga
a **re-procesar** la capa cruda (barato). Lo irreversible sería no haber
descargado material que desaparece de la web. Semana 1 típicamente completa:

- ✅ Todo el código pendiente (correcciones, `discover`, `discover-wayback`, `coverage`, CI)
- ✅ Minería cruda iniciada (el archivo oficial de Uribe da cientos de candidatas vía CDX)
- ✅ Yield pilot ejecutado → cuotas recalculadas con números reales
- ✅ Primeras ~200–300 fuentes curadas y descargadas

## 4. Palancas de compresión y su costo científico

| Palanca | Ahorro | Costo científico |
|---|---|---|
| **Reducir objetivo: 3.100 → 1.000 pares** | ~60–70% del tiempo de anotación → dataset en ~4–5 semanas | Ninguno estructural: sigue publicable y comparable; se declara el tamaño |
| 2 anotadores en vez de 3 | −33% horas | α menos robusto, más adjudicación |
| Pre-anotación con LLM + verificación humana | −30–50% por ítem | Riesgo de anclaje (el humano confirma al LLM); hay que leer todo igual |
| Más anotadores en paralelo (5–6) | Casi lineal | Costo y coordinación; depende de disponibilidad |
| Priorizar fuentes con texto oficial (evitar ASR) | Elimina ~50–75 h de revisión | Sesgo hacia gobiernos con archivo oficial; mitigable declarándolo |

La que no tiene costo y se aplica siempre: **anotar por lotes de 500 con
entrenamiento intermedio** (un "dataset v0.5" entrenable en la semana 4–5
en vez de esperar la semana 12).

## 5. Plan fast-track (recomendado)

| Semana | Acción | Hito |
|---|---|---|
| 1 | Todo el código + minería cruda + yield pilot | CI verde; `yield_pilot.md`; corpus crudo creciendo |
| 2–5 | **1.000 pares** (~200 por presidente), 3 anotadores, lotes semanales de 250–500 | Dataset v0.5 entrenable en semana 4–5 |
| 6+ | Si α y velocidad lo permiten: extender a 2.000–3.100 con el equipo ya entrenado | Dataset v1.0 (~10–12 semanas) |

La velocidad de anotación sube ~30% tras el primer lote (codebook interiorizado).
El fast-track entrega un dataset publicable en ~5 semanas sin renunciar a la
versión completa.

## 6. Decisiones de entorno asociadas

- Dónde corre cada etapa (GPU local 8 GB, Colab, VPS temporal): [`14_infraestructura.md`](14_infraestructura.md).
- Estrategia de recolección y compuertas de datos: [`13_recoleccion_datos.md`](13_recoleccion_datos.md).

## 7. Resumen ejecutivo

1. **Hoy**: minería de capa cruda + curación manual del inventario.
2. **Semana 1**: código pendiente (correcciones + tooling) + yield pilot.
3. **Semanas 2–5**: fast-track de 1.000 pares con lotes → dataset v0.5 entrenable.
4. **Semanas 6–12**: extensión a 3.100 pares, baselines completos, release v1.0.

La limitante estructural es la lectura humana, no el cómputo ni el código.
