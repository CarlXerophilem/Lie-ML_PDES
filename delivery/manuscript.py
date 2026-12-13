"""Resolve the compact dissertation and its plot inputs in either checkout layout."""

from pathlib import Path

DRAFT = Path(__file__).resolve().parents[1] / "draft"


def compact_source(draft=DRAFT):
    """Prefer the canonical source. Accept only the named submission as a fallback."""
    canonical = draft / "dissertation_wku_compact.tex"
    if canonical.is_file():
        return canonical
    submission = draft / (
        "Parameter-Dependent-Lie-Symmetries-and-Semi-Analytical-Solutions-of-NN-PDEs_"
        "Yihong_Xiao_1308225.tex"
    )
    if submission.is_file():
        return submission
    raise FileNotFoundError(f"Missing compact dissertation source in {draft}")


def plot_data(name, draft=DRAFT):
    """Use the table cited by the manuscript, even when an older copy is present."""
    source = compact_source(draft)
    relative = f"figures/planar/submission/{name}"
    if "{" + relative + "}" in source.read_text(encoding="utf-8"):
        return draft / relative
    return draft / "figures/planar" / name


if __name__ == "__main__":
    print(compact_source().stem)
