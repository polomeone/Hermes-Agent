#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$SKILL_DIR/.venv"

if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -qq && sudo apt-get install -y -qq xvfb python3-venv
fi

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install -q -U pip patchright trafilatura pysocks
"$VENV_DIR/bin/python" -m patchright install --with-deps chromium

if [ ! -f "$SKILL_DIR/vars.yml" ]; then
  cp "$SKILL_DIR/vars.example.yml" "$SKILL_DIR/vars.yml"
fi

echo "web-surf installed successfully."
