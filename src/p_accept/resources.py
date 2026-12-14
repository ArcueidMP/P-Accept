"""Locate data files that ship with P-Accept.

In a source checkout (including editable installs) the data lives at the
repository root: ``configs/``, ``data/presets/`` and
``.agents/skills/p-accept/``.  Wheels built from that checkout copy the same
trees into ``p_accept/_bundled/`` (see ``setup.py``), because a non-editable
install has no repository around the package.  ``bundled_path`` resolves a
repository-relative path against whichever layout is present.
"""

from __future__ import annotations

from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parent
# src/p_accept/resources.py -> repository root in a checkout.  In an installed
# wheel this points outside the package and simply will not exist.
_REPO_ROOT = _PACKAGE_DIR.parents[1]


def bundled_path(*parts: str) -> Path:
    """Return the path of a shipped data file or directory.

    ``parts`` is relative to the repository root, e.g.
    ``bundled_path("configs", "venues.yaml")``.  The copy bundled inside the
    installed package wins when present; otherwise the checkout layout is
    used.  When neither exists the bundled location is returned so error
    messages point at where the data should have been installed.
    """
    bundled = _PACKAGE_DIR.joinpath("_bundled", *parts)
    if bundled.exists():
        return bundled
    checkout = _REPO_ROOT.joinpath(*parts)
    if checkout.exists():
        return checkout
    return bundled
