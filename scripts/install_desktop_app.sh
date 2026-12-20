#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  PY="$(command -v python3)"
fi

"$PY" -m ragnarok.desktop.app --install-launcher "$@"
echo "Ragnarok AI is now installed as a desktop application."
echo "Launch from your OS app menu or run: $PY -m ragnarok.desktop.app"
