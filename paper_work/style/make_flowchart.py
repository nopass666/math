"""Research-flow diagram for the 2026 APMCM C paper (legible version).

Three phase panels, four question boxes (one method line + one result pill each),
application column, synthesis band and validation band. Content is compressed
so the fonts can be large at \\textwidth.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sci_style as S

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

S.apply_style()
fig, ax = plt.subplots(figsize=(7.9, 5.6))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def rbox(x, y, w, h, fc, ec, ls="-", lw=1.0, alpha=0.92, radius=0.010, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
        boxstyle=f"round,pad=0.005,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, alpha=alpha, zorder=z))


def text(x, y, s, size=8.0, weight="normal", color=S.TEXT, ha="center", va="center", **kw):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va,
            linespacing=1.35, zorder=6, **kw)


def arrow(x1, y1, x2, y2, color=S.MUTED, lw=1.1, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=10,
        connectionstyle=f"arc3,rad={rad}", color=color, linewidth=lw, linestyle=ls,
        shrinkA=2, shrinkB=2, zorder=4))


def phase(x, w, label):
    rbox(x, 0.935, w, 0.052, S.FILLS["control"], S.COLORS["accent"], lw=0.9)
    text(x + w / 2, 0.961, label, size=9.0, weight="bold", color=S.COLORS["accent"])


def qbox(x, y, w, h, title, method, result, color, fill, tag):
    rbox(x, y, w, h, fill, color, lw=1.0, alpha=0.55)
    rbox(x, y + h - 0.038, w, 0.038, color, color, lw=0.0, alpha=0.95)
    text(x + w / 2 - 0.015, y + h - 0.019, title, size=8.4, weight="bold", color="white")
    text(x + w - 0.016, y + h - 0.019, tag, size=6.4, weight="bold", color="white", ha="right")
    text(x + w / 2, y + h * 0.62, method, size=7.6, color=S.TEXT)
    rbox(x + 0.012, y + 0.018, w - 0.024, 0.060, "#FFFFFF", color, lw=0.7, alpha=0.92)
    text(x + w / 2, y + 0.048, result, size=7.7, weight="bold", color=S.TEXT)


# phases
phase(0.015, 0.235, "DATA & PREP")
phase(0.265, 0.470, "MODEL DEVELOPMENT (Q1-Q4)")
phase(0.755, 0.230, "APPLICATION")

# containers
rbox(0.015, 0.155, 0.235, 0.770, "none", S.COLORS["control"], ls=(0, (3, 2)), lw=0.9)
rbox(0.265, 0.155, 0.470, 0.770, "none", S.COLORS["accent"], ls=(0, (3, 2)), lw=0.9)
rbox(0.755, 0.155, 0.230, 0.770, "none", S.COLORS["violet"], ls=(0, (3, 2)), lw=0.9)

# data
def data_box(y, title, body, color, fill):
    rbox(0.030, y, 0.205, 0.145, fill, color, lw=0.9)
    text(0.1325, y + 0.103, title, size=8.2, weight="bold")
    text(0.1325, y + 0.048, body, size=7.2, color=S.MUTED)


data_box(0.720, "Data01 (Q1)", "108 calls\n44 / 40 / 24", S.COLORS["flat"], S.FILLS["flat"])
data_box(0.540, "Data02 (Q3)", "139 pairs\n278 rows", S.COLORS["mod"], S.FILLS["mod"])
data_box(0.360, "Data03-11 (Q2)", "9 files\n4-256 m", S.COLORS["tv"], S.FILLS["tv"])

text(0.1325, 0.285, "Preprocessing", size=7.4, weight="bold")
text(0.1325, 0.225, "missing by design\nclass imbalance\nnon-independent", size=6.8, color=S.MUTED)

# Q boxes
qbox(0.250, 0.660, 0.230, 0.250, "Q1 · Structure",
     "KW/MWU · DFA\n8 models", "key 94.4%",
     S.COLORS["flat"], S.FILLS["flat"], "T1")
qbox(0.510, 0.660, 0.230, 0.250, "Q2 · Fidelity",
     "Fisher-z\nlogistic4 · CI", "F(d) + uncertainty",
     S.COLORS["mod"], S.FILLS["mod"], "T2")
qbox(0.250, 0.320, 0.230, 0.250, "Q3 · Response",
     "McNemar · Firth\nintensity/latency", "P(d), 5-200 m",
     S.COLORS["tv"], S.FILLS["tv"], "T3")
qbox(0.510, 0.320, 0.230, 0.250, "Q4 · Index",
     "E = F × P\nradius · scenarios", "39.8 / 92.0 / 128.1 m",
     S.COLORS["accent"], "#E2E7F0", "T4")

# application
def app_box(y, h, title, body, color="violet"):
    rbox(0.765, y, 0.210, h, S.FILLS[color], S.COLORS[color], lw=0.9, alpha=0.55)
    text(0.870, y + h - 0.035, title, size=7.8, weight="bold")
    text(0.870, y + h * 0.42, body, size=6.9, color=S.TEXT)


app_box(0.660, 0.230, "Conservation", "protect habitat\nlimit vessel/noise\nprecautionary")
app_box(0.440, 0.190, "Future experiments", "100-200 m trials\nlog windows\nmatch distances")
app_box(0.230, 0.180, "Scenarios", "threshold 0.5-0.7\n5-20% decay\ngroups 3/8/15")

# synthesis
rbox(0.250, 0.175, 0.490, 0.115, "#E2E7F0", S.COLORS["accent"], lw=0.9, alpha=0.9)
text(0.495, 0.265, "Synthesis", size=7.8, weight="bold", color=S.COLORS["accent"])
text(0.495, 0.218, "recognition (F) is the bottleneck, not response (P)\nE = F × P; conservation targets the recognition window",
     size=6.9, color=S.TEXT)

# arrows
arrow(0.235, 0.790, 0.250, 0.790, color=S.COLORS["flat"])
arrow(0.235, 0.600, 0.250, 0.445, color=S.COLORS["mod"], rad=-0.08)
arrow(0.235, 0.420, 0.250, 0.720, color=S.COLORS["tv"], rad=0.08)
arrow(0.480, 0.785, 0.510, 0.785, color=S.COLORS["flat"])
arrow(0.365, 0.660, 0.365, 0.570, color=S.COLORS["flat"])
arrow(0.625, 0.660, 0.625, 0.570, color=S.COLORS["mod"])
arrow(0.480, 0.445, 0.510, 0.445, color=S.COLORS["tv"])
arrow(0.740, 0.600, 0.765, 0.650, color=S.COLORS["accent"], rad=-0.10)
arrow(0.365, 0.320, 0.365, 0.290, color=S.COLORS["accent"])
arrow(0.625, 0.320, 0.625, 0.290, color=S.COLORS["accent"])
arrow(0.765, 0.300, 0.740, 0.300, color=S.COLORS["violet"], ls=(0, (3, 2)))
text(0.752, 0.314, "iterate", size=5.6, color=S.COLORS["violet"], rotation=90)

# validation band
rbox(0.015, 0.020, 0.970, 0.110, "#EEF1F6", S.COLORS["accent"], lw=0.9, alpha=0.95)
text(0.500, 0.102, "VALIDATION & ROBUSTNESS", size=8.0, weight="bold", color=S.COLORS["accent"])
text(0.500, 0.066, "LOOCV / LOGO / permutation / cluster bootstrap / independent verification", size=7.0, color=S.TEXT)
text(0.500, 0.038, "SENSITIVITY: weights / thresholds / model form / group size / q", size=7.0, color=S.TEXT)
arrow(0.330, 0.130, 0.330, 0.155, color=S.COLORS["accent"], ls=(0, (3, 2)))
arrow(0.670, 0.130, 0.670, 0.155, color=S.COLORS["accent"], ls=(0, (3, 2)))
text(0.500, 0.145, "diagnosis, adjustment, iteration", size=5.8, color=S.MUTED)

fig.savefig(HERE / "fig0_flowchart.pdf", **S.SAVEFIG)
fig.savefig(HERE / "fig0_flowchart.png", dpi=300, bbox_inches="tight", facecolor=S.SURFACE)
print("wrote", HERE / "fig0_flowchart.pdf")
