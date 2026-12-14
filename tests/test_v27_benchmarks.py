"""Offline regressions for published v2.7 predictions and plot inputs."""

from __future__ import annotations

import json
import shutil

import pymupdf
import pytest
from sklearn.metrics import auc

from experiments import build_hero_charts
from experiments import fit_v27_calibrators as benchmark
from experiments import plot_paper_figures as plots
from p_accept.calibration import PriorAdjustedCalibrator, predict_fused_with_ci
from p_accept.cli import (
    DEFAULT_WEIGHTS_PW_JSON,
    DEFAULT_WEIGHTS_V2_JSON,
    lookup_venue_params,
)


def test_check_replays_published_results_without_writing(monkeypatch):
    def forbid_write(*args, **kwargs):
        pytest.fail("Read-only checks must not write weights or results")

    monkeypatch.setattr(PriorAdjustedCalibrator, "save", forbid_write)
    monkeypatch.setattr(benchmark, "write_json", forbid_write)
    assert benchmark.main(["--check", "--quick"]) == 0


def test_check_reports_stale_paper_summary_and_chart_data(tmp_path, monkeypatch, capsys):
    out = shutil.copytree(benchmark.OUT, tmp_path / "v27")
    monkeypatch.setattr(benchmark, "OUT", out)
    model_path = out / "v27_iclr25_clean_N60_codex_gpt-6.2-sol.json"
    data = benchmark.read_json(model_path)
    paper = data["rows"][0]
    paper["p_oracle_venue"] += 0.01
    benchmark.write_json(model_path, data)
    summary_path = out / "v27_benchmark_summary.json"
    summary = benchmark.read_json(summary_path)
    summary["iclr2023_oof"]["fused"]["roc_auc"] += 0.01
    summary["architecture_zero_shot"]["all"]["sol"]["roc_auc"] += 0.01
    benchmark.write_json(summary_path, summary)
    before = {path: path.read_bytes() for path in out.iterdir()}

    assert benchmark.main(["--check", "--quick"]) == 1
    errors = capsys.readouterr().err
    assert f"rows[{paper['paper_id']}].p_oracle_venue" in errors
    assert "iclr2023_oof.fused.roc_auc" in errors
    assert "architecture_zero_shot.all.sol.roc_auc" in errors
    assert before == {path: path.read_bytes() for path in out.iterdir()}


def test_only_quick_check_skips_bootstrap_limits():
    saved = {"roc_auc": 0.8, "roc_auc_ci95": [0.7, 0.9]}
    replay = {"roc_auc": 0.8 + 1e-12, "roc_auc_ci95": [0.7, 0.95]}
    assert not list(benchmark.differences(saved, replay, "metrics", quick=True))
    assert "roc_auc_ci95[1]" in next(benchmark.differences(saved, replay, "metrics"))


def test_quick_cannot_publish_incomplete_intervals():
    with pytest.raises(SystemExit, match="2"):
        benchmark.main(["--quick"])


@pytest.mark.parametrize("model", ["sol", "astra"])
def test_clean_predictions_match_cli_point_estimates(model):
    lw = PriorAdjustedCalibrator.load(DEFAULT_WEIGHTS_V2_JSON)
    pw = PriorAdjustedCalibrator.load(DEFAULT_WEIGHTS_PW_JSON)
    rate, noise, reviewers = lookup_venue_params("ICLR", 2025)
    path = benchmark.OUT / f"v27_iclr25_clean_N60_codex_gpt-6.2-{model}.json"
    for row in json.loads(path.read_text(encoding="utf-8"))["rows"]:
        # Same-year peers in this study. Monte Carlo samples only affect intervals.
        result = predict_fused_with_ci(
            lw, pw, benchmark.served_v2(row["features_v2"]), row, venue_accept_rate=rate,
            venue_noise_ratio=noise, venue_n_reviewers=reviewers, recency_logit_offset=0, n_mc=2,
        )
        assert row["p_1shot_venue"] == pytest.approx(result["p_single_shot"], abs=1e-8)
        assert row["p_oracle_venue"] == pytest.approx(result["p_accept"], abs=1e-8)


def test_architecture_charts_reproduce_benchmark_from_cache(monkeypatch):
    """Exercise the actual plot code, including the heights and ROC curves behind the labels."""
    summary = benchmark.read_json(benchmark.OUT / "v27_benchmark_summary.json")["architecture_zero_shot"]
    axes = {}

    def capture(fig, stem):
        axes[stem] = fig.axes[0]
        plots.plt.close(fig)

    monkeypatch.setattr(plots, "save_fig", capture)
    with plots.plt.rc_context():
        plots.main(["--arch-only"])

    bars = axes["paper_fig6_v25_unfiltered_and_arch"].containers
    for series, group in zip(bars, ("all", "post_cutoff_2026"), strict=True):
        assert series.datavalues[-1] == pytest.approx(summary[group]["sol"]["roc_auc"])

    curves = axes["paper_fig7_arch_zeroshot_detail"].lines
    for label, model in (("v2.7 Full Sol", "sol"), ("v2.7 Sol+Astra Ens", "ens")):
        curve = next(line for line in curves if line.get_label().startswith(label))
        assert auc(*curve.get_data()) == pytest.approx(summary["all"][model]["roc_auc"])


def test_published_figures_and_report_match_benchmark():
    """The source charts numbered 6 and 7 appear as Figures 4 and 6 in the PDF."""
    summary = benchmark.read_json(benchmark.OUT / "v27_benchmark_summary.json")
    oof = summary["iclr2023_oof"]
    sol = summary["iclr2025_clean_v1"]["all"]["sol"]["1shot"]
    arch = summary["architecture_zero_shot"]
    pooled = arch["all"]["sol"]["roc_auc"]
    recent = arch["post_cutoff_2026"]["sol"]["roc_auc"]
    ensemble = arch["all"]["ens"]["roc_auc"]

    with pymupdf.open(benchmark.ROOT / "docs" / "P_Accept_Technical_Report.pdf") as doc:
        text = " ".join(" ".join(page.get_text().split()) for page in doc)
    assert f"AUROC {pooled:.3f} and {recent:.3f}" in text
    assert f"AUROC {pooled:.3f} for Sol and {ensemble:.3f}" in text

    # Matplotlib preserves text labels as comments when exporting glyphs as paths.
    def svg(stem):
        path = benchmark.ROOT / "figures" / "paper" / f"paper_{stem}.svg"
        return path.read_text(encoding="utf-8")

    for mode in ("listwise", "fused"):
        score = oof[mode]["roc_auc"]
        assert f"AUC {score:.3f}" in svg("fig3_iclr_calibration")
        assert f"<!-- {score:.3f} -->" in svg("fig5_ablations")
    progression = svg("fig6_v25_unfiltered_and_arch")
    assert f"<!-- {pooled:.3f}" in progression
    assert f"<!-- {recent:.3f} -->" in progression
    roc = svg("fig7_arch_zeroshot_detail")
    assert f"v2.7 Full Sol ({pooled:.3f})" in roc
    assert f"v2.7 Sol+Astra Ens ({ensemble:.3f})" in roc
    for language in ("en", "zh"):
        hero = build_hero_charts.make_html(language)
        assert f"AUC {sol['roc_auc']:.3f}" in hero
        assert f"→ {pooled:.3f}" in hero
