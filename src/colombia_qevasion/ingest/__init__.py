"""Inventario, descarga y extraccion de texto de fuentes."""

from .parsers import detect_turns, html_to_text, pdf_to_text, transcript_from_text
from .inventory import build_inventory, inventory_stats

__all__ = [
    "build_inventory",
    "detect_turns",
    "html_to_text",
    "inventory_stats",
    "pdf_to_text",
    "transcript_from_text",
]
