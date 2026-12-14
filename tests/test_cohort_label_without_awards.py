"""Stage 2 cohort label for an Oral + Spotlight cohort with no award papers."""

from __future__ import annotations

from p_accept.oral import cohort_tier_summary


def test_oral_and_spotlight_without_awards_omits_best_paper() -> None:
    assert cohort_tier_summary(["oral"] * 6 + ["spotlight"] * 4) == (
        "oral_and_spotlight",
        "Oral & Spotlight",
        "口头报告与 Spotlight",
    )


def test_award_oral_and_spotlight_label_unchanged() -> None:
    assert cohort_tier_summary(["award", "oral", "spotlight"]) == (
        "oral_and_spotlight",
        "Best Paper, Oral & Spotlight",
        "最佳论文与高分录用",
    )
