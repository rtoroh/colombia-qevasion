"""Construccion y auditoria del inventario de fuentes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .. import config
from ..logging_utils import get_logger
from ..schema import SourceRecord, normalize_text
from .fetch import USER_AGENT

LOGGER = get_logger(__name__)

INVENTORY_COLUMNS = [
    "source_id",
    "president",
    "title",
    "date",
    "url",
    "source_type",
    "venue",
    "language",
    "status",
    "local_path",
    "notes",
]


def load_seed(path: str | Path) -> pd.DataFrame:
    """Carga un CSV semilla y normaliza sus columnas."""
    df = pd.read_csv(path, dtype=str).fillna("")
    for column in INVENTORY_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    return df[INVENTORY_COLUMNS]


def build_inventory(
    seed_path: str | Path | None = None,
    out_path: str | Path | None = None,
) -> pd.DataFrame:
    """Valida la semilla, normaliza y escribe ``inventory.csv``.

    Cada fila se valida con ``SourceRecord``. Las filas invalidas se reportan
    como error y no se escriben.
    """
    ensure = config.ensure_dirs()
    seed_path = Path(seed_path) if seed_path else ensure["examples"] / "sources_seed.csv"
    out_path = Path(out_path) if out_path else ensure["data_interim"] / "inventory.csv"

    raw = load_seed(seed_path)
    valid_rows: list[dict[str, Any]] = []
    errors: list[str] = []

    for index, row in raw.iterrows():
        payload = {key: (None if value == "" else value) for key, value in row.to_dict().items()}
        try:
            record = SourceRecord(**payload)
        except Exception as exc:  # pydantic ValidationError
            errors.append(f"fila {index + 2}: {exc}")
            continue
        valid_rows.append(record.model_dump(mode="json"))

    if errors:
        LOGGER.warning("Se descartaron %d filas invalidas", len(errors))
        for error in errors[:10]:
            LOGGER.warning("  %s", error)

    df = pd.DataFrame(valid_rows, columns=INVENTORY_COLUMNS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    LOGGER.info("Inventario escrito en %s (%d fuentes)", out_path, len(df))
    return df


def inventory_stats(df: pd.DataFrame) -> dict[str, Any]:
    """Resumen por presidente y por estado."""
    if df.empty:
        return {"total": 0, "por_presidente": {}, "por_estado": {}, "por_tipo": {}}
    return {
        "total": int(len(df)),
        "por_presidente": df["president"].value_counts().to_dict(),
        "por_estado": df["status"].value_counts().to_dict(),
        "por_tipo": df["source_type"].value_counts().to_dict(),
    }


def discover_links(index_url: str, contains: str = "", limit: int = 200) -> list[str]:
    """Lista enlaces de una pagina indice (util para archivos oficiales).

    No descarga contenido; solo devuelve URLs absolutas que contienen
    ``contains``.
    """
    from urllib.parse import urljoin

    import requests
    from bs4 import BeautifulSoup

    response = requests.get(index_url, timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    links: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.lower().startswith(("javascript:", "mailto:", "#")):
            continue
        absolute = urljoin(index_url, href)
        if contains and contains.lower() not in absolute.lower():
            continue
        if absolute not in links:
            links.append(absolute)
        if len(links) >= limit:
            break
    return links


def normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Normaliza un registro de inventario sin validarlo."""
    result = dict(row)
    for key, value in list(result.items()):
        if isinstance(value, str):
            result[key] = normalize_text(value)
    return result
