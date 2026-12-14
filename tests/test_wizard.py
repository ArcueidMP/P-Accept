"""`p-accept wizard` should hand reference selection to `evaluate` so peers match the candidate."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from p_accept import cli


def _run_wizard(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> argparse.Namespace:
    replies = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(replies))

    def _no_blind_fetch(*args, **kwargs):
        raise AssertionError("wizard must not fetch peers without the candidate text")

    monkeypatch.setattr(cli, "fetch_venue_references", _no_blind_fetch)
    captured: dict[str, argparse.Namespace] = {}

    def _fake_evaluate(ns: argparse.Namespace) -> int:
        captured["ns"] = ns
        return 0

    monkeypatch.setattr(cli, "cmd_evaluate", _fake_evaluate)
    assert cli.cmd_wizard(argparse.Namespace()) == 0
    return captured["ns"]


def test_wizard_auto_fetch_defers_topic_matched_selection_to_evaluate(monkeypatch, tmp_path: Path) -> None:
    ns = _run_wizard(monkeypatch, [str(tmp_path / "draft.pdf"), "ICLR", "2026", "A", "auto", "", str(tmp_path / "r.pdf")])
    assert ns.refs_dir is None
    assert (ns.venue, ns.year) == ("ICLR", 2026)


def test_wizard_local_folder_is_passed_through(monkeypatch, tmp_path: Path) -> None:
    refs = tmp_path / "my_refs"
    ns = _run_wizard(
        monkeypatch, [str(tmp_path / "draft.pdf"), "ISCA", "2026", "l", str(refs), "auto", "", str(tmp_path / "r.pdf")]
    )
    assert ns.refs_dir == str(refs)
