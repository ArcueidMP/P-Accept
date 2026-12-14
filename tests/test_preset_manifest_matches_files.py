"""data/presets/manifest.json must describe the shipped catalog files."""

from __future__ import annotations

import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

PRESETS = Path(__file__).resolve().parents[1] / "data" / "presets"


def test_manifest_hash_size_and_tiers_match_files() -> None:
    manifest = json.loads((PRESETS / "manifest.json").read_text(encoding="utf-8"))
    stale = []
    for entry in manifest["presets"]:
        payload = (PRESETS / entry["filename"]).read_bytes()
        tiers = Counter(paper["tier"] for paper in json.loads(gzip.decompress(payload)))
        if (entry["sha256"], entry["size_bytes"], entry["tiers"]) != (
            hashlib.sha256(payload).hexdigest(), len(payload), dict(tiers)
        ):
            stale.append(entry["key"])
    assert stale == []
