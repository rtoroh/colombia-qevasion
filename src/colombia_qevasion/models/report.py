"""Generacion de reportes Markdown a partir de metricas JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_results(results_dir: str | Path) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for path in sorted(Path(results_dir).glob("*.metrics.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["_file"] = path.name
        results.append(payload)
    return results


def build_markdown_report(
    results_dir: str | Path,
    out_path: str | Path,
    title: str = "Resultados de baselines",
) -> Path:
    """Construye una tabla comparativa con macro-F1 y metricas por clase."""
    results = _load_results(results_dir)
    lines = [f"# {title}", ""]

    if not results:
        lines.append("_No se encontraron archivos `*.metrics.json`._")
    else:
        lines.extend(
            [
                "| Modelo | Tarea | Split | n test | Macro-F1 | Accuracy | IC 95% |",
                "|---|---|---|---:|---:|---:|---|",
            ]
        )
        for result in results:
            confidence = result.get("bootstrap") or {}
            interval = (
                f"[{confidence.get('lower', float('nan')):.3f}, "
                f"{confidence.get('upper', float('nan')):.3f}]"
                if confidence
                else "-"
            )
            lines.append(
                "| {model} | {task} | {split} | {n_test} | {macro_f1:.3f} | "
                "{accuracy:.3f} | {interval} |".format(
                    model=result.get("model", "?"),
                    task=result.get("task", "?"),
                    split=result.get("split", "?"),
                    n_test=result.get("n_test", 0),
                    macro_f1=float(result.get("macro_f1", 0.0)),
                    accuracy=float(result.get("accuracy", 0.0)),
                    interval=interval,
                )
            )

        lines.extend(["", "## Detalle por clase", ""])
        for result in results:
            per_class = result.get("per_class") or {}
            if not per_class:
                continue
            lines.append(
                f"### {result.get('model', '?')} - {result.get('task', '?')} "
                f"({result.get('_file', '')})"
            )
            lines.extend(
                [
                    "",
                    "| Clase | Precision | Recall | F1 | Soporte |",
                    "|---|---:|---:|---:|---:|",
                ]
            )
            for label, values in per_class.items():
                lines.append(
                    f"| {label} | {values['precision']:.3f} | {values['recall']:.3f} | "
                    f"{values['f1']:.3f} | {values['support']} |"
                )
            lines.append("")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
