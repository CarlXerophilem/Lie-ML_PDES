<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# Historical comparison scripts

This directory retains `verify_klausen.py` and `run_klausen_original.sh` for the independent historical heat/wave comparison against the pinned original LieSolver repository. They require a local, clean upstream checkout and independently generated checkpoints.

Superseded per-model legacy scripts (`bin/legacy/*`, `bin/reproduce_legacy.sh`, and one-off helper scripts) were removed from the working tree on `2026-12-05` to eliminate script duplication; all original files and receipts remain preserved in the pinned Git snapshot ([compact archive index](../.old/CoT.json)).

Run the maintained route instead:

```bash
python -m pip install -e .
lie-reduce --model E1 --subalgebra X1
bash delivery/reproduce_all.sh
```
