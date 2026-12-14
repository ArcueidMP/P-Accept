"""The declared PyMuPDF floor must provide every Page API the code calls."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pymupdf_floor_supports_final_filter() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'"pymupdf>=([0-9.]+)"', pyproject)
    assert match is not None
    floor = tuple(int(part) for part in match.group(1).split("."))
    # blind.py calls Page.cluster_drawings(final_filter=...), added in PyMuPDF 1.26.0.
    assert floor >= (1, 26, 0)
