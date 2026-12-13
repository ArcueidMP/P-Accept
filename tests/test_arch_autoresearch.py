"""Offline deterministic unit tests for the architecture autoresearch scaffold."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.arch_autoresearch import (
    ARCH_DOMAINS,
    AutoresearchSession,
    IterationRecord,
    compute_iteration_delta,
    load_arch_venues,
    should_stop_loop,
)


def _make_record(iteration: int, p_accept: float, stage2_score: float | None = None) -> IterationRecord:
    return IterationRecord(
        iteration=iteration,
        hypothesis=f"Hypothesis {iteration}",
        revision_summary=f"Revision {iteration}",
        p_accept=p_accept,
        positioning_tier="Borderline Accept" if p_accept >= 0.45 else "Borderline Reject",
        weakest_aspect="experiments",
        stage2_score=stage2_score,
        notes=f"note-{iteration}",
    )


def test_load_arch_venues_filtering_and_year_fallback() -> None:
    arch_only = load_arch_venues(include_eda=False)
    assert {"ISCA", "MICRO", "HPCA", "ASPLOS"} <= set(arch_only.keys())
    assert "ICLR" not in arch_only
    assert "DAC" not in arch_only
    assert all(spec.domain == "computer_architecture" for spec in arch_only.values())

    with_eda = load_arch_venues(include_eda=True)
    assert {"ISCA", "MICRO", "HPCA", "ASPLOS", "DAC", "ICCAD", "DATE", "ASP-DAC"} <= set(with_eda.keys())
    assert all(spec.domain in ARCH_DOMAINS for spec in with_eda.values())

    isca = with_eda["ISCA"]
    assert isca.accept_rate_for_year(2026) == pytest.approx(0.189)
    assert isca.accept_rate_for_year(2099) == pytest.approx(isca.default_accept_rate)


def test_session_recording_delta_and_json_roundtrip(tmp_path: Path) -> None:
    session = AutoresearchSession(
        session_id="arch-demo-01",
        venue="MICRO",
        target_year=2026,
        topic="3D-stacked HBM PIM microarchitecture",
        target_p_accept=0.70,
        max_iterations=5,
        patience=2,
        min_delta=0.02,
    )
    assert compute_iteration_delta(session.iterations) is None
    assert session.best_iteration() is None

    session.record_iteration(_make_record(1, 0.34))
    assert compute_iteration_delta(session.iterations) is None

    session.record_iteration(_make_record(2, 0.51, stage2_score=0.42))
    assert compute_iteration_delta(session.iterations) == pytest.approx(0.17)

    session.record_iteration(_make_record(3, 0.48))
    assert compute_iteration_delta(session.iterations) == pytest.approx(-0.03)
    best = session.best_iteration()
    assert best is not None
    assert best.iteration == 2
    assert best.p_accept == pytest.approx(0.51)

    saved_path = session.save_json(tmp_path / "nested" / "session.json")
    loaded = AutoresearchSession.load_json(saved_path)
    assert loaded == session


def test_should_stop_loop_all_conditions() -> None:
    base = AutoresearchSession(
        session_id="stop-check",
        venue="ISCA",
        target_year=2026,
        topic="Cycle-accurate systolic array",
        target_p_accept=0.65,
        max_iterations=4,
        patience=2,
        min_delta=0.02,
    )
    assert should_stop_loop(base) == (False, "no_iterations_yet")

    base.record_iteration(_make_record(1, 0.30))
    assert should_stop_loop(base) == (False, "continue")

    base.record_iteration(_make_record(2, 0.32))
    assert should_stop_loop(base) == (False, "continue")

    # Target reached overrides other checks.
    target_session = AutoresearchSession.from_dict(base.to_dict())
    target_session.record_iteration(_make_record(3, 0.65))
    assert should_stop_loop(target_session) == (True, "target_p_accept_reached")

    # Patience exhausted when 2 consecutive iterations fail to beat running_best by min_delta.
    patience_session = AutoresearchSession.from_dict(base.to_dict())
    patience_session.record_iteration(_make_record(3, 0.33))  # +0.01 < 0.02 (stale=1)
    assert should_stop_loop(patience_session) == (False, "continue")
    patience_session.max_iterations = 6
    patience_session.record_iteration(_make_record(4, 0.335))  # +0.015 < 0.02 (stale=2)
    assert should_stop_loop(patience_session) == (True, "patience_exhausted")

    # Max iterations reached before patience exhaustion.
    max_iter_session = AutoresearchSession.from_dict(base.to_dict())
    max_iter_session.record_iteration(_make_record(3, 0.40))
    max_iter_session.record_iteration(_make_record(4, 0.50))
    assert should_stop_loop(max_iter_session) == (True, "max_iterations_reached")


def test_validation_errors() -> None:
    with pytest.raises(ValueError, match="iteration must be >= 1"):
        _make_record(0, 0.5)

    with pytest.raises(ValueError, match="p_accept must be in"):
        _make_record(1, 1.05)

    with pytest.raises(ValueError, match="stage2_score must be in"):
        _make_record(1, 0.5, stage2_score=-0.01)

    with pytest.raises(ValueError, match="target_p_accept must be in"):
        AutoresearchSession(
            session_id="bad",
            venue="HPCA",
            target_year=2026,
            topic="Bad target",
            target_p_accept=1.2,
        )

    session = AutoresearchSession(
        session_id="seq-check",
        venue="ASPLOS",
        target_year=2026,
        topic="Sequential check",
    )
    session.record_iteration(_make_record(1, 0.4))
    with pytest.raises(ValueError, match="Expected sequential iteration 2"):
        session.record_iteration(_make_record(3, 0.5))
