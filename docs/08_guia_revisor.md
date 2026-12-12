# Guía del revisor externo

**Objetivo:** permitir que una persona ajena al equipo evalúe el pipeline y la
metodología en menos de un día, sin GPU, sin red y sin acceso a datos sensibles.

**Tiempo estimado:** 2–4 horas para la revisión mínima; 1 día para la revisión
completa.

---

## 1. Qué se puede revisar y qué no (todavía)

| Artefacto | Estado | ¿Revisable hoy? |
|---|---|---|
| Código del pipeline | Completo | **Sí** |
| Tests unitarios (26) | Pasan | **Sí** |
| Demo sintética end-to-end | Funciona | **Sí** |
| Codebook y taxonomía | v1.0 | **Sí** |
| Configuración de Label Studio | Lista | **Sí** |
| Documentación metodológica | Completa | **Sí** |
| Corpus real de 3.100 pares | **No construido** | No |
| Anotaciones humanas reales | **No realizadas** | No |
| Métricas con GPU (BETO/LoRA) | **No ejecutadas** | No |

> **Importante:** la revisión actual evalúa el **diseño y la implementación**, no
> los resultados sobre datos reales. Cualquier afirmación sobre el corpus real debe
> tratarse como plan, no como resultado.

---

## 2. Preparación del entorno (10 min)

```bash
git clone https://github.com/rtoroh/colombia-qevasion.git
cd colombia-qevasion
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
python -m colombia_qevasion.cli demo --out data/processed/demo
```

Criterios de aceptación:

- [ ] `pytest` reporta **26 tests passed**.
- [ ] `demo` termina sin error y escribe `demo_summary.json`.
- [ ] `validation_ok` es `true` en el resumen de la demo.
- [ ] El reporte `report.md` contiene métricas de claridad y evasión.

Si algo falla, registra el error en [`../reports/review_findings_template.md`](../reports/review_findings_template.md)
con sistema operativo, versión de Python y salida completa.

---

## 3. Ruta de revisión recomendada

### 3.1 Metodología (45 min)

Lee, en este orden:

1. [`01_metodologia.md`](01_metodologia.md) — pregunta, unidad de análisis, taxonomía.
2. [`../annotation/codebook_es.md`](../annotation/codebook_es.md) — definiciones operativas.
3. [`06_plan_evaluacion.md`](06_plan_evaluacion.md) — splits y métricas.
4. [`07_legal_etica.md`](07_legal_etica.md) — licencias y uso responsable.

Preguntas guía:

- ¿La unidad de análisis (pregunta de tercero → respuesta del presidente) es
  coherente con la pregunta de investigación?
- ¿Las definiciones de claridad son mutuamente excluyentes y colectivamente
  exhaustivas?
- ¿La frontera `Ambivalent` / `Clear Non-Reply` está suficientemente operacionalizada?
- ¿El split agrupado por fuente evita fuga de datos?
- ¿El plan de anotación (3 anotadores, alpha ≥ 0.67, adjudicación) es adecuado?
- ¿Las licencias permiten el uso previsto y protegen a terceros?

### 3.2 Pipeline (60 min)

Lee [`02_pipeline.md`](02_pipeline.md) y verifica el código:

| Módulo | Qué revisar |
|---|---|
| `segment/rules.py` | Que no invente texto; que una pregunta retórica del presidente no abra un par |
| `segment/dedupe.py` | Umbral y criterio de similitud |
| `annotate/iaa.py` | Implementación de Krippendorff alpha nominal |
| `annotate/adjudicate.py` | Mayoría y consistencia claridad↔evasión |
| `dataset/build.py` | Trazabilidad y `split_group` |
| `dataset/validate.py` | Errores vs. advertencias |
| `models/split.py` | Que no haya grupos compartidos |
| `models/metrics.py` | Macro-F1 y por clase |
| `models/sklearn_baseline.py` | Que no haya fuga y que use el split correcto |

Preguntas guía:

