"""Plot measured dry masses at repeated reported discharge, without jitter."""

import argparse
from pathlib import Path
import matplotlib.pyplot as plt
from flume import load_runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parents[2] / "draft/figures/planar/qm4zoo_inverse.png"
    parser.add_argument("--output", type=Path, default=default, help="Destination image")
    output = parser.parse_args().output
    runs = load_runs()[0]
    ink, teal, rust = "#193857", "#007978", "#B74D23"
    plt.rcParams.update(
        {
            "font.size": 11,
            "text.color": ink,
            "axes.labelcolor": ink,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4), width_ratios=(1.25, 1), layout="constrained")
    for ax in (a, b):
        ax.set_axisbelow(True)
        ax.tick_params(colors=ink, length=0, pad=7)
        for spine in ax.spines.values():
            spine.set_color("#b4c5cf")
    a.set_title("A    All 24 runs", loc="left", weight="bold")
    a.set(
        xlabel="Mean clip discharge (L/s)",
        ylabel="Reported dry mass (kg)",
        xlim=(1.13, 2.36),
        ylim=(0, 115),
        xticks=[1.2, 1.4, 1.6, 1.8, 2, 2.2],
    )
    a.grid(axis="y", color="#e1eaef")
    a.axvspan(1.17, 1.23, color="#fbece2")
    selected = []
    for r in runs:
        focus = round(r.q_l_s, 8) == 1.2
        a.scatter(
            r.q_l_s,
            r.report_mass_kg,
            s=46,
            c=rust if focus else teal,
            edgecolors="white",
            linewidth=0.65,
        )
        if focus:
            selected.append(r)
    a.annotate(
        "10 runs at 1.20 L/s",
        xy=(1.2, 52),
        xytext=(1.32, 72),
        color=rust,
        arrowprops={"arrowstyle": "->", "color": rust},
    )
    b.set_title("B    The 10 runs at 1.20 L/s", loc="left", weight="bold")
    b.set(xlabel="Reported dry mass (kg)", xlim=(0, 60), xticks=range(0, 51, 10))
    b.grid(axis="x", color="#e1eaef")
    for r in sorted(selected, key=lambda x: x.report_mass_kg):
        m = r.report_mass_kg
        b.barh(r.key.replace("_SF_", " / ").replace("_", " "), m, height=0.6, color=rust)
        b.text(m + 1, b.patches[-1].get_y() + 0.3, f"{m:.2f}", va="center", fontsize=10)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    main()
