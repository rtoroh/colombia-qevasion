import json

import pytest
import requests

from colombia_qevasion.ingest.fetch import fetch_many, fetch_source
from colombia_qevasion.ingest.inventory import build_inventory, load_seed

LONG_HTML = "<html><body><p>" + " ".join(["palabra"] * 35) + "</p></body></html>"


class _FakeResponse:
    def __init__(self, text="", content=None, headers=None):
        self.text = text
        self.content = content if content is not None else text.encode("utf-8")
        self.headers = headers or {"Content-Type": "text/html; charset=utf-8"}

    def raise_for_status(self):
        return None


def _record(**overrides):
    base = {
        "source_id": "T-0001",
        "president": "Alvaro Uribe",
        "title": "Entrevista de prueba",
        "date": "2010-02-17",
        "url": "https://example.org/entrevista",
        "source_type": "entrevista_tv",
    }
    base.update(overrides)
    return base


def test_fetch_source_dry_run(tmp_path):
    result = fetch_source(_record(), out_dir=tmp_path, dry_run=True)
    assert result["status"] == "dry_run"
    assert not list(tmp_path.iterdir())


def test_fetch_source_without_url(tmp_path):
    result = fetch_source(_record(url=""), out_dir=tmp_path)
    assert result["status"] == "sin_url"


def test_fetch_source_downloads_html(tmp_path, monkeypatch):
    def fake_get(url, timeout=30, headers=None):
        return _FakeResponse(text=LONG_HTML)

    monkeypatch.setattr("colombia_qevasion.ingest.fetch.requests.get", fake_get)
    result = fetch_source(_record(), out_dir=tmp_path)
    assert result["status"] == "downloaded"
    assert result["n_words"] >= 30
    assert (tmp_path / "T-0001.html").exists()
    assert (tmp_path / "T-0001.txt").exists()
    text = (tmp_path / "T-0001.txt").read_text(encoding="utf-8")
    assert len(text.split()) >= 30


def test_fetch_source_insufficient_text(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "colombia_qevasion.ingest.fetch.requests.get",
        lambda url, timeout=30, headers=None: _FakeResponse(text="<p>poco texto</p>"),
    )
    result = fetch_source(_record(), out_dir=tmp_path)
    assert result["status"] == "texto_insuficiente"


def test_fetch_source_network_error(tmp_path, monkeypatch):
    def fake_get(url, timeout=30, headers=None):
        raise requests.ConnectionError("boom")

    monkeypatch.setattr("colombia_qevasion.ingest.fetch.requests.get", fake_get)
    result = fetch_source(_record(), out_dir=tmp_path)
    assert result["status"] == "error"
    assert "descarga_error" in (result.get("notes") or "")


def test_fetch_source_does_not_mutate_input(tmp_path):
    record = _record()
    frozen = dict(record)
    fetch_source(record, out_dir=tmp_path, dry_run=True)
    assert record == frozen


def test_fetch_many_writes_manifest_and_respects_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "colombia_qevasion.ingest.fetch.requests.get",
        lambda url, timeout=30, headers=None: _FakeResponse(text=LONG_HTML),
    )
    records = [_record(source_id=f"T-{i:04d}") for i in range(4)]
    results = fetch_many(records, out_dir=tmp_path, limit=2)
    assert len(results) == 2
    manifest = json.loads((tmp_path / "fetch_manifest.json").read_text(encoding="utf-8"))
    assert [row["source_id"] for row in manifest] == ["T-0000", "T-0001"]


def test_build_inventory_discards_invalid_rows(tmp_path):
    seed = tmp_path / "seed.csv"
    header = "source_id,president,title,date,url,source_type,venue,language,status,local_path,notes"
    seed.write_text(
        "\n".join(
            [
                header,
                "T-0001,Alvaro Uribe,Entrevista,2010-02-17,https://example.org/1,entrevista_tv,,es,pending,,",
                "T-0002,,Falta presidente,2020-01-01,https://example.org/2,entrevista_tv,,es,pending,,",
                "T-0003,Alvaro Uribe,Fecha invalida,2020-13-99,https://example.org/3,entrevista_tv,,es,pending,,",
            ]
        ),
        encoding="utf-8",
    )
    df = build_inventory(seed_path=seed, out_path=tmp_path / "inventory.csv")
    assert len(df) == 1
    assert df.iloc[0]["source_id"] == "T-0001"
    written = load_seed(tmp_path / "inventory.csv")
    assert len(written) == 1


def test_load_seed_fills_missing_columns(tmp_path):
    seed = tmp_path / "seed.csv"
    seed.write_text(
        "source_id,president,url\nT-0001,Alvaro Uribe,https://example.org/1\n",
        encoding="utf-8",
    )
    df = load_seed(seed)
    for column in ("title", "date", "source_type", "venue", "language", "status", "local_path", "notes"):
        assert column in df.columns
    assert df.iloc[0]["status"] == ""


def test_inventory_stats_empty_and_full():
    from colombia_qevasion.ingest.inventory import inventory_stats

    assert inventory_stats(__import__("pandas").DataFrame())["total"] == 0
    stats = inventory_stats(
        __import__("pandas").DataFrame([{"president": "P1", "status": "pending", "source_type": "tv"}])
    )
    assert stats["total"] == 1
    assert stats["por_presidente"] == {"P1": 1}


@pytest.mark.parametrize("dry_run", [True, False])
def test_fetch_many_empty_records(tmp_path, dry_run):
    results = fetch_many([], out_dir=tmp_path, dry_run=dry_run)
    assert results == []