- ¿La segmentación conserva el texto literal?
- ¿La deduplicación marca sin borrar silenciosamente?
- ¿El alpha está bien implementado? (Contrastar con un ejemplo conocido.)
- ¿La validación distingue errores bloqueantes de advertencias?
- ¿El baseline usa el mismo split que los demás modelos?

### 3.3 Demo y contrato de datos (30 min)

Ejecuta la demo y revisa:

```
data/processed/demo/
├── transcripts/                  # 40 fuentes sintéticas
├── processed/pairs.csv           # 320 pares
├── processed/annotations_long.csv
├── processed/annotations_adjudicated.csv
├── processed/qa_dataset.csv
├── metrics/*.metrics.json
├── report.md
└── demo_summary.json
```

Verifica:

- [ ] `pairs_segmented == dataset_rows` (no se pierden pares).
- [ ] `annotations == 3 × pairs_segmented`.
- [ ] `clarity_label` no tiene vacíos en el dataset.
- [ ] `evasion_label` está vacío cuando `clarity_label == "Clear Reply"`.
- [ ] `split_group` no se repite entre train y test.
- [ ] Los textos están marcados como sintéticos (`synthetic: true`).

### 3.4 Revisión de una muestra manual (30 min)

Abre `data/processed/demo/processed/qa_dataset.csv` y revisa 20 filas al azar:

- ¿La pregunta y la respuesta están completas?
- ¿La etiqueta de claridad es defendible con el codebook?
- ¿La técnica de evasión corresponde?
- ¿Hay sesgos evidentes en las plantillas?

Como los textos son sintéticos, lo que se evalúa es la **coherencia del etiquetado
simulado**, no la calidad lingüística.

---

## 4. Rúbrica de evaluación

Puntúa cada dimensión de 1 a 4.

| Dimensión | 1 (insuficiente) | 2 (débil) | 3 (adecuado) | 4 (sólido) |
|---|---|---|---|---|
| **Claridad metodológica** | Sin pregunta ni unidad definida | Definiciones vagas | Definiciones operativas | Definiciones + árbol de decisión + casos frontera |
| **Validez de constructo** | Etiqueta mide otra cosa | Mide parcialmente | Mide lo que dice medir | Mide lo que dice + limitaciones declaradas |
| **Reproducibilidad** | No corre | Corre con ayuda | Corre con comandos | Corre + tests + CI + semillas |
| **Calidad del código** | Sin estructura | Estructura parcial | Modular y documentado | Modular + tests + manejo de errores |
| **Anotación** | Sin protocolo | Protocolo incompleto | 3 anotadores + IAA | + piloto + adjudicación + auditoría |
| **Evaluación** | Sin splits | Split con fuga | Split agrupado | + LOPO + IC + análisis de error |
| **Ética y licencias** | Sin mención | Mención superficial | Licencias claras | + riesgos + retirada + uso responsable |
| **Documentación** | Ausente | Parcial | Completa | Completa + guía de revisor + ADR |

**Interpretación:**

- 8–16: no apto para release.
- 17–24: apto con cambios mayores.
- 25–29: apto con cambios menores.
- 30–32: apto para revisión por pares.

---

## 5. Red flags (banderas rojas)

Marca cualquiera que encuentres:

- [ ] Textos parafraseados o inventados que se presentan como citas reales.
- [ ] Pares donde la pregunta no es de un tercero.
- [ ] Respuestas de ministros atribuidas al presidente.
- [ ] Duplicados contados como pares independientes.
- [ ] Splits con la misma entrevista en train y test.
- [ ] Etiquetas de evasión en respuestas `Clear Reply`.
- [ ] Alpha calculado sobre ítems con una sola anotación.
- [ ] Métricas reportadas sin tamaño de test o sin clase minoritaria.
- [ ] Corpus real presentado como terminado cuando no lo está.
- [ ] Redistribución de texto completo de medios o de QEvasion.
- [ ] Uso de datos personales sensibles.
- [ ] Resultados de GPU presentados sin haber ejecutado el código.

---

## 6. Cómo reportar hallazgos

