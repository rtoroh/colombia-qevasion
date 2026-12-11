# Plan de evaluación

## 1. Objetivos

1. Medir si un modelo distingue `Clear Reply` de respuestas ambiguas o evasivas.
2. Estimar la dificultad de la tarea en español colombiano frente a QEvasion.
3. Evaluar la generalización entre presidentes y entre fuentes.

## 2. Splits

### 2.1 Split principal (agrupado por fuente)

- 80/20 por `split_group` (`source_id` o `url`).
- Ninguna entrevista cae a la vez en train y test.
- Estratificado por `clarity_label` cuando sea posible.
- Implementado en `models/split.py::grouped_split`.

### 2.2 Leave-one-president-out (LOPO)

Cinco folds; en cada uno se entrena con cuatro presidentes y se evalúa en el
restante. Mide generalización entre gobiernos y periodos.

### 2.3 Split temporal (análisis secundario)

Entrenar con 2002–2017 y evaluar con 2018–2026. No es el split principal porque
confunde cambio de presidente con cambio de formato mediático.

## 3. Métricas

| Métrica | Uso |
|---|---|
| Macro-F1 | Métrica principal (clases desbalanceadas) |
| Accuracy | Referencia intuitiva |
| Precision / Recall / F1 por clase | Diagnóstico |
| Matriz de confusión | Análisis de error |
| IC bootstrap 95% | Incertidumbre |
| Alpha de Krippendorff | Techo humano |

`models/metrics.py` calcula macro-F1, accuracy, por clase y matriz de confusión.
El bootstrap se hace sobre el conjunto de test.

## 4. Baselines

| Baseline | Requiere | Rol |
|---|---|---|
| **Mayoría** | Nada | Piso trivial |
| **TF-IDF + LogisticRegression** | CPU | Prueba de humo y referencia |
| **Zero-shot LLM** | API | Referencia sin entrenamiento |
| **BETO** (`dccuchile/bert-base-spanish-wwm-cased`) | GPU | Encoder en español |
| **RoBERTa-BNE** | GPU | Encoder alternativo |
| **mDeBERTa-v3** | GPU | Multilingüe |
| **XLM-R** | GPU | Multilingüe |
| **LoRA Llama/Qwen** | GPU 24 GB | LLM ajustado |

### 4.1 Entrada del modelo

Convención de QEvasion: se concatena pregunta y respuesta.

```
[PREGUNTA] {question} [RESPUESTA] {answer}
```

`dataset/convert.py` genera las columnas `interview_question`,
`interview_answer` y `label`.

### 4.2 Baseline TF-IDF

- `TfidfVectorizer` sobre pregunta + respuesta.
- `LogisticRegression(max_iter=1000, class_weight="balanced")`.
- Semilla fija y split agrupado.
- Escribe `*.metrics.json` y matriz de confusión.

Es el **baseline obligatorio**: debe correr sin GPU ni red.

## 5. Protocolo de reporte

Cada experimento produce:

```json
{
  "task": "clarity",
  "model": "tfidf_logreg",
  "seed": 20260807,
  "n_train": 2480,
  "n_test": 620,
  "macro_f1": 0.61,
  "accuracy": 0.64,
  "per_class": {"Clear Reply": {"precision": 0.7, "recall": 0.6, "f1": 0.65, "support": 300}},
  "confusion_matrix": [[...]],
  "bootstrap": {"macro_f1_lower": 0.57, "macro_f1_upper": 0.65}
}
```

Reglas:

- Reportar macro-F1 con IC, no solo accuracy.
- Reportar el tamaño de cada clase.
- Reportar el split usado (agrupado, LOPO, temporal).
- No comparar modelos entrenados con splits distintos.
- Guardar semilla y versión del dataset.

## 6. Análisis de error

1. **Matriz de confusión** por tarea.
2. **Errores por presidente:** ¿el modelo aprende estilo o etiqueta?
3. **Errores por tipo de fuente:** texto oficial vs. ASR.
4. **Errores por longitud:** respuestas cortas vs. largas.
5. **Errores por bandera:** preguntas múltiples, sí/no, inaudibles.
6. **Revisión cualitativa** de 50 errores aleatorios.

## 7. Techo humano

- Alpha entre anotadores como cota superior.
- Si el modelo supera el alpha, revisar fuga de datos o etiquetas ruidosas.
- Reportar el acuerdo unánime (3/3) como referencia.

## 8. Reproducibilidad

- Semilla global en `config/project.yaml` (`20260807`).
- Splits guardados en disco.
- Métricas con hash del dataset.
- CI ejecuta tests y demo; los experimentos con GPU se documentan aparte.

## 9. Comparación con QEvasion

| Aspecto | QEvasion | Este corpus |
|---|---|---|
| Idioma | Inglés | Español colombiano |
| Dominio | Entrevistas políticas | Entrevistas presidenciales |
| Etiquetas | 3 claridad + 9 evasión | Igual + 2 opcionales |
| Splits | Train/test fijo | Agrupado + LOPO |
| Métrica | Macro-F1 | Macro-F1 + IC |

No se comparan números absolutos sin advertir las diferencias de idioma, dominio y
muestreo.

## 10. Criterios de éxito

| Nivel | Criterio |
|---|---|
| Mínimo | Pipeline corre, dataset validado, alpha ≥ 0.60 |
| Esperado | Alpha ≥ 0.67, TF-IDF macro-F1 > mayoría, encoder > TF-IDF |
| Alto | Encoder macro-F1 ≥ 0.70 y LOPO estable |
| Publicable | Informe, dataset card, revisión externa y limitaciones declaradas |
