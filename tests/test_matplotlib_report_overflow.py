"""The Matplotlib PDF fallback keeps all of Part II on the page."""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf
import pytest

from p_accept.pdf_report import render_report_pdf


@pytest.mark.parametrize(
    "example",
    ["example_report_CLM_ICLR2027.json", "example_report_RPU_vs_ISCA2025.json"],
)
def test_matplotlib_fallback_keeps_rejection_risk_on_page(tmp_path, example) -> None:
    payload = json.loads((Path("examples") / example).read_text(encoding="utf-8"))
    out_pdf = tmp_path / "report_mpl.pdf"
    assert render_report_pdf(payload, out_pdf, engine="matplotlib", lang="en") == "matplotlib"

    doc = pymupdf.open(str(out_pdf))
    text = " ".join(" ".join(page.get_text().split()) for page in doc)
    tail = " ".join(str(payload["dossier"]["fatal_flaw_reason"]).split()[-6:])
    assert tail in text

    for page in doc:
        for block in page.get_text("dict")["blocks"]:
            assert pymupdf.Rect(block["bbox"]) in page.rect, block["bbox"]
    doc.close()
