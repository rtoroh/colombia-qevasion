# Informe técnico — QEvasion Colombia

> **Plantilla.** Reemplaza los campos `{{...}}` cuando el corpus real esté
> construido. Mientras no exista corpus real, este documento describe el diseño y
> los resultados de la demo sintética.

- **Versión:** {{VERSION}}
- **Fecha:** {{FECHA}}
- **Autores:** {{AUTORES}}
- **Repositorio:** {{URL}}

---

## Resumen ejecutivo

{{RESUMEN}}

Se construyó un corpus de **{{N_PARES}}** pares pregunta-respuesta de presidentes
de Colombia entre 2002 y 2026, con anotación de claridad (3 clases) y técnica de
evasión (9–11 clases). El acuerdo entre anotadores fue **α = {{ALPHA_CLARIDAD}}**
para claridad y **α = {{ALPHA_EVASION}}** para evasión. El mejor baseline obtuvo
**macro-F1 = {{MEJOR_F1}}** en el split agrupado.

---

## 1. Motivación

La evasión de preguntas es un fenómeno discursivo central en la comunicación
política. QEvasion (Konstantinos et al., 2024) introdujo una taxonomía y un corpus
en inglés. Este trabajo adapta la tarea al español colombiano y cubre cinco
presidencias con contextos políticos distintos.

**Pregunta de investigación:** ¿cómo varía la claridad con que los presidentes
responden preguntas de terceros y qué técnicas de evasión emplean?

---

## 2. Datos

### 2.1 Fuentes

| Tipo | Fuentes | Pares |
|---|---|---:|
| Texto oficial | {{N_OFICIAL}} | {{P_OFICIAL}} |
| Prensa escrita | {{N_PRENSA}} | {{P_PRENSA}} |
| TV/radio (ASR) | {{N_ASR}} | {{P_ASR}} |
| Archivo audiovisual | {{N_ARCHIVO}} | {{P_ARCHIVO}} |
| **Total** | **{{N_FUENTES}}** | **{{N_PARES}}** |

### 2.2 Cobertura por presidente

| Presidente | Período | Pares | Cuota | Cobertura |
|---|---|---:|---:|---:|
| Álvaro Uribe | 2002–2010 | {{URIBE}} | 750 | {{C_URIBE}} |
| Juan Manuel Santos | 2010–2018 | {{SANTOS}} | 700 | {{C_SANTOS}} |
| Iván Duque | 2018–2022 | {{DUQUE}} | 650 | {{C_DUQUE}} |
| Gustavo Petro | 2022–2026 | {{PETRO}} | 850 | {{C_PETRO}} |
| Abelardo de la Espriella | 2026 | {{ESPRIELLA}} | 150 | {{C_ESPRIELLA}} |
| **Total** | | **{{N_PARES}}** | **3.100** | **{{COBERTURA}}** |

### 2.3 Distribución de etiquetas

| Claridad | n | % |
|---|---:|---:|
| Clear Reply | {{CR}} | {{CR_PCT}} |
| Ambiguous | {{AM}} | {{AM_PCT}} |
| Clear Non-Reply | {{CNR}} | {{CNR_PCT}} |

| Evasión | n |
|---|---:|
| Explicit | {{EXPLICIT}} |
| Implicit | {{IMPLICIT}} |
| Dodging | {{DODGING}} |
| General | {{GENERAL}} |
| Deflection | {{DEFLECTION}} |
| Partial/half-answer | {{PARTIAL}} |
| Declining to answer | {{DECLINING}} |
| Claims ignorance | {{IGNORANCE}} |
| Clarification | {{CLARIFICATION}} |
| Contradictory | {{CONTRADICTORY}} |
| Diffusion | {{DIFFUSION}} |

---

## 3. Metodología

Ver [`../docs/01_metodologia.md`](../docs/01_metodologia.md). Resumen:

1. Inventario y descarga de fuentes públicas.
2. Transcripción (Whisper large-v3) y diarización (pyannote) cuando no hay texto.
3. Segmentación híbrida con verificación humana.
4. Deduplicación por similitud TF-IDF.
5. Triple anotación ciega con codebook v{{CODEBOOK_VERSION}}.
6. IAA (Krippendorff alpha) y adjudicación.
7. Splits agrupados por fuente y LOPO.
8. Baselines y análisis de error.

---

## 4. Anotación

### 4.1 Equipo

| Rol | Personas |
|---|---|
| Anotadores | {{N_ANOTADORES}} |
| Adjudicador | {{N_ADJUDICADOR}} |
| Líder metodológico | {{N_LIDER}} |

### 4.2 Acuerdo

| Tarea | Alpha | IC 95% | Unánime 3/3 |
|---|---:|---|---:|
| Claridad | {{ALPHA_CLARIDAD}} | [{{LC}}, {{UC}}] | {{UNANIME_C}} |
| Evasión | {{ALPHA_EVASION}} | [{{LE}}, {{UE}}] | {{UNANIME_E}} |

### 4.3 Clases problemáticas

{{CLASES_PROBLEMATICAS}}

### 4.4 Adjudicación

- Ítems adjudicados: {{N_ADJUDICADOS}} ({{PCT_ADJUDICADOS}}).
- Empates: {{N_EMPATES}}.
- Cambios de codebook: {{CAMBIOS_CODEBOOK}}.

