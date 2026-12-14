"""Chinese PDF badges for Stage 2 award peers keep the award type from the preset catalog."""

from __future__ import annotations

import pytest

from p_accept import pdf_report


@pytest.mark.parametrize(
    ("award_name", "badge"),
    [
        ("Best Paper", "最佳论文"),
        ("Best Paper Nominee", "最佳论文提名"),
        ("Best Paper Nomination", "最佳论文提名"),
        ("Outstanding Paper", "杰出论文"),
        ("Honorable Mention", "荣誉提名"),
        ("Best Paper Honorable Mention", "荣誉提名"),
        ("Best Paper Runner-Up", "荣誉提名"),
        ("Distinguished Artifact Award", "Distinguished Artifact Award"),
        ("Best Student Paper", "Best Student Paper"),
    ],
)
def test_zh_award_badge_name(award_name: str, badge: str) -> None:
    assert pdf_report._zh_award_name(award_name) == badge
