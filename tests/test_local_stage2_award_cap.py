"""Local Stage 2 folders cap award peers at --oral-awards when non-award peers can fill K."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

import pytest

from p_accept import oral as oral_mod
from p_accept import presets
from p_accept.blind import RawPaper
from p_accept.presets import _PEER_SIDECAR

CAND = RawPaper(
    paper_id="cand",
    title="A Study of Reasoning in Language Models",
    abstract="We study large language models, attention, training dynamics and reasoning benchmarks.",
    raw_text="A Study of Reasoning in Language Models. " * 20,
)


def _iclr2025(tier: str, n: int) -> list[dict]:
    preset = presets.resolve_preset("ICLR", ref_year=2025)
    return [p for p in presets.load_preset_papers(preset) if p.get("tier") == tier][:n]


def _paper(path: Path, title: str, label: str) -> RawPaper:
    body = f"{title}. Large language models, attention, training dynamics and reasoning benchmarks. " * 20
    return RawPaper(paper_id=path.stem, title=title, abstract=body[:600], raw_text=body, source_path=str(path), label=label)


@pytest.fixture
def titles(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    by_stem: dict[str, str] = {}

    def _fake_blind(path: Path, venue: str = "", label: str = "oral", **kwargs):
        sidecar = path.parent / _PEER_SIDECAR
        meta = json.loads(sidecar.read_text(encoding="utf-8")).get(path.name, {}) if sidecar.exists() else {}
        return _paper(path, meta.get("title") or by_stem[path.stem], label)

    def _fake_download(preset, matches, k, cache_dir, **kwargs):
        cache_dir = Path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        sidecar = cache_dir / _PEER_SIDECAR
        prov = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
        paths = []
        for m in sorted(matches, key=lambda p: p.get("similarity", 0), reverse=True)[:k]:
            path = cache_dir / f"{m['id']}.pdf"
            path.write_bytes(f"%PDF-1.4\n%{m['id']}\n".encode())
            paths.append(path)
            prov[path.name] = {
                "paper_id": m["id"],
                "title": m["title"],
                "tier": m["tier"],
                "venue": preset["venue"],
                "year": preset["year"],
            }
        sidecar.write_text(json.dumps(prov), encoding="utf-8")
        return {"pdf_paths": paths}

    monkeypatch.setattr(oral_mod, "blind_pdf_file", _fake_blind)
    monkeypatch.setattr(oral_mod, "download_preset_peers", _fake_download)
    monkeypatch.setattr(oral_mod, "is_valid_pdf", lambda b, min_pages=1: True)
    return by_stem


def _local_folder(directory: Path, titles: dict[str, str], *, sidecar: bool, n_oral: int = 12) -> Path:
    directory.mkdir()
    prov = {}
    for rec in _iclr2025("award", 6) + _iclr2025("oral", n_oral):
        (directory / f"{rec['id']}.pdf").write_bytes(f"%PDF-1.4\n%{rec['id']}\n".encode())
        titles[rec["id"]] = rec["title"]
        prov[f"{rec['id']}.pdf"] = {"paper_id": rec["id"], "title": rec["title"], "tier": rec["tier"], "venue": "ICLR", "year": 2025}
    if sidecar:
        (directory / _PEER_SIDECAR).write_text(json.dumps(prov), encoding="utf-8")
    return directory


def _mix(directory: Path, award_quota: int, *, fetch: bool = False) -> dict[str, int]:
    pool, _ = oral_mod.oral_references(
        CAND, [], "ICLR", 2025, directory=directory, fetch=fetch, k=10, award_quota=award_quota
    )
    return dict(Counter(r.label for r in pool.valid_refs))


@pytest.mark.parametrize("sidecar", [True, False])
def test_local_folder_honours_oral_awards(titles: dict[str, str], tmp_path: Path, sidecar: bool) -> None:
    folder = _local_folder(tmp_path / "oral", titles, sidecar=sidecar)
    assert _mix(folder, 0) == {"oral": 10}
    assert _mix(folder, 1) == {"award": 1, "oral": 9}
    assert _mix(folder, 3) == {"award": 3, "oral": 7}


def test_rerun_on_fetched_folder_keeps_award_oral_split(titles: dict[str, str], tmp_path: Path) -> None:
    folder = tmp_path / "refs" / "oral"
    assert _mix(folder, 3, fetch=True) == {"award": 3, "oral": 7}
    prov = json.loads((folder / _PEER_SIDECAR).read_text(encoding="utf-8"))
    assert sum(meta["tier"] == "award" for meta in prov.values()) > 3  # the fetch keeps spare award PDFs
    assert _mix(folder, 3) == {"award": 3, "oral": 7}


def test_local_folder_expands_awards_only_to_fill_k(titles: dict[str, str], tmp_path: Path) -> None:
    folder = _local_folder(tmp_path / "oral", titles, sidecar=True, n_oral=5)
    assert _mix(folder, 3) == {"award": 5, "oral": 5}
