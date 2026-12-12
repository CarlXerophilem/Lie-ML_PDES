"""Rebuild the follow-up figure after the inlet and surface replays."""

import json
import argparse
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parents[2] / "draft/figures/planar/measured_followup.png"
    parser.add_argument("--output", type=Path, default=default, help="Destination image")
    output = parser.parse_args().output
    root = Path(__file__).resolve().parents[2]
    logs = root / "delivery/logs/future_work"
    inlet = json.loads((logs / "inlet.json").read_text())["upstream"]
    maps = json.loads((logs / "surface.json").read_text())["per_map"]
    cache = root / "build/future-dambreak/O2"
    ink, blue, rust = "#193857", "#007978", "#B74D23"
    plt.rcParams.update(
        {
            "font.size": 11,
            "text.color": ink,
            "axes.labelcolor": ink,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.2), layout="constrained")
    with h5py.File(cache / "offset.h5") as f:
        x, y, valid = (f[k][:] for k in ("gX", "gY", "mask"))

    def field(name, key):
        with h5py.File(cache / (name + ".h5")) as f:
            return np.where(valid, f[key + "[mm]"][:], np.nan)

    wse = field("surface2", "wse")
    delta = field("sand3", "Dsand3") - field("sand2", "Dsand2")
    for ax, a, title, limit in zip(
        axes[0],
        [wse, delta],
        ["A   Prior water surface  /  O2, event 2", "B   Bed change  /  O2, event 3"],
        [45, 15],
    ):
        ax.set_title(title, loc="left", weight="bold")
        im = ax.pcolormesh(x, y, a, vmin=-limit, vmax=limit, cmap="RdBu", shading="nearest")
        ax.set(
            aspect="equal", xlabel="Along flume (mm)", ylabel="Across flume (mm)", facecolor="#e3e8ec"
        )
        fig.colorbar(
            im,
            ax=ax,
            orientation="horizontal",
            shrink=0.76,
            pad=0.04,
            extend="both",
            label="Elevation (mm)" if a is wse else "Bed increment (mm)",
        )

    ax, bx = axes[1]
    ax.set_title("C   Outlet mass  /  held-out configurations", loc="left", weight="bold")
    for j, method in enumerate(["clip", "meter_feed", "meter", "command", "flood_class"]):
        value = inlet[method]["log_rmse"]
        ax.barh(j, value, height=0.52, color=blue if method == "meter" else ink)
        ax.text(value + 0.012, j, f"{value:.4f}", va="center")
    ax.set_yticks(
        range(5), ["Video clips", "Meter + feed", "Flow meter", "Pump setting", "Flood class"]
    )
    ax.set(xlim=(0, 0.72), xlabel="Log-RMSE across 24 runs  (lower is better)")
    ax.invert_yaxis()
    bx.set_title("D   Change in error with prior surface", loc="left", weight="bold")
    rows = sorted(maps, key=lambda r: (r["case"], r["target_event"]))
    diff = [
        r["scores"]["ridge_with_prior_surface"]["rmse_mm"] - r["scores"]["ridge"]["rmse_mm"]
        for r in rows
    ]
    bx.barh(range(len(diff)), diff, color=[blue if t < 0 else rust for t in diff])
    bx.axvline(0, lw=0.8, color=ink)
    bx.set_yticks(range(len(diff)), [f"{r['case']} / {r['target_event']}" for r in rows], fontsize=9)
    bx.set(xlabel="Change in bed-map RMSE (mm)  /  negative improves", ylabel="Case / target event")
    bx.invert_yaxis()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    main()
