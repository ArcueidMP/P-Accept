"""Claude CLI adapter ignores MCP servers from the user's and project's configs."""

from __future__ import annotations

import json
from types import SimpleNamespace

from p_accept.evaluators import cli_adapters
from p_accept.evaluators.cli_adapters import ClaudeCLIOfflineEvaluator


def test_claude_adapter_passes_strict_mcp_config(monkeypatch):
    seen = []

    def fake_run(cmd, **kw):
        seen.append(list(cmd))
        return SimpleNamespace(returncode=0, stdout=json.dumps({"result": '{"ok": 1}'}), stderr="")

    monkeypatch.setattr(cli_adapters.subprocess, "run", fake_run)
    resp = ClaudeCLIOfflineEvaluator(model="opus").complete_json("s", "u")

    cmd = seen[0]
    assert resp.parsed == {"ok": 1}
    assert "--strict-mcp-config" in cmd
    assert "--mcp-config" not in cmd
    assert cmd[cmd.index("--tools") + 1] == ""
