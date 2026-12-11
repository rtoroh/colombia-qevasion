# Estrategia de recolección de datos ("minería")

> Este documento complementa [`04_fuentes.md`](04_fuentes.md) (portales y criterios)
> con la **operación**: cómo pasar de 6 fuentes semilla a ≥400 fuentes verificadas,
> y qué debe estar corregido antes de escalar.

## 1. Principio: tres capas con dependencias distintas

```
Capa cruda (HTML/PDF/audio)  → SIN dependencias: puede iniciar de inmediato
Capa procesada (pares)       → requiere: 2 correcciones + parsers validados
Capa etiquetada (dataset)    → requiere: yield pilot + 3 anotadores + piloto de codebook
```

El pipeline es **determinista y re-ejecutable**: cualquier corrección posterior
se propaga re-procesando la capa cruda, que es barata de regenerar. Lo caro de
re-hacer sería **no haber descargado** material que luego desaparece de la web.
Por eso la prioridad n.º 1 es la capa cruda, no el código restante.

## 2. Estado y objetivo

| Métrica | Hoy | Objetivo |
|---|---|---|
| Fuentes en `data/interim/inventory.csv` | 6 (4 son índices) | ≥ 400 verificadas |
| Pares segmentados reales | 0 | ≥ 3.100 (o cobertura declarada) |
| Rendimiento por estrategia (pares/fuente) | desconocido | medido en yield pilot |

## 3. Matriz de recolección por presidente

| Presidente | Cuota | Ruta barata (texto con turnos) | Ruta media (ASR) | Riesgo |
|---|---|---|---|---|
| Uribe (2002–2010) | 750 | Archivo oficial histórico + `legadouribe.com` (PDF) | Señal Memoria | Enlaces muertos → Wayback CDX |
| Santos (2010–2018) | 700 | Archivo presidencia 2010–2018 | YouTube canales oficiales | Varios invitados por entrevista |
| Duque (2018–2022) | 650 | presidencia.gov.co 2018–2022 | Ruedas de prensa en video | Entrevistas largas |
| Petro (2022–2026) | 850 | presidencia.gov.co actual | YouTube medios | Múltiples entrevistadores |
| De la Espriella (2026) | 150 | Ruedas de prensa (4 meses) | — | Déficit casi seguro: declarar |

La ruta barata siempre gana: el archivo oficial de Uribe ya separa
`Pregunta:` / `Presidente:`, lo que reduce la segmentación a un parser.

## 4. Descubrimiento de fuentes

### 4.1 Niveles

1. **Curación manual** (disponible hoy): agregar filas a
   `data/examples/sources_seed.csv` con metadatos completos. No requiere código.
2. **`cqe discover`** (por construir): conecta `ingest/inventory.discover_links()`
   al CLI para listar enlaces de páginas índice → `candidates.csv`.
3. **`cqe discover-wayback`** (por construir): consulta el **CDX API** de
   web.archive.org para recuperar *todas* las URLs capturadas de un patrón
   (p. ej. `historico.presidencia.gov.co/entrevistas/*`). Es el multiplicador
   más grande: resuelve descubrimiento masivo y enlaces muertos a la vez.
4. **Metadatos de YouTube** (opcional): las plantillas de `config/sources.yaml`
   alimentan búsquedas; con `yt-dlp --dump-json` se obtienen fecha, canal y
   duración **sin descargar video**. Uso de investigación, almacenamiento local.

### 4.2 Regla de oro: `candidates.csv` ≠ inventario

El descubrimiento automático escribe en `data/interim/candidates.csv`
(`status=candidate`). Una fuente solo entra al inventario cuando una persona
verifica presidente, fecha y medio. **No se inventan fuentes.**

### 4.3 Higiene de inventario

- Normalizar URLs (quitar `utm_*`, fragmentos); advertir URLs duplicadas.
- Campos nuevos: `discovered_at`, `discovery_method` (manual|index|cdx|youtube),
  `verified_at`; `sha256` del contenido en `fetch_manifest.json`.
- `cqe coverage` (por construir): tabla presidente × estado × tipo × año,
  salida en `reports/generated/coverage.md`. El déficit por presidente define
  dónde buscar la semana siguiente.

## 5. Yield pilot (antes de escalar)

Tomar **10–15 fuentes reales por estrategia** (HTML oficial, PDF, prensa, video)
y correr el pipeline completo midiendo:

| Métrica | Para qué |
|---|---|
| Pares válidos por fuente | Calcular cuántas fuentes se necesitan de verdad |
| % de pares que pasan validación | Detectar problemas de parser/segmentación temprano |
| Horas de revisión humana por fuente | El costo real está en ASR/revisión, no en la descarga |
| Recall de preguntas segmentadas | Cuántas preguntas reales capta la segmentación (hoy no se mide) |

Salida: `reports/generated/yield_pilot.md`. Con los números reales se
recalibran las cuotas (p. ej., si el archivo oficial rinde 15 pares/fuente,
la cuota de Uribe se cubre con ~50 fuentes, no 150).

## 6. Ciclo semanal de curación

```
lunes:    discover (índices + CDX) → candidates.csv
martes:   curación humana: candidates → inventory (status=verified)
mié–jue:  fetch en lotes de 50 → fetch_manifest.json con sha256
viernes:  cqe coverage → reports/generated/coverage.md
          → el déficit por presidente prioriza la búsqueda de la semana siguiente
```

## 7. Compuertas antes de minería a escala

Estos hallazgos de revisión interna deben corregirse **antes** de procesar
volumen, porque afectan la calidad de los datos derivados:

1. **Heurísticas de pregunta ignoran tildes** (`segment/rules.py`).
   `¿Está de acuerdo…?` no se detecta como pregunta sí/no mientras
   `¿Esta de acuerdo…?` sí. Corrección: normalizar quitando diacríticos
   (`unicodedata`) antes de comparar, con tests sobre texto real acentuado.
2. **Deduplicación cruza presidentes** (`segment/dedupe.py` + `dataset/build.py`).
   La misma pregunta literal a dos presidentes marca el segundo como
   `duplicate_of` aunque las respuestas (el objeto de análisis) difieran.
   Corrección: deduplicar dentro de cada presidente o sobre (pregunta, respuesta).
3. **Parsers sin validar contra HTML real**: cada portal tocado en el yield
   pilot aporta una fixture HTML/PDF redactada → `tests/test_parsers.py`
   (sinergia con la suite de tests).

Las capas crudas **no** esperan estas correcciones: descargar y archivar
procede desde hoy; la segmentación a volumen espera a las compuertas 1–3.

## 8. Cronograma de recolección

| Semana | Acción | Hito medible |
|---|---|---|
| 1 | Correcciones + tooling de discovery + tests/CI | CI verde en Windows; cobertura ≥ umbral |
| 1–2 | Yield pilot: 40–60 fuentes reales (10–15 × 4 estrategias) | `yield_pilot.md` con pares/fuente |
| 2–3 | Escalado: ≥300 candidatas verificadas, descarga por lotes | inventory ≥300 filas con `verified_at` |
| 4 | ≥150 fuentes descargadas y segmentadas | `pairs.csv` parcial; recalcular cronograma de anotación |

## 9. Referencias cruzadas

- Portales y criterios de inclusión: [`04_fuentes.md`](04_fuentes.md).
- Sesgos conocidos de disponibilidad: [`04_fuentes.md`](04_fuentes.md), §9.
- Entorno donde corre cada etapa: [`14_infraestructura.md`](14_infraestructura.md).
- Cronograma completo y limitantes: [`15_cronograma_limitantes.md`](15_cronograma_limitantes.md).
