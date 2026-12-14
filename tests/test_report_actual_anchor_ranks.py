"""Reports print the blind ranks of the pairwise anchors that were actually dueled."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

from p_accept.cli import _select_pairwise_anchors
from p_accept.ranking import DirectPairwiseResult
from p_accept.report import format_report_markdown

PAYLOAD = json.loads(Path("examples/example_report_ICLR2025_Oral.json").read_text(encoding="utf-8"))


def _pool(k: int) -> tuple[list[str], list[str]]:
    keys = [f"p{i:02d}" for i in range(1, k + 1)]  # best blind rank first
    return keys, [key for key, _ in _select_pairwise_anchors(keys, {key: "" for key in keys})]


def _markdown(ranking: dict, pairwise: dict | None, oral: dict | None) -> str:
    return format_report_markdown(
        "Draft",
        PAYLOAD["venue"],
        SimpleNamespace(**ranking),
        PAYLOAD["calibration"],
        PAYLOAD["dossier"],
        pairwise_res=DirectPairwiseResult(**pairwise) if pairwise else None,
        oral_comparison=oral,
    )


def test_stage1_anchor_ranks_for_k12() -> None:
    keys, anchors = _pool(12)
    pw = copy.deepcopy(PAYLOAD["pairwise"])
    pw["anchor_keys"] = anchors
    for detail, key in zip(pw["anchor_details"], anchors):
        detail["ref_key"] = key
    md = _markdown(dict(PAYLOAD["ranking"], ref_ordered_keys=keys, k_refs=12), pw, None)
    assert "Stratified Accepted Anchors (`#3 / #6 / #10`)" in md


def test_stage2_anchor_ranks_for_oral_k6() -> None:
    keys, anchors = _pool(6)
    oral = copy.deepcopy(PAYLOAD["oral_comparison"])
    oral["k_refs"] = 6
    oral["references"] = oral["references"][:6]
    oral["ranking"]["ref_ordered_keys"] = keys
    oral["pairwise"]["anchor_keys"] = anchors
    for detail, key in zip(oral["pairwise"]["anchor_details"], anchors):
        detail["ref_key"] = key
    md = _markdown(PAYLOAD["ranking"], None, oral)
    assert "Head-to-Head Duels (`#2 / #3 / #5` Stratified Anchors)" in md


def test_k10_example_and_missing_fields_keep_2_5_8() -> None:
    md = _markdown(PAYLOAD["ranking"], PAYLOAD["pairwise"], PAYLOAD["oral_comparison"])
    assert "Stratified Accepted Anchors (`#2 / #5 / #8`)" in md
    assert "Head-to-Head Duels (`#2 / #5 / #8` Stratified Anchors)" in md

    ranking = {k: v for k, v in PAYLOAD["ranking"].items() if k != "ref_ordered_keys"}
    oral = copy.deepcopy(PAYLOAD["oral_comparison"])
    del oral["pairwise"]["anchor_keys"]
    md_old = _markdown(ranking, PAYLOAD["pairwise"], oral)
    assert "Stratified Accepted Anchors (`#2 / #5 / #8`)" in md_old
    assert "Head-to-Head Duels (`#2 / #5 / #8` Stratified Anchors)" in md_old
