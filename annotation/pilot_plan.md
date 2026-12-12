# Plan del piloto de anotación

**Objetivo:** validar el codebook, medir el acuerdo inicial y detectar casos frontera
antes de anotar los 3.100 pares.

## 1. Muestra

- **100 ítems** seleccionados al azar con estratificación por:
  - presidente (20 por presidente, ajustando si De la Espriella tiene menos),
  - claridad (aproximadamente 40 Clear Reply, 30 Ambivalent, 30 Clear Non-Reply),
  - tipo de fuente (texto oficial, TV, radio, rueda de prensa).
- Los ítems del piloto **no se reutilizan** en la anotación final sin re-anotación.

## 2. Equipo

| Rol | Personas | Responsabilidad |
|---|---|---|
| Líder metodológico | 1 | Codebook, formación, auditoría |
| Anotadores | 3 | Anotación ciega e independiente |
| Adjudicador | 1 | Resolución de desacuerdos y empates |

## 3. Cronograma (5 días)

| Día | Actividad | Salida |
|---|---|---|
| 1 | Sesión de formación (2 h): tarea, taxonomía, ejemplos, Label Studio | Anotadores certificados |
| 2 | Anotación individual de 100 ítems | 3 CSV largos |
| 3 | Cálculo de IAA y análisis de desacuerdos | `iaa_pilot.json` |
| 4 | Discusión grupal y ajuste del codebook | Codebook v1.1 |
| 5 | Re-anotación de los ítems problemáticos | Acuerdo final del piloto |

## 4. Métricas del piloto

- Krippendorff's alpha por tarea (objetivo ≥ 0.67).
- Alpha por clase: si una clase queda < 0.50, se revisa su definición.
- Porcentaje de ítems con las tres etiquetas iguales.
- Tiempo medio por ítem (objetivo 45–75 s).
- Número de casos elevados a adjudicación.

## 5. Reglas de decisión

| Resultado | Acción |
|---|---|
| α ≥ 0.67 en ambas tareas | Avanzar a anotación completa |
| 0.60 ≤ α < 0.67 | Ajustar ejemplos y re-entrenar; repetir 50 ítems |
| α < 0.60 | Rediseñar definiciones de las clases problemáticas; nuevo piloto |
| Una clase con soporte < 10 en el piloto | Revisar su utilidad y considerar colapsarla |

## 6. Materiales

- [`codebook_es.md`](codebook_es.md)
- [`labelstudio_config.xml`](labelstudio_config.xml)
- `data/examples/qa_seed.csv` (solo para formación; son ejemplos sintéticos)

## 7. Registro

Cada decisión del piloto se documenta en `docs/11_decisiones.md` y cada cambio al
codebook se refleja en su historial de versiones.
