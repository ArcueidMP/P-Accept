"""Acknowledgment headings used by common templates must end the blinded body."""

from __future__ import annotations

import pytest

from p_accept.blind import RawPaper, blind_paper

ACK_BODY = "This work was supported by NSF grant IIS-2045678. We thank the CRFM group for compute."
FILLER = "\n\n".join(f"We study sparse attention on benchmark {i}. " * 6 for i in range(20))


@pytest.mark.parametrize(
    "ack",
    [
        "Acknowledgments and Disclosure of Funding\n" + ACK_BODY,  # NeurIPS \begin{ack}
        "Acknowledgments. " + ACK_BODY,  # run-in \paragraph{Acknowledgments.}
        "Acknowledgements: " + ACK_BODY,
        "Acknowledgments\n" + ACK_BODY,
    ],
)
def test_acknowledgment_section_is_stripped(ack: str) -> None:
    raw = (
        "A Paper Title About Sparse Attention\nJane Q Public\n\nAbstract\nWe propose a method.\n\n"
        "1 Introduction\n" + FILLER + "\n\n6 Conclusion\nWe conclude.\n\n" + ack
        + "\n\nReferences\n[1] A. Author. Some paper. 2020."
    )
    bp = blind_paper(
        RawPaper("p", "A Paper Title About Sparse Attention", raw), "Paper_01", max_body_chars=70000, strict=True
    )
    assert "We conclude." in bp.blind_text
    assert "NSF grant" not in bp.blind_text
    assert "CRFM" not in bp.blind_text
