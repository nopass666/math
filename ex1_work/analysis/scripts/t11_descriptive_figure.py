"""Task 11: eight-panel descriptive figure (all 8 acoustic measures).

Violin + box + jittered strip points for each call type, with per-group n on
the x axis.  Structural cells are drawn empty and annotated, never imputed:
  * F02 is structurally absent in flat (0/44) and modulated (0/40);
  * PulseRate is structurally absent in flat (0/44).

Output
    figures/F_descriptive.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

import q1_common as c

UNITS = {
    "Duration": "s",
    "F01": "Hz",
    "F02": "Hz",
    "Fpeak": "Hz",
    "Q25": "Hz",
    "Q50": "Hz",
    "Q75": "Hz",
    "PulseRate": "Hz",
}
STRUCTURAL_NOTE = {
    ("F02", "flat"): "absent\n0/44",
    ("F02", "mod"): "absent\n0/40",
    ("PulseRate", "flat"): "no AM\n0/44",
}


def main() -> int:
    df = c.load_data()
    plt = c.apply_style()
    rng = np.random.default_rng(c.SEED)

    fig, axes = plt.subplots(2, 4, figsize=(12.6, 7.4))
    axes = axes.ravel()

    for pi, (ax, measure) in enumerate(zip(axes, c.MEASURES8)):
        for i, t in enumerate(c.CLASSES):
            sub = df[df["CallType"] == t]
            vals = sub[measure].dropna().to_numpy(dtype=float)
            n = len(vals)
            if n >= 2:
                parts = ax.violinplot(
                    [vals], positions=[i], widths=0.72,
                    showmeans=False, showmedians=False, showextrema=False)
                for body in parts["bodies"]:
                    body.set_facecolor(c.FILLS[t])
                    body.set_edgecolor(c.COLORS[t])
                    body.set_alpha(0.90)
                    body.set_linewidth(0.8)
                bp = ax.boxplot(
                    [vals], positions=[i], widths=0.16, patch_artist=True,
                    showfliers=False, whis=(5, 95),
                    medianprops={"color": c.sci_style.TEXT, "linewidth": 1.2},
                    boxprops={"facecolor": "white",
                              "edgecolor": c.sci_style.TEXT,
                              "linewidth": 0.7},
                    whiskerprops={"color": c.sci_style.TEXT, "linewidth": 0.7},
                    capprops={"color": c.sci_style.TEXT, "linewidth": 0.7})
                for patch in bp["boxes"]:
                    patch.set_zorder(3)
                jitter = rng.uniform(-0.16, 0.16, size=n)
                ax.scatter(i + jitter, vals, s=12, marker=c.MARKERS[t],
                           color=c.COLORS[t], alpha=0.70, linewidths=0.3,
                           edgecolors="white", zorder=4)
            else:
                note = STRUCTURAL_NOTE.get((measure, t), f"n = {n}")
                ax.text(i, 0.5, note, transform=ax.get_xaxis_transform(),
                        ha="center", va="center", fontsize=7.2,
                        color=c.sci_style.MUTED, style="italic")

        counts = [int((df["CallType"] == t).sum()) for t in c.CLASSES]
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels([f"{t}\n({n})" for t, n in zip(c.CLASSES, counts)],
                           fontsize=8)
        ax.set_title(measure, fontsize=10, pad=4)
        ax.set_ylabel(UNITS[measure], fontsize=8.5)
        ax.grid(axis="y", color=c.sci_style.GRID, linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xlim(-0.55, 2.55)
        c.soften(ax)
        c.panel_label(ax, chr(97 + pi), x=-0.14, y=1.015)

    handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=5,
                          color=c.COLORS[t], label=t) for t in c.CLASSES]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.975), fontsize=9)
    fig.suptitle(
        "Eight acoustic measures by call type (N = 108: 44 flat, 40 modulated, "
        "24 two-voice)", y=1.015, fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))

    c.savefig(fig, "F_descriptive.pdf")
    plt.close(fig)
    print("panels: " + ", ".join(c.MEASURES8))
    print("structural cells left empty: F02 flat 0/44, F02 mod 0/40, "
          "PulseRate flat 0/44")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
