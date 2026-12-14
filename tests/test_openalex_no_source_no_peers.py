"""The OpenAlex fallback returns no peers when the venue has no resolvable OpenAlex source."""

from __future__ import annotations

import io
import json

import pymupdf

from p_accept.fetchers import datasets as ds


def _pdf(pages: int = 8) -> bytes:
    with pymupdf.open() as doc:
        for _ in range(pages):
            doc.new_page().insert_text((72, 72), "diffusion sampling distillation " * 8)
        return doc.tobytes()


def test_openalex_fallback_without_source_returns_no_peers(tmp_path, monkeypatch) -> None:
    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    works = {"results": [{
        "id": "https://openalex.org/W1",
        "title": "Influence-Guided Diffusion for Dataset Distillation",
        "doi": None,
        "primary_location": {"source": {"display_name": "International Conference on Learning Representations"}},
        "best_oa_location": {"pdf_url": "https://proceedings.iclr.cc/paper_files/paper/2025/file/abc-Paper-Conference.pdf"},
        "abstract_inverted_index": {"diffusion": [0], "sampling": [1], "distillation": [2]},
    }]}
    monkeypatch.setattr(ds, "_resolve_primary_openalex_source", lambda venue, **k: ("AISTATS", None))
    monkeypatch.setattr(ds.urllib.request, "urlopen", lambda req, timeout=0: _Resp(json.dumps(works).encode()))
    monkeypatch.setattr(ds, "_read_url", lambda url, timeout: _pdf())
    saved = ds.fetch_openalex_references(
        "AISTATS", 2025, tmp_path / "oa", count=10, candidate_text="diffusion sampling distillation"
    )
    assert saved == []
