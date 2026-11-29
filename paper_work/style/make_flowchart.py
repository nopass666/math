"""Research-flow diagram for the 2026 APMCM C paper."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sci_style as S

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

S.apply_style()
fig, ax = plt.subplots(figsize=(7.4, 5.0))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def box(x, y, w, h, title, body, edge, fill, title_size=8.0, body_size=6.7):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.010,rounding_size=0.016",
            facecolor=fill, edgecolor=edge, linewidth=1.1, alpha=0.92,
        )
    )
    ax.text(x + w / 2, y + h - 0.030, title, ha="center", va="top",
            fontsize=title_size, fontweight="bold", color=S.TEXT)
    ax.text(x + w / 2, y + h - 0.088, body, ha="center", va="top",
            fontsize=body_size, color=S.TEXT, linespacing=1.42)


def arrow(x1, y1, x2, y2, color=S.MUTED, lw=1.0):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9,
            color=color, linewidth=lw, shrinkA=2, shrinkB=2,
        )
    )


# --- data column -----------------------------------------------------------
box(0.02, 0.72, 0.19, 0.18, "Data01", "108 calls\n44 / 40 / 24", S.COLORS["control"], S.FILLS["control"])
box(0.02, 0.45, 0.19, 0.18, "Data02", "139 paired\ntrials (278 rows)", S.COLORS["control"], S.FILLS["control"])
box(0.02, 0.18, 0.19, 0.18, "Data03-11", "9 files\n4-256 m", S.COLORS["control"], S.FILLS["control"])

# --- Q boxes ----------------------------------------------------------------
box(0.29, 0.71, 0.28, 0.19, "Q1 - Acoustic structure",
    "descriptive + KW/MWU + DFA\n8 classifiers -> two-question key\n94.4% (102/108)",
    S.COLORS["flat"], S.FILLS["flat"])
box(0.29, 0.44, 0.28, 0.19, "Q2 - Propagation fidelity",
    "Fisher-z composite + logistic4\nF(d) + same-estimator CI\nk-profile / model-form ranges",
    S.COLORS["mod"], S.FILLS["mod"])
box(0.29, 0.17, 0.28, 0.19, "Q3 - Playback response",
    "McNemar + Firth combinations\nintensity + conditional latency\nP(d) on 5-200 m support",
    S.COLORS["tv"], S.FILLS["tv"])

box(0.64, 0.44, 0.25, 0.19, "Q4 - Effectiveness",
    "E = F x P\nE=0.5 radius (m)\n39.8 / 92.0 / 128.1",
    S.COLORS["accent"], S.FILLS["control"])
box(0.64, 0.16, 0.25, 0.18, "Scenarios and advice",
    "5-20% decay, threshold 0.5-0.7\nexperiments + conservation",
    S.COLORS["violet"], S.FILLS["violet"], title_size=7.6, body_size=6.6)

# --- arrows -----------------------------------------------------------------
for y in (0.81, 0.54, 0.27):
    arrow(0.21, y, 0.29, y)
arrow(0.43, 0.71, 0.43, 0.63)
arrow(0.43, 0.44, 0.43, 0.36)
arrow(0.57, 0.54, 0.64, 0.54, color=S.COLORS["mod"])
arrow(0.57, 0.26, 0.64, 0.47, color=S.COLORS["tv"])
arrow(0.765, 0.44, 0.765, 0.34, color=S.COLORS["accent"])

# --- flow labels ------------------------------------------------------------
ax.text(0.445, 0.665, "key measures", fontsize=6.0, color=S.MUTED, ha="left", va="center")
ax.text(0.605, 0.565, "F(d)", fontsize=6.4, color=S.COLORS["mod"], ha="center", va="center")
ax.text(0.615, 0.405, "P(d)", fontsize=6.4, color=S.COLORS["tv"], ha="center", va="center")

# --- footer -----------------------------------------------------------------
ax.text(
    0.5, 0.05,
    "Q1 supplies the structural classes and key measures; Q2 and Q3 are independent inputs to Q4. "
    "Numbers are point estimates; uncertainty is reported in the sections.",
    ha="center", va="center", fontsize=6.0, color=S.MUTED,
)

fig.savefig(HERE / "fig0_flowchart.pdf", **S.SAVEFIG)
fig.savefig(HERE / "fig0_flowchart.png", dpi=300, bbox_inches="tight", facecolor=S.SURFACE)
print("wrote", HERE / "fig0_flowchart.pdf")
