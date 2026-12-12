"""Construccion del dataset final a partir de pares y anotaciones."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .. import config
from ..logging_utils import get_logger
from ..schema import normalize_text
from ..segment.dedupe import dedupe_records

LOGGER = get_logger(__name__)

PAIR_COLUMNS = [
    "pair_id",
    "source_id",
    "president",
    "title",
    "date",
    "url",
    "source_type",
    "medio",
    "entrevistador",
    "formato",
    "tema",
    "tono_pregunta",
    "question_order",
    "question",
    "answer",
    "start_ts",
    "end_ts",
    "multiple_questions",
    "affirmative_questions",
    "inaudible",
    "clarity_label",
    "evasion_label",
    "annotator1",
    "annotator2",
    "annotator3",
    "adjudicated",
    "duplicate_of",
    "notes",
]

ANNOTATION_COLUMNS = [
    "clarity_label",
    "evasion_label",
    "clarity_resolved",
    "clarity_agreement",
    "evasion_resolved",
    "evasion_agreement",
]


def load_pairs(path: str | Path) -> pd.DataFrame:
    """Carga pares segmentados desde CSV o JSONL."""
    path = Path(path)
    if path.suffix.lower() == ".jsonl":
        df = pd.read_json(path, lines=True)
    else:
        df = pd.read_csv(path, dtype=str)
    df = df.fillna("")
    for column in PAIR_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    return df[PAIR_COLUMNS]


def attach_annotations(pairs: pd.DataFrame, annotations: pd.DataFrame | None) -> pd.DataFrame:
    """Une anotaciones adjudicadas por ``pair_id`` y consolida etiquetas."""
    df = pairs.copy()
    if annotations is None or annotations.empty:
        return df

    annotations = annotations.copy()
    if "pair_id" not in annotations.columns:
        raise ValueError("El archivo de anotaciones debe incluir la columna 'pair_id'.")

    available = [column for column in ANNOTATION_COLUMNS if column in annotations.columns]
    merged = df.merge(
        annotations[["pair_id", *available]],
        on="pair_id",
        how="left",
        suffixes=("", "_ann"),
    )

    for column in ("clarity_label", "evasion_label"):
        annotated = f"{column}_ann"
        if annotated in merged.columns:
            merged[column] = merged[annotated].where(
                merged[annotated].notna() & (merged[annotated] != ""),
                merged[column],
            )
            merged = merged.drop(columns=[annotated])

    return merged


def build_dataset(
    pairs: pd.DataFrame,
    annotations: pd.DataFrame | None = None,
    dedupe: bool | None = None,
    drop_duplicates: bool = False,
) -> pd.DataFrame:
    """Normaliza, une anotaciones y opcionalmente marca duplicados."""
    df = attach_annotations(pairs, annotations)
    df = df.fillna("")

    for column in PAIR_COLUMNS:
        if column not in df.columns:
            df[column] = ""

    for column in (
        "question",
        "answer",
        "title",
        "president",
        "source_id",
        "url",
        "medio",
        "entrevistador",
        "formato",
        "tema",
        "tono_pregunta",
    ):
        df[column] = df[column].map(lambda value: normalize_text(str(value)))

    df = df[(df["question"].str.len() > 0) & (df["answer"].str.len() > 0)].copy()
    df["split_group"] = df["source_id"].where(df["source_id"] != "", df["url"])
    df["split_group"] = df["split_group"].where(df["split_group"] != "", df["pair_id"])

    settings = config.project().get("dedupe", {})
    should_dedupe = bool(settings.get("enabled", True)) if dedupe is None else dedupe
    if should_dedupe and len(df) > 1:
        records = df.to_dict(orient="records")
        unique_records, duplicates = dedupe_records(records, text_key="question")
        if duplicates:
            duplicate_ids = {record["pair_id"] for record in duplicates}
            df["duplicate_of"] = df["pair_id"].map(
                {record["pair_id"]: record.get("duplicate_of") for record in duplicates}
            )
            LOGGER.info("Marcados %d duplicados", len(duplicate_ids))
            if drop_duplicates:
                df = df[~df["pair_id"].isin(duplicate_ids)].copy()

    ordered = [column for column in [*PAIR_COLUMNS, "split_group"] if column in df.columns]
    return df[ordered].reset_index(drop=True)


def write_dataset(
    df: pd.DataFrame,
    out_dir: str | Path,
    name: str = "qa_dataset",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Path]:
    """Escribe CSV, JSONL y un archivo de metadatos con hashes y conteos."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_path = out_dir / f"{name}.csv"
    jsonl_path = out_dir / f"{name}.jsonl"
    meta_path = out_dir / f"{name}.meta.json"

    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_json(jsonl_path, orient="records", lines=True, force_ascii=False)

    payload = {
        "name": name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "rows": int(len(df)),
        "columns": list(df.columns),
        "counts_by_president": df["president"].value_counts().to_dict() if "president" in df else {},
        "counts_by_clarity": (df["clarity_label"].value_counts().to_dict() if "clarity_label" in df else {}),
        "counts_by_evasion": (df["evasion_label"].value_counts().to_dict() if "evasion_label" in df else {}),
        "extra": metadata or {},
    }
    meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    LOGGER.info("Dataset escrito: %s (%d filas)", csv_path, len(df))
    return {"csv": csv_path, "jsonl": jsonl_path, "meta": meta_path}
