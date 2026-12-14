"""The shipped shell scripts must run under macOS's default /bin/bash (3.2)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASH = "/bin/bash"

pytestmark = pytest.mark.skipif(not Path(BASH).exists(), reason="/bin/bash not available")


def test_install_skill_all_installs_every_target(tmp_path: Path) -> None:
    env = {**os.environ, "HOME": str(tmp_path)}
    proc = subprocess.run(
        [BASH, str(ROOT / "scripts" / "install_skill.sh"), "all"],
        env=env, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    for rel in (".codex", ".claude", ".gemini", ".agents"):
        assert (tmp_path / rel / "skills" / "p-accept" / "SKILL.md").is_file()
    assert (tmp_path / ".cursor" / "rules" / "p-accept.mdc").is_file()


def test_install_skill_single_target_and_bad_target(tmp_path: Path) -> None:
    env = {**os.environ, "HOME": str(tmp_path)}
    script = str(ROOT / "scripts" / "install_skill.sh")
    ok = subprocess.run([BASH, script, "claude"], env=env, capture_output=True, text=True)
    assert ok.returncode == 0, ok.stderr
    assert (tmp_path / ".claude" / "skills" / "p-accept" / "SKILL.md").is_file()
    assert not (tmp_path / ".codex").exists()
    bad = subprocess.run([BASH, script, "vim"], env=env, capture_output=True, text=True)
    assert bad.returncode == 1
    assert "Usage:" in bad.stderr


def test_run_p_accept_without_optional_year(tmp_path: Path) -> None:
    # Copy the helper into a tree without .venv so it falls back to the stub p-accept on PATH.
    scripts = tmp_path / ".agents" / "skills" / "p-accept" / "scripts"
    scripts.mkdir(parents=True)
    helper = scripts / "run_p_accept.sh"
    shutil.copy(ROOT / ".agents" / "skills" / "p-accept" / "scripts" / "run_p_accept.sh", helper)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "p-accept"
    stub.write_text('#!/bin/sh\nfor a in "$@"; do echo "$a"; done\n')
    stub.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"}

    no_year = subprocess.run([BASH, str(helper), "cand.pdf", "refs", "ICLR"], env=env, capture_output=True, text=True)
    assert no_year.returncode == 0, no_year.stderr
    assert "--year" not in no_year.stdout.splitlines()

    with_year = subprocess.run(
        [BASH, str(helper), "cand.pdf", "refs", "ICLR", "2026"], env=env, capture_output=True, text=True
    )
    assert with_year.returncode == 0, with_year.stderr
    assert "--year\n2026" in with_year.stdout
