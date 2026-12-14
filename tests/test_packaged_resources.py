"""Non-editable installs must find the shipped data without a checkout."""

from pathlib import Path

from p_accept import resources


def _layout(tmp_path: Path, monkeypatch) -> tuple[Path, Path]:
    package_dir = tmp_path / "site-packages" / "p_accept"
    repo_root = tmp_path / "checkout"
    package_dir.mkdir(parents=True)
    repo_root.mkdir()
    monkeypatch.setattr(resources, "_PACKAGE_DIR", package_dir)
    monkeypatch.setattr(resources, "_REPO_ROOT", repo_root)
    return package_dir, repo_root


def test_bundled_copy_wins_over_checkout(tmp_path, monkeypatch):
    package_dir, repo_root = _layout(tmp_path, monkeypatch)
    bundled = package_dir / "_bundled" / "configs" / "venues.yaml"
    bundled.parent.mkdir(parents=True)
    bundled.touch()
    checkout = repo_root / "configs" / "venues.yaml"
    checkout.parent.mkdir(parents=True)
    checkout.touch()

    assert resources.bundled_path("configs", "venues.yaml") == bundled


def test_checkout_layout_used_for_editable_installs(tmp_path, monkeypatch):
    _package_dir, repo_root = _layout(tmp_path, monkeypatch)
    checkout = repo_root / "data" / "presets"
    checkout.mkdir(parents=True)

    assert resources.bundled_path("data", "presets") == checkout


def test_missing_data_points_at_bundled_location(tmp_path, monkeypatch):
    package_dir, _repo_root = _layout(tmp_path, monkeypatch)

    expected = package_dir / "_bundled" / ".agents" / "skills" / "p-accept"
    assert resources.bundled_path(".agents", "skills", "p-accept") == expected


def test_shipped_data_resolves_in_this_checkout():
    # The defaults the CLI reads at import time must exist in a checkout;
    # in a wheel the same paths resolve under p_accept/_bundled/.
    assert resources.bundled_path("configs", "venues.yaml").is_file()
    assert (resources.bundled_path("data", "presets") / "manifest.json").is_file()
    assert (resources.bundled_path(".agents", "skills", "p-accept") / "SKILL.md").is_file()
