"""Ollama `deepseek-r1` tags below 671b are DeepSeek-R1-Distill models and hit the capability gate."""

from __future__ import annotations

import pytest

from p_accept.sanity import classify_evaluator_model, validate_model_gate


@pytest.mark.parametrize(
    "spec",
    [
        "ollama:deepseek-r1",
        "ollama:deepseek-r1:latest",
        "ollama:deepseek-r1:32b",
        "ollama:deepseek-r1:70b",
        "ollama:deepseek-r1:8b",
    ],
)
def test_ollama_deepseek_r1_distill_tags_are_blocked(spec: str) -> None:
    info = classify_evaluator_model(spec)
    assert info["tier"] == "weak", spec
    assert info["blocked"] is True, spec
    assert validate_model_gate([spec]), spec


@pytest.mark.parametrize(
    "spec",
    [
        "ollama:deepseek-r1:671b",
        "ollama:deepseek-r1:671b-0528-q4_K_M",
        "deepseek:deepseek-r1",
        "openrouter:deepseek/deepseek-r1",
    ],
)
def test_full_deepseek_r1_stays_frontier(spec: str) -> None:
    info = classify_evaluator_model(spec)
    assert info["tier"] == "frontier", spec
    assert info["blocked"] is False, spec
