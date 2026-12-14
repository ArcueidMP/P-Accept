"""Monte Carlo tier-permutation p-values must stay above zero."""

from __future__ import annotations

from p_accept.sanity import compute_peer_alignment


def test_three_tier_perfect_order_has_nonzero_monte_carlo_pvalue() -> None:
    # Three tiers take the Monte Carlo branch; a perfect ordering is never beaten by a shuffle.
    tiers = ["oral"] * 3 + ["spotlight"] * 3 + ["poster"] * 4
    peers = [
        {"paper_id": f"p{i}", "tier": tier, "blind_score": float(10 - i)}
        for i, tier in enumerate(tiers)
    ]
    al = compute_peer_alignment(peers)
    assert al["concordance"] == 1.0
    assert al["p_value_upper"] is not None
    assert 0.0 < al["p_value_upper"] <= 0.001
    assert al["p_value_lower"] == 1.0
