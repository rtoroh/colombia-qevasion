"""Deduplicacion de pares repetidos entre entrevistas."""

from __future__ import annotations

from typing import Any, Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .. import config
from ..schema import normalize_text
from ..logging_utils import get_logger

LOGGER = get_logger(__name__)


def dedupe_records(
    records: Iterable[dict[str, Any]],
    text_key: str = "question",
    id_key: str = "pair_id",
    threshold: float | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Agrupa registros casi duplicados y conserva el primero de cada grupo.

    Usa TF-IDF de caracteres y similitud coseno. El orden de entrada se
    conserva, por lo que se recomienda pasar los registros en orden
    cronologico para quedarse con la primera formulacion.

    Returns:
        ``(unicos, duplicados)``. Cada duplicado incluye ``duplicate_of`` con
        el ``pair_id`` del registro conservado.
    """
    settings = config.project().get("dedupe", {})
    cutoff = float(threshold if threshold is not None else settings.get("threshold", 0.92))
    analyzer = str(settings.get("analyzer", "char_wb"))
    ngram_min = int(settings.get("ngram_min", 3))
    ngram_max = int(settings.get("ngram_max", 5))

    items = [dict(record) for record in records]
    texts = [normalize_text(str(item.get(text_key, ""))) for item in items]
    valid_idx = [index for index, text in enumerate(texts) if text]
    if len(valid_idx) < 2:
        return items, []

    vectorizer = TfidfVectorizer(
        analyzer=analyzer,
        ngram_range=(ngram_min, ngram_max),
        lowercase=True,
        min_df=1,
    )
    matrix = vectorizer.fit_transform([texts[index] for index in valid_idx])
    similarity = cosine_similarity(matrix)

    kept_positions: list[int] = []  # posiciones dentro de valid_idx
    kept_records: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []

    for position, original_index in enumerate(valid_idx):
        record = items[original_index]
        if kept_positions:
            scores = similarity[position, kept_positions]
            best = int(np.argmax(scores))
            if float(scores[best]) >= cutoff:
                duplicate = dict(record)
                duplicate["duplicate_of"] = kept_records[best][id_key]
                duplicates.append(duplicate)
                LOGGER.debug(
                    "Duplicado %s de %s (sim=%.3f)",
                    record.get(id_key),
                    kept_records[best][id_key],
                    float(scores[best]),
                )
                continue
        kept_positions.append(position)
        kept_records.append(record)

    # Los registros sin texto no son evaluables: se conservan como unicos.
    for index, text in enumerate(texts):
        if not text:
            kept_records.append(items[index])

    return kept_records, duplicates
