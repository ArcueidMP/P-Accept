"""Reports explain when the Stage A veto guard caps the positioning tier."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from p_accept.calibration import classify_positioning
from p_accept.pdf_report import build_report_html
from p_accept.report import format_report_markdown


def _payload(severity: str | None, champion: str | None) -> dict:
    payload = json.loads(Path("examples/example_report_ICLR2025_Oral.json").read_text(encoding="utf-8"))
    payload.pop("oral_comparison", None)
    cal = payload["calibration"]
    cal["positioning"] = classify_positioning(
        cal["p_accept"],
        cal["venue_accept_rate"],
        fatal_flaw_severity=severity,
        champion_strength=champion,
        p_single_shot=cal.get("p_single_shot"),
    )
    return payload


def _markdown(payload: dict) -> str:
    return format_report_markdown(
        "Draft",
        payload["venue"],
        SimpleNamespace(**payload["ranking"]),
        payload["calibration"],
        payload["dossier"],
    )


def _takeaway(md: str) -> str:
    return next(line for line in md.splitlines() if line.startswith("> **Takeaway:**"))


@pytest.mark.parametrize(
    ("severity", "champion", "label", "en_reason", "zh_label", "zh_reason"),
    [
        ("fatal", "solid", "Borderline Accept", "a fatal flaw", "边缘录用", "致命缺陷"),
        ("major", "weak", "Accept", "a major flaw with a weak or no champion case", "建议录用", "较大风险"),
    ],
)
def test_veto_cap_is_explained(severity, champion, label, en_reason, zh_label, zh_reason) -> None:
    payload = _payload(severity, champion)
    pos = payload["calibration"]["positioning"]
    assert pos["veto_capped"] is True and pos["label"] == label

    note = f"capped at {label} because Stage A flagged {en_reason}"
    assert note in _takeaway(_markdown(payload))
    assert note in build_report_html(payload, lang="en")

    html_zh = build_report_html(payload, lang="zh")
    assert "Stage A" in html_zh and zh_reason in html_zh
    assert f"综合定位定档为{zh_label}" in html_zh


def test_no_note_without_veto_cap() -> None:
    payload = _payload("minor", "solid")
    assert payload["calibration"]["positioning"]["veto_capped"] is False

    assert "capped" not in _markdown(payload)
    assert "capped" not in build_report_html(payload, lang="en")
    assert "Stage A）" not in build_report_html(payload, lang="zh")
