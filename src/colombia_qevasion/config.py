"""Carga de configuracion y resolucion de rutas del proyecto."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PACKAGE_DIR = Path(__file__).resolve().parent


def project_root() -> Path:
    """Devuelve la raiz del repositorio.

    Orden de busqueda:
    1. Variable de entorno ``COLOMBIA_QEVASION_HOME``.
    2. Directorio ancestro que contenga ``config/project.yaml``.
    3. Directorio de trabajo actual.
    """
    env = os.environ.get("COLOMBIA_QEVASION_HOME")
    if env:
        return Path(env).expanduser().resolve()

    for parent in PACKAGE_DIR.parents:
        if (parent / "config" / "project.yaml").is_file():
            return parent

    return Path.cwd().resolve()


def _load_yaml(name: str) -> dict[str, Any]:
    path = project_root() / "config" / name
    if not path.is_file():
        raise FileNotFoundError(f"No se encontro el archivo de configuracion: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"El archivo {path} no contiene un objeto YAML.")
    return data


@lru_cache(maxsize=None)
def project() -> dict[str, Any]:
    return _load_yaml("project.yaml")


@lru_cache(maxsize=None)
def taxonomy() -> dict[str, Any]:
    return _load_yaml("taxonomy.yaml")


@lru_cache(maxsize=None)
def sources() -> dict[str, Any]:
    return _load_yaml("sources.yaml")


@lru_cache(maxsize=None)
def models_config() -> dict[str, Any]:
    return _load_yaml("models.yaml")


def path_for(key: str) -> Path:
    """Resuelve una clave de ``project.yaml:paths`` a una ruta absoluta."""
    raw = project()["paths"][key]
    path = Path(raw)
    return path if path.is_absolute() else project_root() / path


def ensure_dirs() -> dict[str, Path]:
    """Crea los directorios de datos y devuelve el mapa de rutas."""
    keys = ["data_raw", "data_interim", "data_processed", "examples", "annotation", "reports"]
    resolved = {key: path_for(key) for key in keys}
    for path in resolved.values():
        path.mkdir(parents=True, exist_ok=True)
    return resolved


def clarity_labels() -> list[str]:
    return list(taxonomy()["clarity"]["labels"])


def evasion_labels() -> list[str]:
    return list(taxonomy()["evasion"]["labels"])


def evasion_map() -> dict[str, str]:
    """Jerarquia tecnica -> claridad (``maps_to_clarity`` de taxonomy.yaml)."""
    mapping = taxonomy().get("evasion", {}).get("maps_to_clarity", {})
    return {str(technique): str(clarity) for technique, clarity in mapping.items()}


def president_names() -> list[str]:
    return [item["name"] for item in project()["presidents"]]


def quota_map() -> dict[str, int]:
    return {str(key): int(value) for key, value in project()["quotas"].items()}


def seed() -> int:
    return int(project()["project"]["seed"])
