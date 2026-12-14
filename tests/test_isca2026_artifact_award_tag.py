"""Architecture preset award tags must agree with data/architecture_best_papers.json."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE = json.loads((REPO_ROOT / "data" / "architecture_best_papers.json").read_text(encoding="utf-8"))["venues"]
NOMINEE = re.compile(r"Nominee|Honorable Mention")


def test_architecture_preset_awards_match_reference() -> None:
    checked = 0
    for key, venue in REFERENCE.items():
        path = REPO_ROOT / "data" / "presets" / f"{key.lower()}.json.gz"
        if not path.exists():
            continue
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            records = {r["id"]: r for r in json.load(stream)}
        listed = {
            f"{venue['conference']}{venue['year']}_{paper['id'].rsplit('-', 1)[-1]}": paper["award"]
            for paper in venue["award_papers"]
        }
        for paper_id, award in listed.items():
            record = records[paper_id]
            assert record["tier"] == "award", paper_id
            if award == "best_paper":
                assert record.get("award_name") == "Best Paper", paper_id
            else:
                assert "Honorable Mention" in record.get("award_name", ""), paper_id
        # Award-tier papers the reference does not list must be Best Paper nominees or honorable mentions.
        for paper_id, record in records.items():
            if record.get("tier") == "award" and paper_id not in listed:
                assert NOMINEE.search(record.get("award_name", "")), (paper_id, record.get("award_name"))
        checked += 1
    assert checked >= 7
