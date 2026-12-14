"""The Springer LNCS run-in "Abstract. We ..." heading starts the abstract.

Body text that merely contains "abstract." (mid-line or at the start of a wrapped line)
must never be taken as the heading.
"""

from __future__ import annotations

import pytest

from p_accept.blind import _ABSTRACT_RE, RawPaper, blind_paper

ABSTRACT = (
    "We present a learned sparse routing scheme for long-context attention that reduces "
    "memory traffic by 3.1x on four benchmarks while matching dense accuracy."
)


@pytest.mark.parametrize(
    ("text", "is_heading"),
    [
        (f"Abstract. {ABSTRACT}", True),
        (f"ABSTRACT. {ABSTRACT}", True),
        (f"Abstract.\n{ABSTRACT}", True),
        ("We restate the main claim of the abstract. The router then skips tokens.", False),
        ("The same bound is stated in the\nabstract. The router then skips tokens.", False),
        ("Abstract reasoning tasks are left to future work.", False),
    ],
)
def test_abstract_heading_matches_run_in_form_only(text: str, is_heading: bool) -> None:
    assert (_ABSTRACT_RE.search(text) is not None) is is_heading


@pytest.mark.parametrize("heading", ["Abstract.", "ABSTRACT."])
def test_lncs_run_in_abstract_strips_author_preamble(heading: str) -> None:
    affiliations = [f"{i}Department of Computer Science, Example University {i}, City" for i in range(18)]
    raw_text = "\n".join(
        ["Learned Sparse Routing for Long-Context", "Attention at Scale",
         "Jane Q. Public1, John Smith2, and Wei Zhang3", *affiliations,
         "{jane,john}@cs.example.edu, wei.zhang@example.org",
         f"{heading} {ABSTRACT}",
         "Keywords: sparse attention, long context, routing",
         "1 Introduction"]
        + ["We study sparse attention and report results on long-context benchmarks."] * 40
    )
    raw = RawPaper("SYN-LNCS", "Learned Sparse Routing for Long-Context Attention at Scale", raw_text)
    bp = blind_paper(raw, "Paper_01", strict=False)
    abstract = bp.blind_text.split("## Abstract\n", 1)[1].split("\n\n## Main Body", 1)[0]
    assert abstract.startswith("We present a learned sparse routing scheme")
    for leak in ("Jane Q. Public", "Example University", "@cs.example.edu", "wei.zhang@example.org"):
        assert leak not in bp.blind_text
