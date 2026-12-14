"""Reports say when the Stage 2 comparison did not run for an Accept / Strong Accept draft."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from p_accept.pdf_report import build_report_html
from p_accept.report import format_report_markdown, oral_summary


def _payload(oral: dict | None) -> dict:
    payload = json.loads(Path("examples/example_report_ICLR2025_Oral.json").read_text(encoding="utf-8"))
    if oral is not None:
        payload["oral_comparison"] = oral
    return payload


def _markdown(payload: dict) -> str:
    return format_report_markdown(
        "Draft",
        payload["venue"],
        SimpleNamespace(**payload["ranking"]),
        payload["calibration"],
        payload["dossier"],
        oral_comparison=payload.get("oral_comparison"),
    )


def _stage2_rows(md: str) -> list[str]:
    return [line for line in md.splitlines() if line.startswith("| **Stage 2 Top-Tier Standing**")]


def _card_summary(html_str: str) -> str:
    return re.search(r'<p class="card-summary">(.*?)</p>', html_str, flags=re.S).group(1)


@pytest.mark.parametrize(
    "oral",
    [
        {"status": "unavailable", "n_valid": 0, "required_k": 10},
        {"status": "failed", "error_type": "RuntimeError"},
        {"status": "disabled"},
    ],
)
def test_stage2_status_message_is_shown(oral: dict) -> None:
    payload = _payload(oral)
    assert payload["calibration"]["positioning"]["label"] == "Strong Accept"
    msg_en = oral_summary(oral, lang="en")
    msg_zh = oral_summary(oral, lang="zh")
    assert msg_en and msg_zh

    rows = _stage2_rows(_markdown(payload))
    assert len(rows) == 1 and msg_en in rows[0]
    assert msg_en in _card_summary(build_report_html(payload, lang="en"))
    assert msg_zh in _card_summary(build_report_html(payload, lang="zh"))


def test_scored_stage2_row_unchanged() -> None:
    payload = _payload(None)
    assert payload["oral_comparison"]["status"] == "scored"
    rows = _stage2_rows(_markdown(payload))
    assert len(rows) == 1
    assert rows[0].startswith(f"| **Stage 2 Top-Tier Standing** | **{oral_summary(payload['oral_comparison'])}** |")
    assert "Stage 1 result unchanged" not in _card_summary(build_report_html(payload, lang="en"))


def test_below_threshold_shows_nothing_new() -> None:
    payload = _payload({"status": "below_threshold"})
    assert _stage2_rows(_markdown(payload)) == []
    no_s2 = _payload(None)
    no_s2.pop("oral_comparison")
    for lang in ("en", "zh"):
        assert _card_summary(build_report_html(payload, lang=lang)) == _card_summary(build_report_html(no_s2, lang=lang))
