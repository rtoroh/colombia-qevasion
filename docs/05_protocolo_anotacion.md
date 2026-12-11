# Protocolo de anotación

## 1. Roles

| Rol | Personas | Responsabilidad |
|---|---|---|
| Líder metodológico | 1 | Codebook, formación, auditoría, cambios de versión |
| Anotadores | 3 | Anotación ciega e independiente |
| Adjudicador | 1 | Resolución de desacuerdos y empates |
| Ingeniero de datos | 1 | Exportación, importación, IAA, integridad |

Una misma persona **no** puede ser anotador y adjudicador del mismo ítem.

## 2. Flujo

```mermaid
flowchart LR
    A[Pares segmentados] --> B[Export Label Studio]
    B --> C[Anotación ciega x3]
    C --> D[Export resultados]
    D --> E[Import + validación]
    E --> F[IAA]
    F --> G{¿alpha >= 0.67?}
    G -->|Sí| H[Adjudicación de desacuerdos]
    G -->|No| I[Re-calibración y re-anotación]
    H --> J[Dataset final]
    I --> C
```

## 3. Cegamiento

- Cada anotador ve el ítem **sin** las etiquetas de los otros.
- En un subconjunto de control de 200 ítems se oculta el nombre del presidente y
  la fecha para medir sesgo de figura política.
- Los ítems de control se identifican solo en el análisis, no en la interfaz.
- No se permite consultar la entrevista original ni buscar opiniones externas.

## 4. Orden de decisión

1. Leer la pregunta completa.
2. Leer la respuesta completa.
3. Asignar `clarity_label` (obligatorio).
4. Si `clarity_label != "Clear Reply"`, asignar `evasion_label` (obligatorio).
5. Marcar banderas (`multiple_questions`, `affirmative_questions`, `inaudible`).
6. Escribir `notes` solo si hay duda genuina o caso frontera.

## 5. Reglas de consistencia

| Regla | Verificación automática |
|---|---|
| Si `clarity == Clear Reply` → `evasion` vacío | `adjudicate_both(enforce_consistency=True)` |
| `clarity` siempre en las 3 clases | `schema.QAPair` + `dataset.validate` |
| `evasion` siempre en las 9–11 clases | `schema.QAPair` + `dataset.validate` |
| Una fila por par y anotador | `import_results` |
| 3 anotaciones por par | `iaa.alpha_from_long(coverage)` |

## 6. Calidad

### 6.1 Piloto

- 100 ítems, 5 días.
- Objetivo: alpha ≥ 0.67 en ambas tareas.
- Si una clase queda con soporte < 10, se revisa su utilidad.
- Ver [`../annotation/pilot_plan.md`](../annotation/pilot_plan.md).

### 6.2 Anotación completa

- Triple anotación de todos los ítems.
- Auditoría semanal de 20 ítems aleatorios por el líder metodológico.
- Re-anotación obligatoria de ítems afectados por cambios de codebook.

### 6.3 Métricas de proceso

- Alpha de Krippendorff por tarea y por clase.
- Porcentaje de acuerdo unánime (3/3).
- Tiempo medio por ítem (45–75 s).
- Tasa de ítems elevados a adjudicación.
- Tasa de `inaudible`.

## 7. Adjudicación

1. Se ejecuta `adjudicate` para obtener mayoría.
2. Los empates y los ítems con `resolved=False` van al adjudicador.
3. El adjudicador ve los tres votos, la pregunta, la respuesta y las notas.
4. Decide con el codebook; si el caso no está cubierto, propone una enmienda.
5. Toda decisión se registra en `annotation/adjudication_log_template.csv`.
6. Los cambios de criterio se documentan en [`11_decisiones.md`](11_decisiones.md).

## 8. Manejo de desacuerdos sistemáticos

Si alpha < 0.60:

1. Identificar las clases con mayor confusión (matriz de confusión de anotadores).
2. Revisar 10 ejemplos por clase en una sesión conjunta.
3. Ajustar definiciones o ejemplos del codebook.
4. Re-anotar una muestra de 50 ítems.
5. Repetir hasta alcanzar el umbral o documentar la limitación.

## 9. Registro y versionado

- `codebook_es.md` tiene historial de versiones.
- Cada lote de anotación registra: fecha, versión del codebook, anotadores,
  archivo de tareas y archivo de resultados.
- Los archivos de anotación **no** se sobrescriben: se versionan por lote.

## 10. Ética del anotador

- No buscar información sobre los presidentes fuera del texto.
- No dejar que la simpatía o antipatía política afecte la etiqueta.
- Reportar ítems con contenido sensible al líder metodológico.
- No compartir ítems ni etiquetas fuera del equipo.
