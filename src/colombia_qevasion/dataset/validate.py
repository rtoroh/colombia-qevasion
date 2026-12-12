"""Validacion del dataset contra el esquema y las cuotas."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .. import config
from ..schema import ValidationReport, normalize_text

REQUIRED_COLUMNS = ["pair_id", "source_id", "president", "question", "answer"]


def validate_dataset(
    df: pd.DataFrame,
    quotas: dict[str, int] | None = None,
    min_answer_words: int = 8,
) -> ValidationReport:
    """Valida estructura, etiquetas, duplicados y cobertura por presidente."""
    report = ValidationReport()
    if df is None or df.empty:
        report.errors.append("El dataset esta vacio.")
        return report

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        report.errors.append(f"Faltan columnas obligatorias: {', '.join(missing)}")
        return report

    total = len(df)
    report.stats["total"] = int(total)
    report.stats["por_presidente"] = df["president"].value_counts().to_dict()
    report.stats["por_source_type"] = df.get("source_type", pd.Series(dtype=str)).value_counts().to_dict()

    duplicated_ids = df["pair_id"][df["pair_id"].duplicated()].unique().tolist()
    if duplicated_ids:
        report.errors.append(f"pair_id duplicados: {duplicated_ids[:10]}")

    empty_questions = int(
        (df["question"].map(lambda value: len(normalize_text(str(value)).split())) == 0).sum()
    )
    empty_answers = int((df["answer"].map(lambda value: len(normalize_text(str(value)).split())) == 0).sum())
    if empty_questions:
        report.errors.append(f"{empty_questions} preguntas vacias.")
    if empty_answers:
        report.errors.append(f"{empty_answers} respuestas vacias.")

    no_question_mark = int((~df["question"].astype(str).str.contains(r"\?", regex=True)).sum())
    if no_question_mark:
        report.warnings.append(f"{no_question_mark} preguntas sin signo de interrogacion.")

    word_counts = df["answer"].astype(str).map(lambda value: len(value.split()))
    report.stats["answer_words"] = {
        "min": int(word_counts.min()),
        "median": float(word_counts.median()),
        "max": int(word_counts.max()),
        "below_min": int((word_counts < min_answer_words).sum()),
    }
    if report.stats["answer_words"]["below_min"]:
        report.warnings.append(
            f"{report.stats['answer_words']['below_min']} respuestas con menos de {min_answer_words} palabras."
        )

    clarity_valid = set(config.clarity_labels())
    evasion_valid = set(config.evasion_labels())
    pending_clarity = 0
    pending_evasion = 0
    if "clarity_label" in df.columns:
        labels = df["clarity_label"].fillna("").astype(str)
        pending_clarity = int((labels == "UNRESOLVED").sum())
        invalid = sorted(set(labels[labels != ""]) - clarity_valid - {"UNRESOLVED"})
        if invalid:
            report.errors.append(f"Etiquetas de claridad invalidas: {invalid}")

    if "evasion_label" in df.columns:
        labels = df["evasion_label"].fillna("").astype(str)
        pending_evasion = int((labels == "UNRESOLVED").sum())
        invalid = sorted(set(labels[labels != ""]) - evasion_valid - {"UNRESOLVED"})
        if invalid:
            report.errors.append(f"Etiquetas de evasion invalidas: {invalid}")

        if "clarity_label" in df.columns:
            mapping = config.evasion_map()
            clarity_col = df["clarity_label"].fillna("").astype(str)
            evasion_col = labels
            without_clarity = int(
                ((evasion_col != "") & (evasion_col != "UNRESOLVED") & (clarity_col == "")).sum()
            )
            if without_clarity:
                report.errors.append(f"{without_clarity} pares con tecnica de evasion pero sin claridad.")
            mismatches: list[str] = []
            for pair_id, clarity_value, evasion_value in zip(
                df["pair_id"].astype(str), clarity_col, evasion_col
            ):
                if evasion_value in ("", "UNRESOLVED") or clarity_value in ("", "UNRESOLVED"):
                    continue
                if mapping.get(evasion_value) != clarity_value:
                    mismatches.append(pair_id)
            if mismatches:
                report.errors.append(
                    f"Mapeo tecnica->claridad invalido en {len(mismatches)} pares "
                    f"(ej.: {mismatches[:5]}). Jerarquia esperada: {mapping}"
                )
    else:
        report.warnings.append("No hay columna evasion_label.")

    pending_total = pending_clarity + pending_evasion
    if pending_total:
        report.warnings.append(
            f"{pending_total} etiquetas sin adjudicar (UNRESOLVED): no se usan para entrenar "
            "salvo con --allow-unresolved."
        )

    duplicated_text = df["question"].map(lambda value: normalize_text(str(value)).lower())
    n_text_dupes = int(duplicated_text.duplicated().sum())
    report.stats["duplicados_texto"] = n_text_dupes
    if n_text_dupes:
        report.warnings.append(f"{n_text_dupes} preguntas repetidas (posibles duplicados).")

    quota = quotas or config.quota_map()
    coverage: dict[str, dict[str, Any]] = {}
    for president, target in quota.items():
        found = int((df["president"] == president).sum())
        coverage[president] = {
            "target": int(target),
            "found": found,
            "ratio": round(found / target, 3) if target else None,
        }
        if found < target:
            report.warnings.append(f"Cobertura insuficiente para {president}: {found}/{target}.")
    report.stats["cobertura"] = coverage

    return report
