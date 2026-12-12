"""Interfaz de linea de comandos del pipeline."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from . import __version__, config
from .logging_utils import get_logger, setup_logging

LOGGER = get_logger(__name__)


def _json_default(value: Any) -> Any:
    if hasattr(value, "item"):
        return value.item()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _write_json(path: str | Path, payload: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )


def cmd_demo(args: argparse.Namespace) -> int:
    from .demo import run_demo

    summary = run_demo(
        out_dir=args.out,
        n_sources=args.n_sources,
        pairs_per_source=args.pairs_per_source,
        seed=args.seed,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=_json_default))
    return 0


def cmd_inventory(args: argparse.Namespace) -> int:
    from .ingest.inventory import build_inventory, inventory_stats

    df = build_inventory(seed_path=args.seed, out_path=args.out)
    print(json.dumps(inventory_stats(df), ensure_ascii=False, indent=2, default=_json_default))
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    from .ingest.fetch import fetch_many
    from .ingest.inventory import inventory_stats

    df = pd.read_csv(args.inventory, dtype=str).fillna("")
    records = df.to_dict(orient="records")
    results = fetch_many(records, out_dir=args.out, limit=args.limit, dry_run=args.dry_run)
    print(
        json.dumps(
            inventory_stats(pd.DataFrame(results)), ensure_ascii=False, indent=2, default=_json_default
        )
    )
    return 0


def cmd_transcribe(args: argparse.Namespace) -> int:
    from .transcribe.asr import transcribe_directory

    written = transcribe_directory(
        args.input,
        args.out,
        model_size=args.model,
        device=args.device,
    )
    print(f"Transcritos {len(written)} archivos en {args.out}")
    return 0


def cmd_segment(args: argparse.Namespace) -> int:
    from .schema import Turn
    from .segment.llm import segment_with_llm
    from .segment.rules import segment_turns

    source_dir = Path(args.input)
    rows: list[dict[str, Any]] = []

    for path in sorted(source_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        source_id = payload.get("source_id", path.stem)
        if args.method == "llm":
            text = "\n".join(
                f"{turn.get('speaker')}: {turn.get('text')}" for turn in payload.get("turns", [])
            )
            pairs = segment_with_llm(
                text,
                president=payload.get("president", ""),
                title=payload.get("title", ""),
                date=str(payload.get("date", "")),
            )
        else:
            turns = [Turn.from_dict(item) for item in payload.get("turns", [])]
            pairs = segment_turns(turns, source_id=source_id)

        for index, pair in enumerate(pairs, start=1):
            pair.setdefault("pair_id", f"{source_id}-Q{index:03d}")
            pair.setdefault("source_id", source_id)
            pair.setdefault("question_order", index)
            pair.update(
                {
                    "president": payload.get("president", ""),
                    "title": payload.get("title", ""),
                    "date": payload.get("date", ""),
                    "url": payload.get("url", ""),
                    "source_type": payload.get("source_type", ""),
                }
            )
            rows.append(pair)

    df = pd.DataFrame(rows)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Segmentados {len(df)} pares en {out_path}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    from .annotate.labelstudio import assign_control, export_tasks

    df = pd.read_csv(args.pairs, dtype=str).fillna("")
    records = df.to_dict(orient="records")
    control_size = args.control_size
    if control_size is not None and control_size > 0 and args.control_out:
        control, full = assign_control(records, control_size=control_size)
        export_tasks(control, args.control_out, include_metadata=False)
        count = export_tasks(full, args.out, include_metadata=True)
        print(f"Exportadas {count} tareas completas y {len(control)} de control (cegadas)")
        return 0
    count = export_tasks(records, args.out, include_metadata=True)
    print(f"Exportadas {count} tareas")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    from .annotate.labelstudio import import_results

    df = import_results(args.results, args.out)
    print(f"Importadas {len(df)} anotaciones en {args.out}")
    return 0


def cmd_adjudicate(args: argparse.Namespace) -> int:
    from .annotate.adjudicate import UNRESOLVED, adjudicate_both, disagreement_queue

    df = pd.read_csv(args.annotations, dtype=str).fillna("")
    adjudicated = adjudicate_both(df)
    adjudicated.to_csv(args.out, index=False, encoding="utf-8")
    queue = disagreement_queue(adjudicated)
    pending = int((adjudicated == UNRESOLVED).sum(axis=1).astype(bool).sum())
    print(f"Adjudicadas {len(adjudicated)} unidades en {args.out} (pendientes: {pending})")
    if args.queue_out:
        queue.to_csv(args.queue_out, index=False, encoding="utf-8")
        print(f"Cola de desacuerdos: {len(queue)} unidades en {args.queue_out}")
    return 0


def cmd_export_disagreements(args: argparse.Namespace) -> int:
    from .annotate.adjudicate import disagreement_queue

    df = pd.read_csv(args.adjudicated, dtype=str).fillna("")
    queue = disagreement_queue(df)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    queue.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Cola de desacuerdos: {len(queue)} unidades en {out_path}")
    return 0


def cmd_apply_adjudication(args: argparse.Namespace) -> int:
    from .annotate.adjudicate import UNRESOLVED, apply_adjudication_log

    adjudicated = pd.read_csv(args.adjudicated, dtype=str).fillna("")
    log = pd.read_csv(args.log, dtype=str).fillna("")
    updated, applied = apply_adjudication_log(adjudicated, log)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    updated.to_csv(out_path, index=False, encoding="utf-8")
    pending = int((updated == UNRESOLVED).sum(axis=1).astype(bool).sum())
    print(f"Decisiones aplicadas: {applied} | pendientes restantes: {pending} | salida: {out_path}")
    return 0


def cmd_iaa(args: argparse.Namespace) -> int:
    from .annotate.iaa import alpha_from_long, bootstrap_alpha

    df = pd.read_csv(args.annotations, dtype=str).fillna("")
    payload: dict[str, Any] = {}
    for task, column in (("clarity", "clarity_label"), ("evasion", "evasion_label")):
        result = alpha_from_long(df, label_col=column)
        pivot = df.pivot_table(index="pair_id", columns="annotator", values=column, aggfunc="first")
        result["bootstrap"] = bootstrap_alpha(pivot.values.tolist(), n_boot=args.bootstrap)
        payload[task] = result
    _write_json(args.out, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default))
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from .dataset.build import build_dataset, load_pairs, write_dataset
    from .dataset.validate import validate_dataset

    pairs = load_pairs(args.pairs)
    annotations = None
    if args.annotations:
        annotations = pd.read_csv(args.annotations, dtype=str).fillna("")
    dataset = build_dataset(pairs, annotations, dedupe=not args.no_dedupe)
    report = validate_dataset(dataset, min_answer_words=args.min_answer_words)
    outputs = write_dataset(
        dataset,
        args.out,
        name=args.name,
        metadata={"validation": report.to_dict()},
    )
    if args.report:
        _write_json(args.report, report.to_dict())
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2, default=_json_default))
    print(f"Dataset CSV: {outputs['csv']}")
    return 0 if report.ok else 1


def cmd_validate(args: argparse.Namespace) -> int:
    from .dataset.validate import validate_dataset

    df = pd.read_csv(args.dataset, dtype=str).fillna("")
    report = validate_dataset(df, min_answer_words=args.min_answer_words)
    payload = report.to_dict()
    if args.out:
        _write_json(args.out, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default))
    return 0 if report.ok else 1


def cmd_convert(args: argparse.Namespace) -> int:
    from .dataset.convert import to_qevasion

    df = pd.read_csv(args.dataset, dtype=str).fillna("")
    converted = to_qevasion(df, task=args.task, include_metadata=args.metadata)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    converted.to_csv(args.out, index=False, encoding="utf-8")
    print(f"Escritas {len(converted)} filas en {args.out}")
    return 0


def cmd_split(args: argparse.Namespace) -> int:
    from .models.split import grouped_split

    df = pd.read_csv(args.dataset, dtype=str).fillna("")
    train, test = grouped_split(df, group_col=args.group, test_size=args.test_size)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    train.to_csv(out_dir / "train.csv", index=False, encoding="utf-8")
    test.to_csv(out_dir / "test.csv", index=False, encoding="utf-8")
    print(f"train={len(train)} test={len(test)} grupos_test={test[args.group].nunique()}")
    return 0


def cmd_train_sklearn(args: argparse.Namespace) -> int:
    from .models.sklearn_baseline import run_baseline

    df = pd.read_csv(args.dataset, dtype=str).fillna("")
    metrics = run_baseline(
        df,
        task=args.task,
        out_dir=args.out,
        seed=args.seed,
        test_size=args.test_size,
        allow_unresolved=args.allow_unresolved,
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2, default=_json_default))
    return 0


def cmd_train_encoder(args: argparse.Namespace) -> int:
    from .models.encoder import train_encoder

    metrics = train_encoder(
        dataset_path=args.dataset,
        model_name=args.model,
        task=args.task,
        out_dir=args.out,
        seed=args.seed,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lopo=args.lopo,
        allow_unresolved=args.allow_unresolved,
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2, default=_json_default))
    return 0


def cmd_zero_shot(args: argparse.Namespace) -> int:
    from .models.zero_shot import run_zero_shot

    df = pd.read_csv(args.dataset, dtype=str).fillna("")
    predictions = run_zero_shot(df, out_dir=args.out, model=args.model, limit=args.limit)
    print(f"Predicciones: {len(predictions)} en {args.out}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    from .models.report import build_markdown_report

    path = build_markdown_report(args.metrics, args.out, title=args.title)
    print(f"Reporte escrito en {path}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    packages = [
        "pandas",
        "numpy",
        "sklearn",
        "yaml",
        "pydantic",
        "requests",
        "bs4",
        "pdfplumber",
        "torch",
        "transformers",
        "faster_whisper",
        "pyannote.audio",
        "openai",
    ]
    checks = []
    for package in packages:
        try:
            installed = importlib.util.find_spec(package) is not None
        except (ImportError, ModuleNotFoundError, ValueError):
            installed = False
        checks.append({"package": package, "installed": installed})
    payload = {
        "version": __version__,
        "python": sys.version,
        "project_root": str(config.project_root()),
        "packages": checks,
        "quotas": config.quota_map(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cqe",
        description="QEvasion Colombia: pipeline de corpus y baselines",
    )
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Ejecuta la demo sintetica de punta a punta")
    demo.add_argument("--out", default="data/processed/demo")
    demo.add_argument("--n-sources", type=int, default=40)
    demo.add_argument("--pairs-per-source", type=int, default=8)
    demo.add_argument("--seed", type=int, default=None)
    demo.set_defaults(func=cmd_demo)

    inventory = sub.add_parser("inventory", help="Construye el inventario de fuentes")
    inventory.add_argument("--seed", default=None)
    inventory.add_argument("--out", default=None)
    inventory.set_defaults(func=cmd_inventory)

    fetch = sub.add_parser("fetch", help="Descarga fuentes del inventario")
    fetch.add_argument("--inventory", required=True)
    fetch.add_argument("--out", default="data/raw")
    fetch.add_argument("--limit", type=int, default=None)
    fetch.add_argument("--dry-run", action="store_true")
    fetch.set_defaults(func=cmd_fetch)

    transcribe = sub.add_parser("transcribe", help="Transcribe audio con faster-whisper")
    transcribe.add_argument("--input", required=True)
    transcribe.add_argument("--out", required=True)
    transcribe.add_argument("--model", default="large-v3")
    transcribe.add_argument("--device", default="auto")
    transcribe.set_defaults(func=cmd_transcribe)

    segment = sub.add_parser("segment", help="Segmenta transcripciones en pares QA")
    segment.add_argument("--input", required=True)
    segment.add_argument("--out", required=True)
    segment.add_argument("--method", choices=["rules", "llm"], default="rules")
    segment.set_defaults(func=cmd_segment)

    export = sub.add_parser("export-annotation", help="Exporta tareas a Label Studio")
    export.add_argument("--pairs", required=True)
    export.add_argument("--out", required=True, help="JSON de tareas completas")
    export.add_argument(
        "--control-out",
        default=None,
        help="JSON de tareas de control (cegadas); requiere --control-size > 0",
    )
    export.add_argument(
        "--control-size",
        type=int,
        default=None,
        help="Numero de tareas cegadas (por defecto: 0, sin control)",
    )
    export.set_defaults(func=cmd_export)

    import_cmd = sub.add_parser("import-annotation", help="Importa resultados de Label Studio")
    import_cmd.add_argument("--results", required=True)
    import_cmd.add_argument("--out", required=True)
    import_cmd.set_defaults(func=cmd_import)

    adjudicate = sub.add_parser("adjudicate", help="Adjudica por mayoria (empates: UNRESOLVED)")
    adjudicate.add_argument("--annotations", required=True)
    adjudicate.add_argument("--out", required=True)
    adjudicate.add_argument("--queue-out", default=None, help="CSV con la cola de desacuerdos")
    adjudicate.set_defaults(func=cmd_adjudicate)

    export_disagreements = sub.add_parser(
        "export-disagreements", help="Exporta la cola de desacuerdos (UNRESOLVED)"
    )
    export_disagreements.add_argument("--adjudicated", required=True)
    export_disagreements.add_argument("--out", required=True)
    export_disagreements.set_defaults(func=cmd_export_disagreements)

    apply_adjudication = sub.add_parser(
        "apply-adjudication", help="Aplica el log de decisiones del adjudicador humano"
    )
    apply_adjudication.add_argument("--adjudicated", required=True)
    apply_adjudication.add_argument("--log", required=True)
    apply_adjudication.add_argument("--out", required=True)
    apply_adjudication.set_defaults(func=cmd_apply_adjudication)

    iaa = sub.add_parser("iaa", help="Calcula Krippendorff alpha")
    iaa.add_argument("--annotations", required=True)
    iaa.add_argument("--out", required=True)
    iaa.add_argument("--bootstrap", type=int, default=1000)
    iaa.set_defaults(func=cmd_iaa)

    build = sub.add_parser("build", help="Construye el dataset final")
    build.add_argument("--pairs", required=True)
    build.add_argument("--annotations", default=None)
    build.add_argument("--out", required=True)
    build.add_argument("--name", default="qa_dataset")
    build.add_argument("--min-answer-words", type=int, default=8)
    build.add_argument("--no-dedupe", action="store_true")
    build.add_argument("--report", default=None)
    build.set_defaults(func=cmd_build)

    validate = sub.add_parser("validate", help="Valida un dataset")
    validate.add_argument("--dataset", required=True)
    validate.add_argument("--out", default=None)
    validate.add_argument("--min-answer-words", type=int, default=8)
    validate.set_defaults(func=cmd_validate)

    convert = sub.add_parser("convert", help="Convierte al formato QEvasion")
    convert.add_argument("--dataset", required=True)
    convert.add_argument("--out", required=True)
    convert.add_argument("--task", choices=["clarity", "evasion"], default="clarity")
    convert.add_argument("--metadata", action="store_true")
    convert.set_defaults(func=cmd_convert)

    split = sub.add_parser("split", help="Genera split agrupado train/test")
    split.add_argument("--dataset", required=True)
    split.add_argument("--out", required=True)
    split.add_argument("--group", default="split_group")
    split.add_argument("--test-size", type=float, default=0.2)
    split.set_defaults(func=cmd_split)

    train_sklearn = sub.add_parser("train-sklearn", help="Baseline TF-IDF + regresion logistica")
    train_sklearn.add_argument("--dataset", required=True)
    train_sklearn.add_argument("--task", choices=["clarity", "evasion"], default="clarity")
    train_sklearn.add_argument("--out", default="outputs/sklearn")
    train_sklearn.add_argument("--seed", type=int, default=None)
    train_sklearn.add_argument("--test-size", type=float, default=None)
    train_sklearn.add_argument(
        "--allow-unresolved",
        action="store_true",
        help="Permite entrenar aunque haya filas UNRESOLVED (se excluyen del split)",
    )
    train_sklearn.set_defaults(func=cmd_train_sklearn)

    train_encoder = sub.add_parser("train-encoder", help="Fine-tuning de un encoder")
    train_encoder.add_argument("--dataset", required=True)
    train_encoder.add_argument("--model", default="dccuchile/bert-base-spanish-wwm-cased")
    train_encoder.add_argument("--task", choices=["clarity", "evasion"], default="clarity")
    train_encoder.add_argument("--out", default="outputs/encoder")
    train_encoder.add_argument("--seed", type=int, default=None)
    train_encoder.add_argument("--epochs", type=int, default=None)
    train_encoder.add_argument("--batch-size", type=int, default=None)
    train_encoder.add_argument("--lopo", action="store_true")
    train_encoder.add_argument(
        "--allow-unresolved",
        action="store_true",
        help="Permite entrenar aunque haya filas UNRESOLVED (se excluyen del split)",
    )
    train_encoder.set_defaults(func=cmd_train_encoder)

    zero_shot = sub.add_parser("zero-shot", help="Baseline zero-shot con LLM")
    zero_shot.add_argument("--dataset", required=True)
    zero_shot.add_argument("--out", default="outputs/zero_shot")
    zero_shot.add_argument("--model", default=None)
    zero_shot.add_argument("--limit", type=int, default=None)
    zero_shot.set_defaults(func=cmd_zero_shot)

    report = sub.add_parser("report", help="Genera reporte Markdown de metricas")
    report.add_argument("--metrics", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--title", default="Resultados de baselines")
    report.set_defaults(func=cmd_report)

    check = sub.add_parser("check", help="Verifica entorno y dependencias")
    check.set_defaults(func=cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(args.log_level)
    if not hasattr(args, "func"):
        parser.print_help()
        return 2
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
