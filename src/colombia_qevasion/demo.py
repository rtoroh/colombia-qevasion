"""Demo sintetica de punta a punta.

Genera transcripciones ficticias, las segmenta con las reglas reales, simula
tres anotadores con ruido controlado, adjudica, calcula IAA, construye el
dataset y entrena el baseline TF-IDF. Sirve para que un revisor verifique el
pipeline sin descargar audio ni usar GPU.

IMPORTANTE: los textos son plantillas sinteticas. No son citas reales de los
presidentes y no deben usarse como corpus.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import config
from .annotate.adjudicate import adjudicate_both
from .annotate.iaa import alpha_from_long, bootstrap_alpha
from .dataset.build import build_dataset, write_dataset
from .dataset.validate import validate_dataset
from .logging_utils import get_logger
from .models.report import build_markdown_report
from .models.sklearn_baseline import run_baseline
from .schema import Turn, normalize_text
from .segment.rules import segment_turns

LOGGER = get_logger(__name__)

PRESIDENTS = [
    ("Alvaro Uribe", date(2002, 8, 7), date(2010, 8, 7)),
    ("Juan Manuel Santos", date(2010, 8, 7), date(2018, 8, 7)),
    ("Ivan Duque", date(2018, 8, 7), date(2022, 8, 7)),
    ("Gustavo Petro", date(2022, 8, 7), date(2026, 8, 7)),
    ("Abelardo de la Espriella", date(2026, 8, 7), date(2026, 12, 11)),
]

TOPICS = [
    "la inversion en salud",
    "el presupuesto de educacion",
    "la seguridad en las ciudades",
    "la reforma agraria",
    "la transicion energetica",
    "el empleo juvenil",
    "la infraestructura vial",
    "la lucha contra la corrupcion",
]

DEPARTMENTS = [
    "Antioquia",
    "Valle del Cauca",
    "Atlantico",
    "Bolivar",
    "Santander",
    "Narino",
    "Cauca",
    "Cordoba",
    "Boyaca",
    "Meta",
]

QUESTIONS = [
    "¿Cual es la inversion prevista para {topic} en {year}?",
    "¿Como piensa financiar {topic} este ano?",
    "¿Que resultados puede mostrar en {topic}?",
    "¿Por que no ha avanzado {topic}?",
    "¿Va a aumentar el presupuesto para {topic}?",
    "¿Que pasara con {topic} si no se aprueba la reforma?",
    "¿Puede garantizar que {topic} mejorara este ano?",
    "¿Quien es el responsable de {topic}?",
]

ANSWER_BANK: dict[str, list[tuple[str | None, str]]] = {
    "Clear Reply": [
        (
            "Explicit",
            "La inversion prevista para {topic} en {year} es de {n} billones de pesos. "
            "Los recursos ya estan aprobados y se ejecutaran por trimestres.",
        ),
        (
            "Explicit",
            "Si. Vamos a aumentar el presupuesto de {topic} en {n} por ciento. El decreto "
            "fue firmado y la entidad ejecutora rinde cuentas cada trimestre.",
        ),
        (
            "Explicit",
            "El responsable es el ministerio del ramo. La entidad tiene metas publicas, "
            "cronograma y reportes trimestrales que puede consultar.",
        ),
        (
            "Explicit",
            "El resultado de {topic} en {year} fue de {n} puntos. La meta era {m} y la "
            "cumplimos con una ejecucion del {n} por ciento.",
        ),
    ],
    "Ambivalent": [
        (
            "Partial/half-answer",
            "Estamos trabajando en {topic} con todos los sectores. Hay avances importantes "
            "y seguimos evaluando las mejores alternativas para el pais.",
        ),
        (
            "Implicit",
            "Ese es un tema que merece un debate serio. Creo que la conversacion debe darse "
            "con responsabilidad y con las regiones.",
        ),
        (
            "General",
            "Hemos hecho esfuerzos y los resultados se veran. No quiero entrar en cifras "
            "porque el contexto cambia todos los dias.",
        ),
        (
            "Dodging",
            "La respuesta depende de muchas variables. Lo importante es mantener el rumbo y "
            "escuchar a las comunidades en el territorio.",
        ),
    ],
    "Clear Non-Reply": [
        (
            "Declining to answer",
            "Esa pregunta la respondera el ministro en su momento. Yo quiero destacar el "
            "esfuerzo del equipo y de la ciudadania.",
        ),
        (
            "Claims ignorance",
            "No tengo los datos a la mano. Esa cifra la maneja el ministerio y no puedo "
            "confirmarla en este momento.",
        ),
        (
            "Clarification",
            "¿A que se refiere exactamente con ajuste? Con gusto respondo cuando la "
            "pregunta quede precisa para todos los colombianos.",
        ),
    ],
}


def _date_within(rng: np.random.Generator, start: date, end: date) -> date:
    span = max(1, (end - start).days)
    return start + timedelta(days=int(rng.integers(0, span)))


def _source_id(index: int) -> str:
    return f"DEMO-{index:04d}"


def generate_transcripts(
    out_dir: str | Path,
    n_sources: int = 40,
    pairs_per_source: int = 8,
    seed: int | None = None,
) -> list[Path]:
    """Genera transcripciones sinteticas con turnos y verdad de referencia."""
    rng = np.random.default_rng(seed if seed is not None else config.seed())
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clarity_cycle = ["Clear Reply", "Ambivalent", "Clear Non-Reply"]
    written: list[Path] = []

    for source_index in range(n_sources):
        president, start, end = PRESIDENTS[source_index % len(PRESIDENTS)]
        source_id = _source_id(source_index)
        source_date = _date_within(rng, start, end)
        turns: list[dict[str, Any]] = []
        truth: list[dict[str, Any]] = []
        clock = 0.0

        for pair_index in range(pairs_per_source):
            clarity = clarity_cycle[pair_index % len(clarity_cycle)]
            bank = ANSWER_BANK[clarity]
            evasion, answer_template = bank[pair_index % len(bank)]

            topic = TOPICS[int(rng.integers(0, len(TOPICS)))]
            department = DEPARTMENTS[int(rng.integers(0, len(DEPARTMENTS)))]
            year = source_date.year
            question = QUESTIONS[int(rng.integers(0, len(QUESTIONS)))].format(topic=topic, year=year)
            question = f"En {department}, {question[0].lower()}{question[1:]}"
            if pair_index % 7 == 3:
                question = question + " ¿Y como se ejecutara ese presupuesto en los municipios?"

            answer = answer_template.format(
                topic=topic,
                year=year,
                n=3 + (source_index + pair_index) % 9,
                m=2 + (source_index + pair_index) % 7,
            )

            q_start, q_end = clock, clock + 8.0
            a_start, a_end = q_end + 1.0, q_end + 45.0
            clock = a_end + 1.0

            turns.append(
                {
                    "speaker": "PERIODISTA",
                    "role": "journalist",
                    "text": question,
                    "start": q_start,
                    "end": q_end,
                }
            )
            turns.append(
                {
                    "speaker": "PRESIDENTE",
                    "role": "president",
                    "text": answer,
                    "start": a_start,
                    "end": a_end,
                }
            )
            truth.append(
                {
                    "question": normalize_text(question),
                    "question_order": pair_index + 1,
                    "clarity_label": clarity,
                    "evasion_label": evasion,
                }
            )

        payload = {
            "source_id": source_id,
            "president": president,
            "title": f"Entrevista sintetica {source_index + 1}",
            "date": source_date.isoformat(),
            "url": f"https://example.org/demo/{source_id}",
            "source_type": "entrevista_tv",
            "synthetic": True,
            "turns": turns,
            "ground_truth": truth,
        }
        target = out_dir / f"{source_id}.json"
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(target)

    LOGGER.info("Generadas %d transcripciones sinteticas en %s", len(written), out_dir)
    return written


def segment_transcripts(transcripts_dir: str | Path, out_path: str | Path) -> pd.DataFrame:
    """Segmenta las transcripciones sinteticas con las reglas del pipeline."""
    transcripts_dir = Path(transcripts_dir)
    rows: list[dict[str, Any]] = []

    for path in sorted(transcripts_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        turns = [Turn.from_dict(item) for item in payload.get("turns", [])]
        pairs = segment_turns(turns, source_id=payload["source_id"])
        for pair in pairs:
            pair.update(
                {
                    "president": payload["president"],
                    "title": payload["title"],
                    "date": payload["date"],
                    "url": payload["url"],
                    "source_type": payload["source_type"],
                }
            )
            rows.append(pair)

    df = pd.DataFrame(rows)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    LOGGER.info("Segmentados %d pares en %s", len(df), out_path)
    return df


def _noisy_label(
    rng: np.random.Generator,
    truth: str,
    labels: list[str],
    agreement: float,
) -> str:
    if rng.random() < agreement:
        return truth
    alternatives = [label for label in labels if label != truth]
    if not alternatives:
        # Unica tecnica valida para esta claridad (p. ej. Explicit bajo Clear
        # Reply): el codebook obliga a etiquetarla aunque haya desacuerdo.
        return truth
    return str(rng.choice(alternatives))


def annotate_pairs(
    pairs_path: str | Path,
    transcripts_dir: str | Path,
    out_dir: str | Path,
    seed: int | None = None,
    clarity_agreement: float = 0.92,
    evasion_agreement: float = 0.84,
) -> dict[str, Any]:
    """Simula tres anotadores, calcula IAA y adjudica por mayoria."""
    rng = np.random.default_rng((seed if seed is not None else config.seed()) + 1)
    pairs = pd.read_csv(pairs_path, dtype=str).fillna("")
    transcripts_dir = Path(transcripts_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    truth: dict[str, dict[str, str | None]] = {}
    for path in sorted(transcripts_dir.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("ground_truth", []):
            truth[normalize_text(item["question"])] = {
                "clarity": item.get("clarity_label"),
                "evasion": item.get("evasion_label"),
            }

    clarity_labels = config.clarity_labels()
    evasion_labels = config.evasion_labels()
    technique_by_clarity: dict[str, list[str]] = {}
    for technique, clarity in config.evasion_map().items():
        technique_by_clarity.setdefault(clarity, []).append(technique)
    annotators = [f"ann{index}" for index in range(1, 4)]
    long_rows: list[dict[str, Any]] = []

    for _, row in pairs.iterrows():
        key = normalize_text(str(row["question"]))
        reference = truth.get(key, {"clarity": "Ambivalent", "evasion": "General"})
        clarity_truth = str(reference["clarity"])
        evasion_truth = reference["evasion"]

        for annotator in annotators:
            # Los anotadores siguen el codebook: la tecnica se elige dentro del
            # conjunto valido para la claridad asignada (jerarquia QEvasion).
            clarity = _noisy_label(rng, clarity_truth, clarity_labels, clarity_agreement)
            valid = technique_by_clarity.get(clarity, evasion_labels)
            if clarity == clarity_truth and evasion_truth in valid:
                evasion = _noisy_label(rng, str(evasion_truth), valid, evasion_agreement)
            else:
                evasion = str(rng.choice(valid))
            long_rows.append(
                {
                    "pair_id": row["pair_id"],
                    "annotator": annotator,
                    "clarity_label": clarity,
                    "evasion_label": evasion,
                }
            )

    long_df = pd.DataFrame(long_rows)
    long_path = out_dir / "annotations_long.csv"
    long_df.to_csv(long_path, index=False, encoding="utf-8")

    clarity_pivot = long_df.pivot_table(
        index="pair_id", columns="annotator", values="clarity_label", aggfunc="first"
    )
    evasion_pivot = long_df.pivot_table(
        index="pair_id", columns="annotator", values="evasion_label", aggfunc="first"
    )

    iaa = {
        "clarity": alpha_from_long(long_df, label_col="clarity_label"),
        "evasion": alpha_from_long(long_df, label_col="evasion_label"),
        "clarity_bootstrap": bootstrap_alpha(clarity_pivot.values.tolist(), n_boot=300),
        "evasion_bootstrap": bootstrap_alpha(evasion_pivot.values.tolist(), n_boot=300),
    }

    adjudicated = adjudicate_both(long_df)
    adjudicated["clarity_label"] = adjudicated["clarity_label"].fillna("")
    adjudicated["evasion_label"] = adjudicated["evasion_label"].fillna("")

    for annotator in annotators:
        mapping = long_df[long_df["annotator"] == annotator].set_index("pair_id")["clarity_label"].to_dict()
        adjudicated[annotator] = adjudicated["pair_id"].map(mapping)
    adjudicated = adjudicated.rename(
        columns={"ann1": "annotator1", "ann2": "annotator2", "ann3": "annotator3"}
    )

    # El adjudicador humano resuelve empates; en la demo usamos ann1 como
    # tie-breaker de claridad y, para la tecnica, la primera tecnica valida del
    # codebook, garantizando siempre la jerarquia QEvation.
    unresolved = adjudicated["clarity_label"].fillna("") == ""
    adjudicated.loc[unresolved, "clarity_label"] = adjudicated.loc[unresolved, "annotator1"]

    def _valid_technique(clarity: str) -> str:
        valid = sorted(technique_by_clarity.get(clarity, evasion_labels))
        return valid[0] if valid else ""

    clear = adjudicated["clarity_label"] == "Clear Reply"
    adjudicated.loc[clear, "evasion_label"] = "Explicit"
    needs_valid = ~clear & (adjudicated["clarity_label"] != "")
    invalid_map = needs_valid & adjudicated.apply(
        lambda row: config.evasion_map().get(row["evasion_label"], "") != row["clarity_label"],
        axis=1,
    )
    adjudicated.loc[invalid_map, "evasion_label"] = adjudicated.loc[invalid_map, "clarity_label"].map(
        _valid_technique
    )

    adjudicated_path = out_dir / "annotations_adjudicated.csv"
    adjudicated.to_csv(adjudicated_path, index=False, encoding="utf-8")

    iaa_path = out_dir / "iaa.json"
    iaa_path.write_text(json.dumps(iaa, ensure_ascii=False, indent=2, default=float), encoding="utf-8")

    LOGGER.info(
        "Anotaciones simuladas: %d | alpha claridad=%.3f | alpha evasion=%.3f",
        len(long_df),
        iaa["clarity"]["alpha"],
        iaa["evasion"]["alpha"],
    )
    return {
        "long_path": long_path,
        "adjudicated_path": adjudicated_path,
        "iaa_path": iaa_path,
        "iaa": iaa,
        "annotations": len(long_df),
    }


def run_demo(
    out_dir: str | Path = "data/processed/demo",
    n_sources: int = 40,
    pairs_per_source: int = 8,
    seed: int | None = None,
) -> dict[str, Any]:
    """Ejecuta la demo completa y devuelve un resumen serializable."""
    out_dir = Path(out_dir)
    transcripts_dir = out_dir / "transcripts"
    processed_dir = out_dir / "processed"
    metrics_dir = out_dir / "metrics"
    processed_dir.mkdir(parents=True, exist_ok=True)
    metrics_dir.mkdir(parents=True, exist_ok=True)

    generate_transcripts(
        transcripts_dir,
        n_sources=n_sources,
        pairs_per_source=pairs_per_source,
        seed=seed,
    )

    pairs = segment_transcripts(transcripts_dir, processed_dir / "pairs.csv")
    annotation = annotate_pairs(
        processed_dir / "pairs.csv",
        transcripts_dir,
        processed_dir,
        seed=seed,
    )

    adjudicated = pd.read_csv(annotation["adjudicated_path"], dtype=str).fillna("")
    dataset = build_dataset(pairs, adjudicated, dedupe=False)
    validation = validate_dataset(dataset, min_answer_words=5)
    outputs = write_dataset(
        dataset,
        processed_dir,
        name="qa_dataset",
        metadata={
            "synthetic": True,
            "warning": "Textos de plantilla; no son citas reales.",
            "iaa": annotation["iaa"],
            "validation": validation.to_dict(),
        },
    )

    clarity_metrics = run_baseline(
        dataset,
        task="clarity",
        out_dir=metrics_dir,
        seed=seed,
        name="tfidf_logreg",
    )

    evasion_metrics: dict[str, Any] | None = None
    try:
        evasion_metrics = run_baseline(
            dataset,
            task="evasion",
            out_dir=metrics_dir,
            seed=seed,
            name="tfidf_logreg",
        )
    except ValueError as exc:
        LOGGER.warning("No se pudo entrenar evasion: %s", exc)

    report_path = build_markdown_report(
        metrics_dir,
        out_dir / "report.md",
        title="Demo sintetica - resultados del pipeline",
    )

    summary = {
        "synthetic": True,
        "n_sources": n_sources,
        "pairs_per_source": pairs_per_source,
        "pairs_segmented": int(len(pairs)),
        "annotations": int(annotation["annotations"]),
        "dataset_rows": int(len(dataset)),
        "validation_ok": validation.ok,
        "validation_errors": validation.errors,
        "validation_warnings": validation.warnings,
        "iaa": annotation["iaa"],
        "clarity": {
            "macro_f1": clarity_metrics["macro_f1"],
            "accuracy": clarity_metrics["accuracy"],
            "n_test": clarity_metrics["n_test"],
        },
        "evasion": (
            {
                "macro_f1": evasion_metrics["macro_f1"],
                "accuracy": evasion_metrics["accuracy"],
                "n_test": evasion_metrics["n_test"],
            }
            if evasion_metrics
            else None
        ),
        "files": {
            "transcripts": str(transcripts_dir),
            "pairs": str(processed_dir / "pairs.csv"),
            "dataset_csv": str(outputs["csv"]),
            "dataset_jsonl": str(outputs["jsonl"]),
            "annotations_long": str(annotation["long_path"]),
            "annotations_adjudicated": str(annotation["adjudicated_path"]),
            "iaa": str(annotation["iaa_path"]),
            "report": str(report_path),
        },
    }

    summary_path = out_dir / "demo_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=float), encoding="utf-8"
    )
    LOGGER.info("Demo completada: %s", summary_path)
    return summary
