from colombia_qevasion.segment.dedupe import dedupe_records


def test_near_duplicates_are_flagged():
    records = [
        {"pair_id": "A", "question": "¿Cual es la inversion prevista para salud en 2024?"},
        {"pair_id": "B", "question": "¿Cual es la inversion prevista para salud en 2024 ?"},
        {"pair_id": "C", "question": "¿Como va la reforma agraria en el Catatumbo?"},
    ]
    unique, duplicates = dedupe_records(records, threshold=0.9)
    assert len(unique) == 2
    assert len(duplicates) == 1
    assert duplicates[0]["pair_id"] == "B"
    assert duplicates[0]["duplicate_of"] == "A"


def test_no_duplicates_when_texts_differ():
    records = [
        {"pair_id": "A", "question": "¿Cual es la inversion en salud?"},
        {"pair_id": "B", "question": "¿Que paso con la reforma agraria?"},
    ]
    unique, duplicates = dedupe_records(records, threshold=0.95)
    assert len(unique) == 2
    assert duplicates == []
