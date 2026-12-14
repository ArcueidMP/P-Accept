"""A peer saved twice with different bytes must count once toward K."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from p_accept.blind import RawPaper
from p_accept.protocol import audit_reference_pool

TOPICS = [
    "kv cache eviction compression",
    "fp8 systolic array quantization",
    "speculative decoding draft verification",
    "mixture of experts routing",
    "flashattention tiled softmax kernel",
    "int4 weight quantization calibration",
    "structured sparsity pruning",
    "memory controller prefetching dram",
    "lora adapter serving batching",
]
CANDIDATE = RawPaper("cand", "Candidate", "Sparse attention SRAM compute-in-memory dataflow energy evaluation.")


def _text(topic: str) -> str:
    return " ".join(
        f"Section {s}: transformer inference accelerator latency, we evaluate {topic} on workload {s}."
        for s in range(6)
    )


def _pdf(path: Path, author: str) -> str:
    doc = pymupdf.open()
    for _ in range(6):
        doc.new_page()
    doc.set_metadata({"author": author})
    doc.save(str(path))
    doc.close()
    return str(path)


def test_same_text_under_different_pdf_bytes_counts_once(tmp_path) -> None:
    peers = [
        RawPaper(f"peer_{i}", "", _text(t), source_path=_pdf(tmp_path / f"peer_{i}.pdf", f"author {i}"))
        for i, t in enumerate(TOPICS)
    ]
    peers.append(RawPaper("peer_0_copy", "", _text(TOPICS[0]), source_path=_pdf(tmp_path / "copy.pdf", "Jane Doe")))

    res = audit_reference_pool(CANDIDATE, peers, required_k=10)

    assert [r.paper_id for r in res.valid_refs] == [f"peer_{i}" for i in range(9)]
    assert [d.split()[0] for d in res.rejected_duplicates] == ["peer_0_copy"]
    assert any("Only 9/10" in issue for issue in res.issues)


def test_banner_variant_counts_once_and_first_copy_is_kept() -> None:
    peers = [RawPaper(f"peer_{i}", "", _text(t)) for i, t in enumerate(TOPICS)]
    banner = RawPaper("peer_0_banner", "", "Published as a conference paper at ICLR 2025. " + _text(TOPICS[0]))

    res = audit_reference_pool(CANDIDATE, [*peers, banner], required_k=10)
    assert "peer_0_banner" not in [r.paper_id for r in res.valid_refs]
    assert [d.split()[0] for d in res.rejected_duplicates] == ["peer_0_banner"]

    res = audit_reference_pool(CANDIDATE, [banner, *peers], required_k=10)
    assert [r.paper_id for r in res.valid_refs] == ["peer_0_banner"] + [f"peer_{i}" for i in range(1, 9)]
    assert [d.split()[0] for d in res.rejected_duplicates] == ["peer_0"]
