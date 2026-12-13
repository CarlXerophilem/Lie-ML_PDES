#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
compact_only=false
if [[ "${1:-}" == --compact-only ]]; then
    compact_only=true
    shift
fi
if (( $# > 1 )); then
    printf 'Usage: %s [--compact-only] [output-directory]\n' "$0" >&2
    exit 2
fi
build="$(realpath -m "${1:-$root/build/delivery}")"
mkdir -p "$build/figures" "$build/draft"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1795392000}"
export FORCE_SOURCE_DATE=1
if ! command -v pdflatex >/dev/null 2>&1 && [ -d "$HOME/.local/share/.TinyTeX/bin/x86_64-linux" ]; then
    export PATH="$HOME/.local/share/.TinyTeX/bin/x86_64-linux:$PATH"
fi

PY="${PYTHON:-python3}"
if ! "$PY" -c 'import sys; assert sys.version_info >= (3, 10)' >/dev/null 2>&1; then
    PY=python
fi
"$PY" "$root/delivery/emit_compact_receipt_macros.py" --check
"$PY" "$root/delivery/check_evolution_report.py"

manuscript="$("$PY" "$root/delivery/manuscript.py")"
if [[ ! -d "$root/draft/figures/final-delivery" && "$manuscript" != dissertation_wku_compact ]]; then
    printf 'Submission layout detected. Building the dissertation only.\n'
    compact_only=true
fi

if [[ "$compact_only" == false ]]; then
    cd "$root/draft/figures/final-delivery"
    for name in contribution_workflow ml_workflow; do
        pdflatex -halt-on-error -interaction=nonstopmode -output-directory="$build/figures" "$name.tex" > "$build/figures/$name.txt"
        cp "$build/figures/$name.pdf" "$name.pdf"
    done
fi

cd "$root/draft"
for pass in 1 2 3 4; do
    pdflatex -halt-on-error -interaction=nonstopmode -output-directory="$build/draft" -jobname=dissertation_wku_compact "$manuscript.tex" > "$build/draft/dissertation_wku_compact-$pass.txt"
done
cp "$build/draft/dissertation_wku_compact.pdf" "$manuscript.pdf"

if [[ "$compact_only" == true ]]; then
    cd "$root"
    sha256sum "draft/$manuscript.pdf"
    exit 0
fi

if kpsewhich appendixnumberbeamer.sty >/dev/null 2>&1; then
    for pass in 1 2 3; do
        pdflatex -halt-on-error -interaction=nonstopmode -output-directory="$build/draft" "defense_wku_madrid.tex" > "$build/draft/defense_wku_madrid-$pass.txt"
    done
    cp "$build/draft/defense_wku_madrid.pdf" "defense_wku_madrid.pdf"
else
    printf 'WARNING: appendixnumberbeamer.sty not found; skipping defense_wku_madrid build and retaining committed PDF.\n' >&2
fi

cd "$root"
sha256sum "draft/$manuscript.pdf" draft/defense_wku_madrid.pdf draft/figures/final-delivery/*.pdf
