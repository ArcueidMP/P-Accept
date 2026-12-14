"""An unparseable model reply that mentions images does not switch vision off."""

from __future__ import annotations

from types import SimpleNamespace

from p_accept.evaluators import openai_compat
from p_accept.evaluators.openai_compat import OpenAICompatOfflineEvaluator


def test_truncated_reply_mentioning_images_keeps_vision(tmp_path, monkeypatch):
    monkeypatch.setattr(openai_compat.time, "sleep", lambda s: None)
    img = tmp_path / "page_m1.jpg"
    img.write_bytes(b"\xff\xd8\xff\xe0jpeg")
    replies = iter(['{"research_area": "Computer vision / image segmentation", "novelty', '{"ok": 1}'])
    seen = []

    def create(**kwargs):
        seen.append(kwargs)
        msg = SimpleNamespace(content=next(replies))
        usage = SimpleNamespace(prompt_tokens=1, completion_tokens=1)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=usage)

    ev = OpenAICompatOfflineEvaluator(model="gpt-4.1", provider="openai", api_key="test-key")
    ev._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    resp = ev.complete_json("sys", "usr", image_paths=[img], retries=2)

    assert resp.parsed == {"ok": 1}
    assert resp.metadata["vision_used"] is True
    assert ev.supports_vision is True
    assert [isinstance(kw["messages"][1]["content"], list) for kw in seen] == [True, True]
