#!/usr/bin/env bash
# Reproduce the Chapter 2-4 planar ODE, figure macros, and backward discovery benchmarks.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG="$ROOT/delivery/logs/planar_ml"
mkdir -p "$LOG"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="${PYTHON:-python3}"
if ! "$PY" -c "import sympy, torch" >/dev/null 2>&1 && command -v python >/dev/null 2>&1; then
    PY=python
fi
echo "==> planar_ode_experiments (--mode all)"
"$PY" "$ROOT/delivery/planar_ode_experiments.py" --mode all | tee "$LOG/planar_ode_experiments.stdout"

echo "Done. Receipts in $LOG and $ROOT/delivery/logs/data_discovery"