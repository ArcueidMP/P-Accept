"""A Markdown candidate takes its title from the first heading, so blinding can scrub it."""

from __future__ import annotations

from p_accept.blind import blind_paper
from p_accept.cli import _load_candidate

TITLE = "Consistency Distillation for Few-Step Diffusion Sampling"


def test_markdown_candidate_title_from_heading(tmp_path) -> None:
    path = tmp_path / "draft.md"
    path.write_text(
        f"# {TITLE}\n\nAbstract. We present {TITLE}, a two-step sampler for diffusion models.\n\n"
        f"## 1 Introduction\n\n{TITLE} distills a pretrained diffusion teacher into a consistency student. "
        + "We evaluate on ImageNet 64x64 and text-to-image generation. " * 20,
        encoding="utf-8",
    )
    cand = _load_candidate(path)
    assert cand.title == TITLE
    blind = blind_paper(cand, "Paper_01", max_body_chars=70000, include_title=False, strict=True)
    assert TITLE not in blind.blind_text
