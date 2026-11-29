"""Render the unified palette preview."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sci_style as S

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

S.apply_style()
fig = plt.figure(figsize=(7.2, 5.4))
gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 0.8, 2.2], hspace=0.55)

# --- template pastels -------------------------------------------------------
ax0 = fig.add_subplot(gs[0])
ax0.set_xlim(0, 8)
ax0.set_ylim(0, 1)
ax0.axis("off")
ax0.set_title("Template pastels (fills / backgrounds)", loc="left", fontsize=9)
for i, (name, hexv) in enumerate(S.TEMPLATE.items()):
    ax0.add_patch(Rectangle((i + 0.05, 0.25), 0.9, 0.55, facecolor=hexv, edgecolor="#DADDE3", lw=0.6))
    ax0.text(i + 0.5, 0.12, hexv, ha="center", va="center", fontsize=6.5, color=S.MUTED)

# --- data colors ------------------------------------------------------------
ax1 = fig.add_subplot(gs[1])
ax1.set_xlim(0, 5)
ax1.set_ylim(0, 1)
ax1.axis("off")
ax1.set_title("Validated data colours (marks)", loc="left", fontsize=9)
items = [
    ("flat", S.COLORS["flat"], S.FILLS["flat"]),
    ("mod", S.COLORS["mod"], S.FILLS["mod"]),
    ("tv", S.COLORS["tv"], S.FILLS["tv"]),
    ("control", S.COLORS["control"], S.FILLS["control"]),
    ("violet", S.COLORS["violet"], S.FILLS["violet"]),
]
for i, (name, stroke, fill) in enumerate(items):
    ax1.add_patch(Rectangle((i + 0.05, 0.35), 0.9, 0.35, facecolor=fill, edgecolor="none", alpha=0.55))
    ax1.plot([i + 0.15, i + 0.85], [0.52, 0.52], color=stroke, lw=2.2, solid_capstyle="round")
    ax1.text(i + 0.5, 0.22, name, ha="center", va="center", fontsize=7.5, color=S.TEXT)
    ax1.text(i + 0.5, 0.08, stroke, ha="center", va="center", fontsize=6.5, color=S.MUTED)

# --- example line chart -----------------------------------------------------
ax = fig.add_subplot(gs[2])
d = np.array([4, 8, 16, 32, 64, 128, 200])
flat = 0.16 + 0.84 / (1 + np.exp(0.055 * (d - 55)))
mod = 0.23 + 0.62 / (1 + np.exp(0.028 * (d - 120)))
tv = 0.28 + 0.49 / (1 + np.exp(0.18 * (d - 120)))
ax.plot(d, flat, color=S.COLORS["flat"], label="flat", marker="o", ms=3.5, lw=1.6)
ax.plot(d, mod, color=S.COLORS["mod"], label="mod", marker="s", ms=3.5, lw=1.6)
ax.plot(d, tv, color=S.COLORS["tv"], label="tv", marker="^", ms=3.5, lw=1.6)
for y, c in [(flat, S.COLORS["flat"]), (mod, S.COLORS["mod"]), (tv, S.COLORS["tv"])]:
    ax.fill_between(d, y - 0.03, y + 0.03, color=c, alpha=0.14, linewidth=0)
ax.axhline(0.5, color=S.MUTED, lw=0.8, ls=(0, (3, 2)))
ax.set_xscale("log")
ax.set_xlabel("Distance (m)")
ax.set_ylabel("Fidelity $F(d)$")
ax.set_ylim(0, 1.02)
ax.set_title("Example: degradation curves in the unified style", loc="left", fontsize=9)
ax.legend(loc="lower left", ncol=3)
S.soften(ax)
S.panel_label(ax, "a")

fig.savefig(HERE / "palette_preview.pdf", **S.SAVEFIG)
fig.savefig(HERE / "palette_preview.png", dpi=300, bbox_inches="tight", facecolor=S.SURFACE)
print("wrote", HERE / "palette_preview.pdf")