Usa [`../reports/review_findings_template.md`](../reports/review_findings_template.md).
Cada hallazgo debe incluir:

- **ID** (`R-001`).
- **Severidad**: crítica / mayor / menor / sugerencia.
- **Ubicación**: archivo y línea, o comando y salida.
- **Descripción**: qué está mal y por qué importa.
- **Evidencia**: salida, captura o fragmento.
- **Recomendación**: cambio concreto.
- **Estado**: abierto / en revisión / resuelto.

### Ejemplo

```markdown
### R-001 — El split no agrupa por fuente
- **Severidad:** crítica
- **Ubicación:** `src/colombia_qevasion/models/split.py`, línea 42
- **Descripción:** `train_test_split` se aplica sobre filas, no sobre grupos.
  Una misma entrevista puede caer en train y test, inflando las métricas.
- **Evidencia:** `python -m colombia_qevasion.cli split ...` muestra
  `source_id` repetidos en ambos archivos.
- **Recomendación:** usar `GroupShuffleSplit` con `groups=df[group_col]`.
- **Estado:** abierto
```

---

## 7. Checklist de aceptación para el release

### Código

- [ ] `pip install -e ".[dev]"` funciona en limpio.
- [ ] `pytest -q` pasa al 100%.
- [ ] `demo` termina y valida.
- [ ] CI configurado en `.github/workflows/ci.yml`.
- [ ] Sin credenciales ni rutas absolutas en el código.

### Datos

- [ ] `qa_dataset.csv` valida sin errores.
- [ ] Cada par tiene `source_id`, `url`, fecha y tipo.
- [ ] Sin duplicados no marcados.
- [ ] Cobertura por presidente reportada.
- [ ] `qa_dataset.meta.json` con hashes y conteos.

### Anotación

- [ ] Codebook versionado.
- [ ] Piloto documentado.
- [ ] Alpha ≥ 0.67 (o limitación declarada).
- [ ] Adjudicación registrada.
- [ ] Auditoría realizada.

### Documentación

- [ ] README con estado real.
- [ ] Methodología, pipeline, esquema y fuentes.
- [ ] Guía de revisor (este documento).
- [ ] Informe técnico y dataset card.
- [ ] Licencias y aviso de atribución.

### Ética

- [ ] Sin redistribución de texto completo de terceros.
- [ ] Sin datos personales sensibles.
- [ ] Uso responsable declarado.
- [ ] Procedimiento de retirada.

---

## 8. Preguntas frecuentes del revisor

**¿Por qué la demo usa textos sintéticos?**
Para que la revisión no dependa de red, GPU ni derechos de terceros. La demo
ejercita el mismo código que el corpus real.

**¿Puedo revisar el corpus real?**
Todavía no está construido. Cuando exista, se publicará con extractos y metadatos,
no con transcripciones completas.

**¿Cómo sé que el alpha está bien calculado?**
`tests/test_iaa.py` incluye un ejemplo con valor conocido (0.6) y casos límite
(acuerdo perfecto, desacuerdo total, datos faltantes). Contrasta con la fórmula de
Krippendorff (2011).

**¿Por qué no se usa accuracy como métrica principal?**
Porque las clases están desbalanceadas: un modelo que siempre prediga `Clear Reply`
puede tener accuracy alta y macro-F1 baja.

**¿Qué pasa si De la Espriella no alcanza 150 pares?**
Se reporta la cobertura real y el déficit se compensa con otros presidentes. No se
inventan pares.

**¿El proyecto cumple con la licencia de QEvasion?**
Sí: usa su taxonomía con citación, no copia sus ítems y no publica un derivado de
su dataset. Ver [`07_legal_etica.md`](07_legal_etica.md).

---

## 9. Contacto y devolución

- Registra hallazgos en el template.
- Abre un issue por cada hallazgo crítico o mayor.
- Para devoluciones privadas, usa el canal indicado por el equipo.
- Plazo sugerido de revisión: 5 días hábiles.

Gracias por ayudar a que el corpus sea verificable y responsable.