---

## 5. Experimentos

### 5.1 Configuración

| Parámetro | Valor |
|---|---|
| Semilla | 20260807 |
| Split | Agrupado por fuente, 80/20 |
| Métrica | Macro-F1 con IC bootstrap |
| Test | {{N_TEST}} pares |

### 5.2 Resultados — Claridad

| Modelo | Macro-F1 | IC 95% | Accuracy |
|---|---:|---|---:|
| Mayoría | {{MAYORIA_F1}} | — | {{MAYORIA_ACC}} |
| TF-IDF + LogReg | {{TFIDF_F1}} | [{{TFIDF_L}}, {{TFIDF_U}}] | {{TFIDF_ACC}} |
| BETO | {{BETO_F1}} | [{{BETO_L}}, {{BETO_U}}] | {{BETO_ACC}} |
| RoBERTa-BNE | {{RB_F1}} | [{{RB_L}}, {{RB_U}}] | {{RB_ACC}} |
| mDeBERTa-v3 | {{MDEB_F1}} | [{{MDEB_L}}, {{MDEB_U}}] | {{MDEB_ACC}} |
| XLM-R | {{XLMR_F1}} | [{{XLMR_L}}, {{XLMR_U}}] | {{XLMR_ACC}} |
| LoRA | {{LORA_F1}} | [{{LORA_L}}, {{LORA_U}}] | {{LORA_ACC}} |
| Zero-shot LLM | {{ZS_F1}} | [{{ZS_L}}, {{ZS_U}}] | {{ZS_ACC}} |

### 5.3 Resultados — Evasión

| Modelo | Macro-F1 | IC 95% | Accuracy |
|---|---:|---|---:|
| Mayoría | {{MAYORIA_E}} | — | {{MAYORIA_EA}} |
| TF-IDF + LogReg | {{TFIDF_E}} | [{{TFIDF_EL}}, {{TFIDF_EU}}] | {{TFIDF_EA}} |
| BETO | {{BETO_E}} | [{{BETO_EL}}, {{BETO_EU}}] | {{BETO_EA}} |
| Zero-shot LLM | {{ZS_E}} | [{{ZS_EL}}, {{ZS_EU}}] | {{ZS_EA}} |

### 5.4 LOPO

| Presidente excluido | Macro-F1 claridad | Macro-F1 evasión |
|---|---:|---:|
| Uribe | {{LOPO_U_C}} | {{LOPO_U_E}} |
| Santos | {{LOPO_S_C}} | {{LOPO_S_E}} |
| Duque | {{LOPO_D_C}} | {{LOPO_D_E}} |
| Petro | {{LOPO_P_C}} | {{LOPO_P_E}} |
| De la Espriella | {{LOPO_E_C}} | {{LOPO_E_E}} |

---

## 6. Análisis de error

### 6.1 Matriz de confusión (claridad)

{{MATRIZ}}

### 6.2 Patrones observados

1. {{ERROR_1}}
2. {{ERROR_2}}
3. {{ERROR_3}}

### 6.3 Por presidente

{{ERROR_PRESIDENTE}}

### 6.4 Por tipo de fuente

{{ERROR_FUENTE}}

---

## 7. Comparación con QEvasion

| Aspecto | QEvasion | Este corpus |
|---|---|---|
| Idioma | Inglés | Español colombiano |
| Pares | 3.756 | {{N_PARES}} |
| Clases | 3 + 9 | 3 + 9/11 |
| Macro-F1 referencia | {{QE_F1}} | {{MEJOR_F1}} |

Las diferencias de idioma, dominio y muestreo impiden una comparación directa.

---

## 8. Limitaciones

1. Sesgo de disponibilidad y cobertura desigual.
2. Errores de ASR en material audiovisual.
3. Subjetividad en la frontera `Ambiguous` / `Clear Non-Reply`.
4. Pérdida de contexto no verbal.
5. Muestra pequeña de De la Espriella.
6. Restricciones de licencia sobre el texto original.

---

## 9. Ética y licencias

Ver [`../docs/07_legal_etica.md`](../docs/07_legal_etica.md). El corpus es para
investigación; no se redistribuye texto completo de terceros ni el dataset
QEvasion.

---

## 10. Reproducibilidad

- Código: {{URL}}
- Configuración: `config/*.yaml`
- Semilla: 20260807
- Tests: 26
- Demo: `python -m colombia_qevasion.cli demo`

---

## 11. Conclusiones

{{CONCLUSIONES}}

---

## 12. Referencias

1. Konstantinos et al. (2024). *"I Never Said That": A dataset, taxonomy and
   baselines on response clarity classification.* Findings of EMNLP.
2. Krippendorff, K. (2011). *Computing Krippendorff's alpha-reliability.*
3. Devlin et al. (2019). BERT.
4. Cañete et al. (2020). BETO.
5. Gutiérrez-Fandiño et al. (2022). RoBERTa-BNE.

---

## Apéndices

### A. Ejemplos por clase

{{EJEMPLOS}}

### B. Codebook

[`../annotation/codebook_es.md`](../annotation/codebook_es.md)

### C. Registro de decisiones

[`../docs/11_decisiones.md`](../docs/11_decisiones.md)
