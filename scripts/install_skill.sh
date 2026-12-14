#!/usr/bin/env bash
# One-command installer for the P-Accept Agent Skill across Codex, Claude Code, Gemini/Antigravity, and Cursor.
# Usage: ./scripts/install_skill.sh [all|codex|claude|gemini|cursor]

set -euo pipefail

AGENT="${1:-all}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SRC_SKILL="${REPO_ROOT}/.agents/skills/p-accept"

if [[ ! -d "${SRC_SKILL}" ]]; then
  echo "Error: skill directory not found at ${SRC_SKILL}" >&2
  exit 1
fi

install_dir() {
  local label="$1"
  local dest="$2"
  mkdir -p "$(dirname "${dest}")"
  rm -rf "${dest}"
  cp -r "${SRC_SKILL}" "${dest}"
  echo "Installed P-Accept skill for ${label} -> ${dest}"
}

# Bash 3.2 (macOS default) has no `;;&` fall-through, so check each target separately.
case "${AGENT}" in
  all|codex|claude|gemini|cursor) ;;
  *)
    echo "Usage: $0 [all|codex|claude|gemini|cursor]" >&2
    exit 1
    ;;
esac

if [[ "${AGENT}" == all || "${AGENT}" == codex ]]; then
  install_dir "Codex CLI" "${HOME}/.codex/skills/p-accept"
fi
if [[ "${AGENT}" == all || "${AGENT}" == claude ]]; then
  install_dir "Claude Code" "${HOME}/.claude/skills/p-accept"
fi
if [[ "${AGENT}" == all || "${AGENT}" == gemini ]]; then
  install_dir "Gemini CLI / Antigravity" "${HOME}/.gemini/skills/p-accept"
  install_dir "Open Agent Skills (~/.agents)" "${HOME}/.agents/skills/p-accept"
fi
if [[ "${AGENT}" == all || "${AGENT}" == cursor ]]; then
  mkdir -p "${HOME}/.cursor/rules"
  cp "${SRC_SKILL}/SKILL.md" "${HOME}/.cursor/rules/p-accept.mdc"
  echo "Installed P-Accept rule for Cursor -> ${HOME}/.cursor/rules/p-accept.mdc"
fi

echo ""
echo "Ready! Open Codex, Claude Code, Gemini, Antigravity, or Cursor and ask:"
echo '  "Use P-Accept to evaluate my draft paper for ICLR 2026."'
