"""A truncated peer download in the OpenAlex fallback skips that peer instead of aborting the fetch."""

from __future__ import annotations

import http.client
import io
import json

from p_accept.fetchers import datasets as ds


def _truncated(url: str, timeout: int) -> bytes:
    raise http.client.IncompleteRead(b"%PDF-1.5 partial", 4_000_000)


def test_save_sourced_pdf_skips_truncated_download(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(ds, "_read_url", _truncated)
    source = {"source_url": "https://example.org/peer.pdf", "venue": "MyVenue", "title": "A Peer Paper"}
    assert ds._save_sourced_pdf(tmp_path / "peer.pdf", source, {}) is False


def test_openalex_fallback_survives_truncated_download(tmp_path, monkeypatch) -> None:
    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    works = {"results": [{
        "id": "https://openalex.org/W1", "title": "A Peer Paper", "doi": None,
        "best_oa_location": {"pdf_url": "https://example.org/peer.pdf"},
    }]}
    monkeypatch.setattr(ds, "_read_url", _truncated)
    monkeypatch.setattr(ds, "_resolve_primary_openalex_source", lambda venue, **k: ("Some Venue", "S123"))
    monkeypatch.setattr(ds.urllib.request, "urlopen", lambda req, timeout=0: _Resp(json.dumps(works).encode()))
    assert ds.fetch_openalex_references("MyVenue", 2025, tmp_path / "oa", count=1) == []
