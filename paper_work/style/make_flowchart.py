"""Rich research-flow diagram for the 2026 APMCM C paper.

Three phases (data -> models -> application), sub-steps inside each question,
a bottom validation/sensitivity band, and feedback loops.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sci_style as S

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

S.apply_style()
fig, ax = plt.subplots(figsize=(7.9, 6.4))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")


def rbox(x, y, w, h, fc, ec, ls="-", lw=1.0, alpha=0.92, radius=0.010, z=2):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle=f"round,pad=0.005,rounding_size={radius}",
            facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, alpha=alpha, zorder=z,
        )
    )


def text(x, y, s, size=6.2, weight="normal", color=S.TEXT, ha="center", va="center", **kw):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va,
            linespacing=1.25, zorder=6, **kw)


def arrow(x1, y1, x2, y2, color=S.MUTED, lw=0.9, ls="-", rad=0.0):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8,
            connectionstyle=f"arc3,rad={rad}", color=color, linewidth=lw,
            linestyle=ls, shrinkA=2, shrinkB=2, zorder=4,
        )
    )


def phase(x, w, label):
    rbox(x, 0.945, w, 0.048, S.FILLS["control"], S.COLORS["accent"], lw=0.9)
    text(x + w / 2, 0.969, label, size=7.2, weight="bold", color=S.COLORS["accent"])


def qbox(x, y, w, h, title, color, fill, tag):
    rbox(x, y, w, h, fill, color, lw=1.0, alpha=0.50)
    rbox(x, y + h - 0.031, w, 0.031, color, color, lw=0.0, alpha=0.95)
    text(x + w / 2 - 0.010, y + h - 0.0155, title, size=6.4, weight="bold", color="white")
    text(x + w - 0.014, y + h - 0.0155, tag, size=5.2, weight="bold", color="white", ha="right")


def substep(x, y, w, h, label, color, fill):
    rbox(x, y, w, h, fill, color, lw=0.6, alpha=0.75, radius=0.007)
    text(x + w / 2, y + h / 2, label, size=5.0, color=S.TEXT)


def pill(x, y, w, h, label, color, fill):
    rbox(x, y, w, h, fill, color, lw=0.6, alpha=0.9, radius=0.008)
    text(x + w / 2, y + h / 2, label, size=5.3, weight="bold", color=S.TEXT)


# ============================ phase headers ================================
phase(0.015, 0.235, "DATA & PREPROCESSING")
phase(0.265, 0.470, "MODEL DEVELOPMENT  (Q1-Q4)")
phase(0.755, 0.230, "APPLICATION")

# ============================ containers ===================================
rbox(0.015, 0.170, 0.235, 0.760, "none", S.COLORS["control"], ls=(0, (3, 2)), lw=0.8)
rbox(0.265, 0.170, 0.470, 0.760, "none", S.COLORS["accent"], ls=(0, (3, 2)), lw=0.8)
rbox(0.755, 0.170, 0.230, 0.760, "none", S.COLORS["violet"], ls=(0, (3, 2)), lw=0.8)

# ============================ data =========================================
def data_box(y, title, body, color, fill):
    rbox(0.030, y, 0.205, 0.112, fill, color, lw=0.8)
    text(0.1325, y + 0.080, title, size=6.2, weight="bold")
    text(0.1325, y + 0.038, body, size=5.2, color=S.MUTED)


data_box(0.762, "Data01 (Q1) · calls", "108: 44 flat / 40 mod / 24 tv", S.COLORS["flat"], S.FILLS["flat"])
data_box(0.605, "Data02 (Q3) · playback", "139 pairs / 278 rows", S.COLORS["mod"], S.FILLS["mod"])
data_box(0.448, "Data03-11 -> Q2", "propagation, 9 files, 4-256 m", S.COLORS["tv"], S.FILLS["tv"])

text(0.1325, 0.380, "Preprocessing", size=6.2, weight="bold")
text(0.1325, 0.315,
     "missing by design\nclass imbalance 44/40/24\nrows are not independent\nbehaviour 5-200 m",
     size=5.0, color=S.MUTED)

# ============================ Q1 ===========================================
qbox(0.270, 0.655, 0.220, 0.240, "Q1 · Structure", S.COLORS["flat"], S.FILLS["flat"], "T1")
substep(0.274, 0.795, 0.068, 0.070, "KW / MWU", S.COLORS["flat"], S.FILLS["flat"])
substep(0.346, 0.795, 0.068, 0.070, "DFA", S.COLORS["flat"], S.FILLS["flat"])
substep(0.418, 0.795, 0.068, 0.070, "8 models", S.COLORS["flat"], S.FILLS["flat"])
pill(0.274, 0.700, 0.212, 0.040, "two-question key  94.4%", S.COLORS["flat"], "#D6E4F2")

# ============================ Q2 ===========================================
qbox(0.500, 0.655, 0.225, 0.240, "Q2 · Fidelity", S.COLORS["mod"], S.FILLS["mod"], "T2")
substep(0.504, 0.795, 0.069, 0.070, "Fisher-z", S.COLORS["mod"], S.FILLS["mod"])
substep(0.577, 0.795, 0.069, 0.070, "logistic F(d)", S.COLORS["mod"], S.FILLS["mod"])
substep(0.650, 0.795, 0.069, 0.070, "CI + profile", S.COLORS["mod"], S.FILLS["mod"])
pill(0.504, 0.700, 0.215, 0.040, "F(d) + k-profile + model form", S.COLORS["mod"], "#F6DCD7")

# ============================ Q3 ===========================================
qbox(0.270, 0.375, 0.220, 0.240, "Q3 · Response", S.COLORS["tv"], S.FILLS["tv"], "T3")
substep(0.274, 0.515, 0.068, 0.070, "McNemar", S.COLORS["tv"], S.FILLS["tv"])
substep(0.346, 0.515, 0.068, 0.070, "Firth 8", S.COLORS["tv"], S.FILLS["tv"])
substep(0.418, 0.515, 0.068, 0.070, "intensity /\nlatency", S.COLORS["tv"], S.FILLS["tv"])
pill(0.274, 0.420, 0.212, 0.040, "P(d), 5-200 m support", S.COLORS["tv"], "#D5EDE8")

# ============================ Q4 ===========================================
qbox(0.500, 0.375, 0.225, 0.240, "Q4 · Index", S.COLORS["accent"], "#E2E7F0", "T4")
substep(0.504, 0.515, 0.069, 0.070, "E = F x P", S.COLORS["accent"], "#E2E7F0")
substep(0.577, 0.515, 0.069, 0.070, "radius /\nresponders", S.COLORS["accent"], "#E2E7F0")
substep(0.650, 0.515, 0.069, 0.070, "threshold /\ndecay", S.COLORS["accent"], "#E2E7F0")
pill(0.504, 0.420, 0.215, 0.040, "39.8 / 92.0 / 128.1 m", S.COLORS["accent"], "#E2E7F0")

# ============================ application ==================================
def app_box(y, h, title, body, color="violet"):
    rbox(0.770, y, 0.200, h, S.FILLS[color], S.COLORS[color], lw=0.8, alpha=0.55)
    text(0.870, y + h - 0.024, title, size=6.2, weight="bold")
    text(0.870, y + h / 2 - 0.010, body, size=5.1, color=S.TEXT)


app_box(0.680, 0.165, "Conservation",
        "protect foraging habitat\nlimit vessel / noise\nprecautionary")
app_box(0.470, 0.170, "Future experiments",
        "100-200 m trials\nlog observation windows\nmatch distances")
app_box(0.255, 0.165, "Scenarios",
        "threshold 0.5-0.7\n5-20% decay\ngroup size 3 / 8 / 15")

# ============================ arrows =======================================

arrow(0.490, 0.780, 0.500, 0.780, color=S.COLORS["flat"])
arrow(0.380, 0.655, 0.380, 0.615, color=S.COLORS["flat"])
arrow(0.615, 0.655, 0.615, 0.615, color=S.COLORS["mod"])
arrow(0.490, 0.495, 0.500, 0.495, color=S.COLORS["tv"])

arrow(0.725, 0.565, 0.770, 0.625, color=S.COLORS["accent"], rad=-0.10)
text(0.748, 0.610, "E(d)", size=4.8, color=S.COLORS["accent"], rotation=55)

arrow(0.770, 0.300, 0.735, 0.300, color=S.COLORS["violet"], ls=(0, (3, 2)))
text(0.752, 0.280, "iterate", size=4.6, color=S.COLORS["violet"], rotation=90)

# ============================ bottom validation band =======================
rbox(0.015, 0.030, 0.970, 0.110, "#EEF1F6", S.COLORS["accent"], lw=0.8, alpha=0.95)
text(0.500, 0.112, "VALIDATION & ROBUSTNESS", size=6.2, weight="bold", color=S.COLORS["accent"])
text(0.500, 0.078,
     "LOOCV / leave-one-date-out / permutation nulls / cluster bootstrap / independent verification",
     size=5.1, color=S.TEXT)
text(0.500, 0.048,
     "SENSITIVITY: fusion weights / thresholds / model form / group size / responding proportion",
     size=5.1, color=S.TEXT)

arrow(0.330, 0.140, 0.330, 0.170, color=S.COLORS["accent"], ls=(0, (3, 2)))
arrow(0.670, 0.140, 0.670, 0.170, color=S.COLORS["accent"], ls=(0, (3, 2)))
text(0.500, 0.155, "diagnosis, adjustment, iteration", size=4.7, color=S.MUTED)

fig.savefig(HERE / "fig0_flowchart.pdf", **S.SAVEFIG)
fig.savefig(HERE / "fig0_flowchart.png", dpi=300, bbox_inches="tight", facecolor=S.SURFACE)
print("wrote", HERE / "fig0_flowchart.pdf")
