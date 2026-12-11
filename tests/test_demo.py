import json

import pandas as pd

from colombia_qevasion.dataset.build import build_dataset
from colombia_qevasion.demo import (
    annotate_pairs,
    generate_transcripts,
    run_demo,
    segment_transcripts,
)


def test_demo_pipeline(tmp_path):
    transcripts = tmp_path / "transcripts"
    processed = tmp_path / "processed"

    generate_transcripts(transcripts, n_sources=6, pairs_per_source=6, seed=11)
    pairs = segment_transcripts(transcripts, processed / "pairs.csv")
    assert len(pairs) == 36
    assert pairs["pair_id"].is_unique

    annotation = annotate_pairs(
        processed / "pairs.csv",
        transcripts,
        processed,
        seed=11,
    )
    assert annotation["annotations"] == 36 * 3
    assert annotation["iaa"]["clarity"]["alpha"] > 0.4

    adjudicated = pd.read_csv(annotation["adjudicated_path"], dtype=str).fillna("")
    dataset = build_dataset(pairs, adjudicated, dedupe=False)
    assert len(dataset) == 36
    assert dataset["clarity_label"].str.len().gt(0).all()
    assert dataset["evasion_label"].notna().any()


def test_demo_deterministic_under_fixed_seed(tmp_path):
    """Misma semilla produce exactamente los mismos pares y anotaciones."""
    outputs = []
    for run_index in (1, 2):
        run_dir = tmp_path / f"run{run_index}"
        generate_transcripts(run_dir / "transcripts", n_sources=4, pairs_per_source=4, seed=99)
        segment_transcripts(run_dir / "transcripts", run_dir / "pairs.csv")
        annotate_pairs(run_dir / "pairs.csv", run_dir / "transcripts", run_dir, seed=99)
        outputs.append(
            {
                name: (run_dir / name).read_text(encoding="utf-8")
                for name in ("pairs.csv", "annotations_long.csv", "annotations_adjudicated.csv", "iaa.json")
            }
        )
    assert outputs[0] == outputs[1]


def test_run_demo_end_to_end(tmp_path):
    summary = run_demo(out_dir=tmp_path / "demo", n_sources=4, pairs_per_source=4, seed=5)
    demo_dir = tmp_path / "demo"

    # Invariantes estructurales del resumen.
    assert summary["synthetic"] is True
    assert summary["pairs_segmented"] == 16
    assert summary["dataset_rows"] == 16
    assert summary["annotations"] == 48
    assert summary["validation_ok"] is True
    assert summary["validation_errors"] == []
    assert summary["clarity"]["n_test"] > 0
    assert 0.0 <= summary["clarity"]["macro_f1"] <= 1.0
    assert -1.0 <= summary["iaa"]["clarity"]["alpha"] <= 1.0

    # Artefactos escritos en disco.
    for relative in ("demo_summary.json", "report.md", "processed/qa_dataset.csv", "processed/iaa.json"):
        assert (demo_dir / relative).exists(), relative

    written_summary = json.loads((demo_dir / "demo_summary.json").read_text(encoding="utf-8"))
    assert written_summary["dataset_rows"] == 16

    dataset = pd.read_csv(demo_dir / "processed" / "qa_dataset.csv", dtype=str).fillna("")
    assert dataset["split_group"].nunique() == 4
    assert dataset["pair_id"].is_unique
    assert (demo_dir / "processed" / "qa_dataset.meta.json").exists()
