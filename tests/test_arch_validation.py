"""Offline controls for paired architecture validation."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from p_accept.presets import read_peer_provenance, write_peer_provenance
from p_accept.protocol import STANDARD_MIN_K

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.arch_autoresearch.pools import split_pool
from experiments.arch_autoresearch.validation import (
    analyze,
    compare_revisions,
    main,
    paired_summary,
)


def _report(pool: str, probability: float, overall: float = 0.5) -> dict:
    return {
        "venue": "ISCA",
        "year": 2027,
        "candidate": "private-draft.pdf",
        "dossier": {"key_strengths": ["private review"]},
        "protocol_audit": {
            "compliant": True,
            "offline_isolated": True,
            "blinding_audit_passed": True,
            "ref_year": 2026,
            "pipeline": "v2.5",
            "vision": True,
            "permutations": 3,
            "k_refs": STANDARD_MIN_K,
            "references": [
                {"sha256_short": f"{pool}{i:011x}", "title": f"private paper {pool} {i}"}
                for i in range(STANDARD_MIN_K)
            ],
        },
        "ranking": {"model": "scripted", "dim_percentiles": {"overall": overall}},
        "calibration": {"p_accept": probability},
    }


def test_split_is_reproducible_and_preserves_only_local_provenance(tmp_path) -> None:
    source = tmp_path / "refs"
    source.mkdir()
    metadata = {}
    for i in range(2 * STANDARD_MIN_K):
        paper = source / f"ref-{i}.pdf"
        paper.write_bytes(f"synthetic paper {i}".encode())
        metadata[paper.name] = {"title": f"Paper {i}", "tier": "main"}
    write_peer_provenance(source, metadata)
    (source / "renamed.pdf").write_bytes((source / "ref-0.pdf").read_bytes())

    sets = []
    for run in ("one", "two"):
        output = tmp_path / run
        main(["split", str(source), str(output), "--seed", "7"])
        for name in ("development", "heldout"):
            folder = output / name
            peers = list(folder.glob("*.pdf"))
            assert len(peers) == STANDARD_MIN_K and all(p.is_symlink() for p in peers)
            assert read_peer_provenance(folder) == {p.name: metadata[p.name] for p in peers}
            sets.append({p.read_bytes() for p in peers})
    assert sets[:2] == sets[2:]
    assert sets[0].isdisjoint(sets[1])
    with pytest.raises(FileExistsError):
        split_pool(source, output)


def test_split_rejects_reencoded_duplicate_without_partial_output(tmp_path) -> None:
    for i in range(2 * STANDARD_MIN_K):
        (tmp_path / f"{i}.pdf").write_bytes(str(i).encode())
    write_peer_provenance(tmp_path, {"0.pdf": {"doi": "10.1/foo"}, "1.pdf": {"doi": "10.1/foo"}})
    dest = tmp_path / "split"
    with pytest.raises(ValueError, match="distinct"):
        split_pool(tmp_path, dest)
    assert not dest.exists()


def test_selection_uses_only_development_and_keeps_regressions() -> None:
    calls = []

    def development(i):
        calls.append(("dev", i))
        return _report("a", [0.8, 0.6, 0.6, 0.3][i])

    def heldout(i):
        calls.append(("heldout", i))
        return _report("b", {0: 0.4, 2: 0.5}[i])

    result = compare_revisions(range(4), development, heldout)
    assert calls == [("dev", 0), ("dev", 1), ("dev", 2), ("dev", 3), ("heldout", 0), ("heldout", 2)]
    assert result["selected_iteration"] == 3
    assert result["development_delta"]["p_accept"] == pytest.approx(-0.2)
    assert result["heldout_delta"]["p_accept"] == pytest.approx(0.1)


@pytest.mark.parametrize("overlap", ["sha256_short", "title", "source_url"])
def test_overlap_with_any_development_stage_is_rejected(overlap) -> None:
    dev = [_report("a", p) for p in (0.4, 0.3, 0.5)]
    heldout = _report("b", 0.4)
    peer = heldout["protocol_audit"]["references"][0]
    peer["source_url"] = "https://arxiv.org/pdf/2101.99999v2"
    # Even a Stage 2 peer seen only on the discarded revision must stay out of the holdout.
    same = {"sha256_short": "f" * 12}
    same[overlap] = "https://arxiv.org/abs/2101.99999v1" if overlap == "source_url" else peer[overlap]
    dev[1]["oral_comparison"] = {"status": "scored", "references": [same]}
    with pytest.raises(ValueError, match="overlap"):
        compare_revisions(dev, lambda r: r, lambda _: heldout)


def test_rejects_protocol_or_comparison_drift() -> None:
    first, second = _report("a", 0.4), _report("a", 0.5)
    second["protocol_audit"]["compliant"] = False
    with pytest.raises(ValueError, match="standard"):
        compare_revisions([first, second], lambda r: r)
    with pytest.raises(ValueError, match="fixed peers"):
        compare_revisions([first, _report("b", 0.5)], lambda r: r)
    different_model = _report("b", 0.6)
    different_model["ranking"]["model"] = "other"
    with pytest.raises(ValueError, match="settings"):
        compare_revisions([first, first], lambda r: r, lambda _: different_model)


def test_offline_plan_and_batch_summary(tmp_path, capsys) -> None:
    def save(name, data):
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
        return name

    baseline = {"development": save("a1", _report("a", 0.4)), "heldout": "b1"}
    revision = {"development": save("a2", _report("a", 0.6)), "heldout": "b2"}
    discarded = {"development": save("a3", _report("a", 0.45))}
    manifest = tmp_path / save("study.json", {"x": [baseline, revision, discarded]})
    main(["compare", str(manifest), "--plan"])
    plan = json.loads(capsys.readouterr().out)
    assert plan["manuscripts"]["x"]["selected_iteration"] == 2
    assert "heldout_delta" not in plan["manuscripts"]["x"]

    save("b1", _report("b", 0.5, 0.4))
    save("b2", _report("b", 0.4, 0.6))
    main(["compare", str(manifest)])
    output = capsys.readouterr().out
    assert "private" not in output and str(tmp_path) not in output
    result = json.loads(output)
    assert result["paired_changes"]["development_delta"]["p_accept"]["improved"] == 1
    heldout = result["paired_changes"]["heldout_delta"]
    assert heldout["p_accept"]["regressed"] == 1
    assert heldout["overall"]["mean"] == pytest.approx(0.2)
    assert heldout["overall"]["mean_ci95"] is None


def test_paired_summary_resamples_manuscripts() -> None:
    deltas = [0.2, -0.05, 0]
    summary = paired_summary(deltas)
    assert summary == paired_summary(deltas)
    assert summary["mean"] == pytest.approx(0.05)
    assert summary["median"] == 0
    assert summary["improved"] == summary["regressed"] == summary["unchanged"] == 1
    assert summary["mean_ci95"] == pytest.approx([-0.05, 0.2])


def test_batch_weights_each_manuscript_once(tmp_path) -> None:
    cases = {}
    for case_id, scores in (("first", [0.2, 0.4]), ("second", [0.5, 0.45, 0.6, 0.55])):
        revisions = []
        for i, score in enumerate(scores):
            path = tmp_path / f"{case_id}-{i}.json"
            path.write_text(json.dumps(_report("a", score)), encoding="utf-8")
            revisions.append({"development": path.name})
        cases[case_id] = revisions
    manifest = tmp_path / "batch.json"
    manifest.write_text(json.dumps(cases), encoding="utf-8")

    plan = analyze(manifest, plan=True)
    assert plan["n_manuscripts"] == 2
    assert plan["manuscripts"]["first"]["selected_iteration"] == 2
    assert plan["manuscripts"]["second"]["selected_iteration"] == 3
    with pytest.raises(ValueError, match="first.*heldout"):
        analyze(manifest)
    for case_id, revisions in cases.items():
        best = plan["manuscripts"][case_id]["selected_iteration"]
        for i in (1, best):
            path = tmp_path / f"{case_id}-heldout-{i}.json"
            path.write_text(json.dumps(_report("b", 0.1 * i)), encoding="utf-8")
            revisions[i - 1]["heldout"] = path.name
    manifest.write_text(json.dumps(cases), encoding="utf-8")
    results = analyze(manifest)["paired_changes"]
    assert results["development_delta"]["p_accept"]["mean"] == pytest.approx(0.15)
    assert results["heldout_delta"]["p_accept"]["mean"] == pytest.approx(0.15)


def test_report_contract_with_bundled_architecture_example() -> None:
    report = json.loads(
        (ROOT / "examples" / "example_report_RPU_vs_ISCA2025.json").read_text(encoding="utf-8")
    )
    plan = compare_revisions([report, report], lambda r: r)
    assert plan["development_delta"] == {"p_accept": 0.0, "overall": 0.0}
