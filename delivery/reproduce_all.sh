#!/usr/bin/env bash
# Current dissertation symbolic reproduction only. Never replaces tracked receipts.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
out="${1:-build/reproduction}"
PY="${PYTHON:-python3}"
if ! "$PY" -c "import sympy" >/dev/null 2>&1 && command -v python >/dev/null 2>&1; then
    PY=python
fi
exec "$PY" delivery/reproduce.py symbolic --output-dir "$out"
