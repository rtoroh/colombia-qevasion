import pandas as pd

from colombia_qevasion.demo import (
    annotate_pairs,
    generate_transcripts,
    segment_transcripts,
)
from colombia_qevasion.dataset.build import build_dataset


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
