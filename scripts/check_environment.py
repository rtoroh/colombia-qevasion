"""Verifica el entorno de ejecucion y las dependencias opcionales.

Uso:
    python scripts/check_environment.py
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

PACKAGES = [
    ("pandas", "nucleo"),
    ("numpy", "nucleo"),
    ("scikit-learn", "nucleo"),
    ("PyYAML", "nucleo"),
    ("pydantic", "nucleo"),
    ("requests", "nucleo"),
    ("beautifulsoup4", "nucleo"),
    ("pdfplumber", "nucleo"),
    ("pytest", "dev"),
    ("torch", "ml (opcional)"),
    ("transformers", "ml (opcional)"),
    ("datasets", "ml (opcional)"),
    ("faster-whisper", "asr (opcional)"),
    ("pyannote.audio", "asr (opcional)"),
    ("openai", "llm (opcional)"),
]


def main() -> int:
    print(f"Python: {sys.version.split()[0]} ({platform.system()} {platform.machine()})")
    print(f"Repositorio: {ROOT}")
    print()

    missing_core = []
    for package, group in PACKAGES:
        try:
            version = importlib.metadata.version(package)
            status = f"OK  {version}"
        except importlib.metadata.PackageNotFoundError:
            status = "FALTA"
            if group == "nucleo":
                missing_core.append(package)
        print(f"  [{status:>12}] {package:<20} {group}")

    print()
    try:
        from colombia_qevasion import __version__, config

        print(f"Paquete colombia_qevasion: {__version__}")
        print(f"Raiz de configuracion: {config.project_root()}")
        print(f"Cuotas: {config.quota_map()}")
    except Exception as exc:  # pragma: no cover
        print(f"No se pudo importar el paquete: {exc}")
        return 1

    if missing_core:
        print()
        print("Faltan dependencias del nucleo: " + ", ".join(missing_core))
        print("Instala con: python -m pip install -e '.[dev]'")
        return 1

    print()
    print("Entorno listo para la demo. Los extras ml/asr/llm son opcionales.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
