"""EX1 crosswalk figure: F(d), P(d), E(d) = F(d)*P(d) versus distance.

Reads ex1_work/crosswalk/q1_curves.csv (written by build_crosswalk.py) and
writes ex1_work/crosswalk/figures/F_crosswalk.pdf.

Style contract: DejaVu Sans, PDF fonttype 42, log distance axis, fixed colours
flat #1f77b4 / mod #ff7f0e / tv #2ca02c. The prescribed orange-green pair is
not CVD-separable (validated protan dE ~0.7), so identity is also carried by
marker shape, line style and the legend.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "ex1_work" / "crosswalk"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
plt.rcParams["axes.edgecolor"] = "0.35"
plt.rcParams["xtick.color"] = "0.25"
plt.rcParams["ytick.color"] = "0.25"

STYLE = {
    "flat": dict(color="#1f77b4", ls="-", marker="o", label="flat"),
    "mod": dict(color="#ff7f0e", ls="--", marker="s", label="modulated"),
    "tv": dict(color="#2ca02c", ls="-.", marker="^", label="two-voice"),
}
TITLES = {
    "fidelity": "(a) Fidelity  F(d)",
    "p_resp": "(b) Response probability  P(d)",
    "E": "(c) Effectiveness  E(d) = F(d) x P(d)",
}
YLIMS = {"fidelity": (0.0, 1.05), "p_resp": (0.50, 0.86), "E": (0.0, 0.70)}
YLABELS = {"fidelity": "Fidelity (0-1)", "p_resp": "P(response)",
           "E": "E = F x P"}

curves = pd.read_csv(OUT / "q1_curves.csv")

fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.15), sharex=True)
for ax, col in zip(axes, ["fidelity", "p_resp", "E"]):
    for ct in ["flat", "mod", "tv"]:
        sub = curves[curves["call_type"] == ct].sort_values("distance_m")
        ax.plot(sub["distance_m"], sub[col], lw=1.8, ms=5.5, mec="white",
                mew=0.6, **STYLE[ct])
    ax.set_xscale("log")
    ax.set_xlim(3.2, 340)
    ax.set_ylim(*YLIMS[col])
    ax.set_xticks([4, 8, 16, 32, 64, 128, 256])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.minorticks_off()
    ax.set_xlabel("Distance (m)", fontsize=10)
    ax.set_ylabel(YLABELS[col], fontsize=10)
    ax.set_title(TITLES[col], fontsize=10.5, pad=8)
    ax.grid(axis="y", color="0.85", lw=0.7)
    ax.tick_params(labelsize=9)

axes[0].legend(frameon=False, loc="upper right", fontsize=9, handlelength=2.6)

# mark the E threshold used for radius_E05
axes[2].axhline(0.5, color="0.35", ls=(0, (4, 3)), lw=1.0)
axes[2].text(3.6, 0.515, "E = 0.5 threshold", fontsize=8.5, color="0.30")

fig.tight_layout(w_pad=2.0)
fig.savefig(FIG / "F_crosswalk.pdf", format="pdf", bbox_inches="tight")

# optional raster preview for visual QA (not part of the deliverable)
if "--preview" in sys.argv:
    fig.savefig(FIG / "_preview.png", dpi=160, bbox_inches="tight")
plt.close(fig)
print(f"wrote {FIG / 'F_crosswalk.pdf'}")
