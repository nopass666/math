"""EX1 crosswalk figure: F(d), P(d), E(d) = F(d)*P(d) versus distance.

Reads ex1_work/crosswalk/q1_curves.csv (written by build_crosswalk.py) and
writes ex1_work/crosswalk/figures/F_crosswalk.pdf.

Style contract: unified "Sea Salt Coral" style (paper_work/style/sci_style.py),
log distance axis, fixed class colours flat #2E6FA8 / mod #E0705F / tv #00A98C.
Identity is also carried by marker shape, line style and the legend.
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
sys.path.insert(0, str(ROOT / "paper_work" / "style"))
import sci_style  # noqa: E402  (needs the style directory on sys.path)

sci_style.apply_style()

OUT = ROOT / "ex1_work" / "crosswalk"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

STYLE = {
    "flat": dict(color=sci_style.COLORS["flat"], ls="-", marker="o",
                 label="flat"),
    "mod": dict(color=sci_style.COLORS["mod"], ls="--", marker="s",
                label="modulated"),
    "tv": dict(color=sci_style.COLORS["tv"], ls="-.", marker="^",
               label="two-voice"),
}
TITLES = {
    "fidelity": "Fidelity  F(d)",
    "p_resp": "Response probability  P(d)",
    "E": "Effectiveness  E(d) = F(d) x P(d)",
}
YLIMS = {"fidelity": (0.0, 1.05), "p_resp": (0.50, 0.86), "E": (0.0, 0.70)}
YLABELS = {"fidelity": "Fidelity (0-1)", "p_resp": "P(response)",
           "E": "E = F x P"}

curves = pd.read_csv(OUT / "q1_curves.csv")

fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.15), sharex=True)
for pi, (ax, col) in enumerate(zip(axes, ["fidelity", "p_resp", "E"])):
    for ct in ["flat", "mod", "tv"]:
        sub = curves[curves["call_type"] == ct].sort_values("distance_m")
        ax.plot(sub["distance_m"], sub[col], lw=1.6, ms=4, mec="white",
                mew=0.5, **STYLE[ct])
    ax.set_xscale("log")
    ax.set_xlim(3.2, 340)
    ax.set_ylim(*YLIMS[col])
    ax.set_xticks([4, 8, 16, 32, 64, 128, 256])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.minorticks_off()
    ax.set_xlabel("Distance (m)")
    ax.set_ylabel(YLABELS[col])
    ax.set_title(TITLES[col], pad=8)
    ax.grid(axis="y", alpha=0.6)
    ax.tick_params(labelsize=8)
    sci_style.soften(ax)
    sci_style.panel_label(ax, chr(97 + pi))

axes[0].legend(frameon=False, loc="upper right", fontsize=8, handlelength=2.2)

# mark the E threshold used for radius_E05
axes[2].axhline(0.5, color=sci_style.COLORS["accent"], ls=(0, (4, 3)), lw=1.2)
axes[2].text(3.6, 0.515, "E = 0.5 threshold", fontsize=8,
             color=sci_style.MUTED)

fig.tight_layout(w_pad=2.0)
fig.savefig(FIG / "F_crosswalk.pdf", format="pdf", **sci_style.SAVEFIG)

# optional raster preview for visual QA (not part of the deliverable)
if "--preview" in sys.argv:
    fig.savefig(FIG / "_preview.png", dpi=160, bbox_inches="tight",
                facecolor=sci_style.SURFACE)
plt.close(fig)
print(f"wrote {FIG / 'F_crosswalk.pdf'}")
