"""A --pairwise-weights path that does not exist stops the run, like a missing --weights path.

Without the check the run skipped the fused Stage C calibrator and reported a Stage B-only
P(Accept) with exit code 0. The bundled default file keeps its silent fallback.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

from p_accept import cli
from p_accept.evaluators.base import BaseOfflineEvaluator, EvalResponse


def _make_pdf(path: Path, text: str) -> None:
    doc = pymupdf.open()
    for i in range(6):
        doc.new_page().insert_text((72, 72), f"Page {i + 1}\n{text} detail_{i}")
    doc.save(str(path))
    doc.close()


def _make_pool(root: Path) -> tuple[Path, Path]:
    cand = root / "cand.pdf"
    _make_pdf(cand, "Abstract\nCAND_TOK sparse attention kernel latency.\n\n1 Introduction\nCAND_TOK benchmarks.")
    refs = root / "refs"
    refs.mkdir()
    topics = ["kv cache eviction", "fp8 systolic array", "speculative decoding", "mixture of experts routing",
              "flashattention tiling", "int4 quantization", "structured sparsity", "dram prefetching",
              "lora adapter serving", "paged attention"]
    prov = {}
    for i, topic in enumerate(topics):
        tier = "oral" if i < 2 else "poster"
        marker = "ORAL_TOK" if tier == "oral" else "POSTER_TOK"
        _make_pdf(refs / f"peer_{i:02d}.pdf", f"Abstract\n{marker} sparse attention {topic}.\n\n1 Introduction\n{marker} evaluation.")
        prov[f"peer_{i:02d}.pdf"] = {"paper_id": f"peer_{i:02d}", "title": f"Peer {i:02d}: {topic}",
                                     "tier": tier, "provenance": "official_proceedings"}
    (refs / "peer_provenance.json").write_text(json.dumps(prov), encoding="utf-8")
    return cand, refs


class _Scripted(BaseOfflineEvaluator):
    provider, model, supports_vision = "test", "offline", False

    def complete_json(self, system_prompt: str, user_prompt: str, **kwargs) -> EvalResponse:
        if "Forensic Technical Audit" in system_prompt or "Forensic Technical Audit" in user_prompt:
            tag = "CAND_TAG" if "CAND_TOK" in user_prompt else "ORAL_TAG" if "ORAL_TOK" in user_prompt else "POSTER_TAG"
            parsed = {"research_area": f"ML Systems ({tag})", "novelty_and_delta_audit": tag,
                      "methodology_and_soundness_audit": "Rigorous", "full_evaluation_and_visual_audit": "Benchmarks",
                      "writing_and_presentation_audit": "Clear", "fatal_flaw_severity": "none",
                      "fatal_flaw_reason": "None", "champion_strength": "solid", "champion_reason": "Strong",
                      "key_strengths": ["Fast"], "key_weaknesses_and_gaps": ["Minor"]}
        elif "Advocate + Skeptic head-to-head comparison" in user_prompt:
            cand_in_a = "CAND_TOK" in user_prompt.split("[Paper_B]", 1)[0]
            parsed = {"advocate_A": "a", "advocate_B": "b", "skeptic_A": "s", "skeptic_B": "s",
                      "winner": "A" if cand_in_a else "B", "margin_A_minus_B": 1 if cand_in_a else -1,
                      "verdict_reason": "r"}
        else:
            orals, cands, posters = [], [], []
            for aid, body in re.findall(r"### \[(Paper_\d+)\](.*?)(?=### \[Paper_|\Z)", user_prompt, flags=re.S):
                (orals if "ORAL_TAG" in body else cands if "CAND_TAG" in body else posters).append(aid)
            ranked = orals + cands + posters
            parsed = {"ranking": ranked}
            if "OVERALL MERIT" in user_prompt:
                parsed["relative_scores"] = {aid: round(9.0 - 0.4 * i, 2) for i, aid in enumerate(ranked)}
                parsed["brief_rationales"] = {aid: "r" for aid in ranked}
        return EvalResponse(model=self.model, provider=self.provider, raw_text="{}", parsed=parsed)


def _evaluate(tmp_path: Path, monkeypatch, extra: list[str]) -> tuple[int, list[str], Path]:
    cand, refs = _make_pool(tmp_path)
    created: list[str] = []
    monkeypatch.setattr(cli, "suggest_same_field_papers", lambda *args, **kwargs: [])
    monkeypatch.setattr(cli, "create_evaluator", lambda spec: created.append(spec) or _Scripted())
    out = tmp_path / "report.json"
    rc = cli.main(["evaluate", "--candidate", str(cand), "--refs-dir", str(refs), "--venue", "ICLR", "--year", "2026",
                   "--model", "codex:gpt-6.2-sol", "--no-cache", "--no-pdf", "--no-oral", "--workers", "1",
                   "--out", str(out)] + extra)
    return rc, created, out


def test_missing_pairwise_weights_path_stops_before_model_calls(tmp_path, monkeypatch, capsys):
    missing = tmp_path / "calibration_weights_v25_pairwise_sol.jsn"

    rc, created, out = _evaluate(tmp_path, monkeypatch, ["--pairwise-weights", str(missing)])

    assert rc == 1
    assert f"Pairwise calibration weights not found at {missing}" in capsys.readouterr().err
    assert created == []
    assert not out.exists()


def test_missing_default_pairwise_weights_keeps_stage_b_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "DEFAULT_WEIGHTS_PW_JSON", tmp_path / "absent_default_pairwise.json")

    rc, created, out = _evaluate(tmp_path, monkeypatch, [])

    assert rc == 0
    assert created
    assert "p_pairwise" not in json.loads(out.read_text(encoding="utf-8"))["calibration"]
