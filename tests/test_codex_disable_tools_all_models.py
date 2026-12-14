"""Codex CLI adapter disables tools for every model, not only gpt-6.3-astra."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from p_accept.evaluators import cli_adapters
from p_accept.evaluators.cli_adapters import CodexCLIOfflineEvaluator


@pytest.mark.parametrize("model", ["gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.3-astra"])
def test_codex_adapter_disables_tools_for_every_model(monkeypatch, model):
    seen = []

    def fake_run(cmd, **kw):
        seen.append(list(cmd))
        Path(cmd[cmd.index("-o") + 1]).write_text('{"ok": 1}', encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cli_adapters.subprocess, "run", fake_run)
    CodexCLIOfflineEvaluator(model=model).complete_json("s", "u")

    cmd = seen[0]
    disabled = [cmd[i + 1] for i, arg in enumerate(cmd) if arg == "--disable"]
    assert disabled == ["apps", "plugins", "shell_tool", "unified_exec", "multi_agent"]
    assert cmd[-1] == "-"
