"""Descarga de fuentes y extraccion de texto."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse

import requests

from ..logging_utils import get_logger
from ..schema import normalize_text
from .parsers import html_to_text, pdf_to_text

LOGGER = get_logger(__name__)
USER_AGENT = (
    "Mozilla/5.0 (compatible; QEvasionColombia/0.1; +https://github.com/REEMPLAZAR/colombia-qevasion) "
    "ResearchBot"
)


def _extension(url: str, content_type: str) -> str:
    if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
        return ".pdf"
    return ".html"


def fetch_source(
    record: dict[str, Any],
    out_dir: str | Path,
    timeout: int = 30,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Descarga una fuente y escribe ``raw`` + texto extraido.

    No modifica el registro de entrada: devuelve una copia con ``local_path``,
    ``text_path`` y ``status`` actualizados.
    """
    record = dict(record)
    source_id = str(record.get("source_id", "SIN_ID"))
    url = str(record.get("url", "")).strip()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not url:
        record["status"] = "sin_url"
        return record

    if dry_run:
        record["status"] = "dry_run"
        LOGGER.info("[dry-run] %s -> %s", source_id, url)
        return record

    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.warning("Error descargando %s: %s", url, exc)
        record["status"] = "error"
        record["notes"] = normalize_text(f"{record.get('notes') or ''} descarga_error:{exc}")
        return record

    extension = _extension(url, response.headers.get("Content-Type", ""))
    raw_path = out_dir / f"{source_id}{extension}"
    raw_path.write_bytes(response.content)

    if extension == ".pdf":
        text = pdf_to_text(raw_path)
    else:
        text = html_to_text(response.text)

    text_path = out_dir / f"{source_id}.txt"
    text_path.write_text(text, encoding="utf-8")

    record["local_path"] = str(raw_path)
    record["text_path"] = str(text_path)
    record["status"] = "downloaded" if len(text.split()) >= 30 else "texto_insuficiente"
    record["n_words"] = len(text.split())
    LOGGER.info("Descargado %s (%d palabras)", source_id, record["n_words"])
    return record


def fetch_many(
    records: Iterable[dict[str, Any]],
    out_dir: str | Path,
    limit: int | None = None,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    """Descarga una lista de registros; escribe un manifiesto JSON al final."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        if limit is not None and index >= limit:
            break
        results.append(fetch_source(record, out_dir=out_dir, dry_run=dry_run))

    manifest = out_dir / "fetch_manifest.json"
    manifest.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return results
