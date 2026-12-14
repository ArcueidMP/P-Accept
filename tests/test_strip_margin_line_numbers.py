"""Submission margin line numbers are dropped from blind text and masked in page montages.

Equation and table numbers inside the body text column must stay.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pymupdf
import pytest
from PIL import Image

from p_accept.blind import extract_pdf_text_geometry_clean, render_blind_page_montages

PAGE_W, PAGE_H = 612, 792
# Margin band (pt) that holds the line numbers of each layout and must render blank.
BANDS = {"ruler_left": (40, 104), "baseline_left": (40, 104), "ruler_right": (512, 572)}


def _build_pdf(path: Path, layout: str | None) -> list[str]:
    """Two letter pages, body column from x = 108 pt. Page 1 holds a numbered equation and a table."""
    doc = pymupdf.open()
    numbers: list[str] = []
    for p in range(2):
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        for i, y in enumerate(range(100, 700, 12)):
            if p == 1 and y == 400:
                page.insert_text((250, y), "x = a + b", fontsize=10)
                page.insert_text((490, y), "(3)", fontsize=10)
            elif p == 1 and y == 424:
                for x, cell in ((108, "Layers"), (280, "Heads"), (460, "Tokens")):
                    page.insert_text((x, y), cell, fontsize=10)
            elif p == 1 and y == 436:
                for x, cell in ((108, "12"), (280, "256"), (460, "1024")):
                    page.insert_text((x, y), cell, fontsize=10)
            else:
                page.insert_text((108, y), f"Sparse routing keeps memory traffic low on page {p} line {i}.", fontsize=10)
            if layout == "baseline_left":  # LaTeX lineno style: number on the body line's baseline
                numbers.append(f"{len(numbers) + 1:03d}")
                page.insert_text((86, y), numbers[-1], fontsize=7)
        if layout in ("ruler_left", "ruler_right"):  # ruler style: a separate column of numbers
            x = 88 if layout == "ruler_left" else 520
            for y in range(96, 700, 12):
                numbers.append(f"{len(numbers) + 1:03d}")
                page.insert_text((x, y), numbers[-1], fontsize=6)
    doc.save(path)
    doc.close()
    return numbers


@pytest.mark.parametrize("layout", ["ruler_left", "baseline_left", "ruler_right"])
def test_margin_line_numbers_are_dropped_from_text(tmp_path: Path, layout: str) -> None:
    numbers = _build_pdf(tmp_path / "draft.pdf", layout)
    text, _, _ = extract_pdf_text_geometry_clean(tmp_path / "draft.pdf")
    lines = {ln.strip() for ln in text.splitlines()}
    assert len(numbers) >= 100
    assert not lines & set(numbers)


@pytest.mark.parametrize("layout", [None, "ruler_left", "baseline_left", "ruler_right"])
def test_equation_and_table_numbers_in_body_column_are_kept(tmp_path: Path, layout: str | None) -> None:
    _build_pdf(tmp_path / "draft.pdf", layout)
    text, _, _ = extract_pdf_text_geometry_clean(tmp_path / "draft.pdf")
    lines = {ln.strip() for ln in text.splitlines()}
    assert "(3)" in lines
    assert {"12", "256", "1024"} <= lines


@pytest.mark.parametrize("layout", ["ruler_left", "baseline_left", "ruler_right"])
def test_margin_line_numbers_are_masked_in_montages(tmp_path: Path, layout: str) -> None:
    _build_pdf(tmp_path / "draft.pdf", layout)
    montages = render_blind_page_montages(tmp_path / "draft.pdf", tmp_path / "montages", max_montages=1)
    arr = np.asarray(Image.open(montages[0]).convert("L"))
    h, w = arr.shape  # one tile: page 1 scaled to the full montage
    x0, x1 = BANDS[layout]
    band = arr[int(0.10 * h) : int(0.90 * h), int(x0 / PAGE_W * w) : int(x1 / PAGE_W * w)]
    assert int((band < 128).sum()) == 0
    # The table numbers inside the body column still render.
    assert int((arr[:, int(108 / PAGE_W * w) : int(500 / PAGE_W * w)] < 128).sum()) > 0
