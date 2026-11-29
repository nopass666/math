"""Unified scientific figure style for the 2026 APMCM C paper.

Palette: "Sea Salt Coral" (海盐珊瑚) template.
- Template pastels are used for fills / backgrounds / panel tints.
- Data marks use darker, CVD-validated steps from the same hue families.
  Validated with the dataviz skill validator (light surface):
      #2E6FA8, #E0705F, #00A98C  -> ALL CHECKS PASS
      CVD deutan dE 8.5, normal-vision dE 25.5
      (teal contrast 2.98 -> WARN; every figure carries a legend / direct label)
      with a fourth slot #6A4CE2 -> ALL CHECKS PASS (adjacent pairlist).

Usage:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[N] / "paper_work" / "style"))
    import sci_style
    sci_style.apply_style()
    ax.plot(x, y, color=sci_style.COLORS["flat"], label="flat")
    sci_style.panel_label(ax, "a")
    fig.savefig(out, **sci_style.SAVEFIG)
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ---------------------------------------------------------------------------
# Template palette (fills, tints, surfaces)
# ---------------------------------------------------------------------------
TEMPLATE = {
    "ice": "#F7FAFC",
    "blue_light": "#A7C7E7",
    "cyan_light": "#CFEAF6",
    "coral_light": "#F4A7AE",
    "peach_light": "#FBD9C9",
    "blue_deep": "#5878A6",
    "teal_light": "#A6D0C6",
    "gray_light": "#DADDE3",
}

# ---------------------------------------------------------------------------
# Data palette (validated)
# ---------------------------------------------------------------------------
COLORS = {
    "flat": "#2E6FA8",      # sea blue
    "mod": "#E0705F",       # coral
    "tv": "#00A98C",        # sea teal
    "control": "#8A94A6",   # neutral gray
    "accent": "#5878A6",    # template deep blue (panel labels, rules)
    "violet": "#6A4CE2",    # fourth categorical slot (feature groups)
}

FILLS = {
    "flat": "#A7C7E7",
    "mod": "#F4A7AE",
    "tv": "#A6D0C6",
    "control": "#DADDE3",
    "violet": "#C9BEF5",
}

TEXT = "#2B2B2B"
MUTED = "#5F6B7A"
GRID = "#DADDE3"
SPINE = "#B8BFC9"
SURFACE = "#FFFFFF"
NEUTRAL = "#EFEFEF"

# Single-hue sequential ramp (blue, light -> dark)
SEQ_BLUE = ["#F7FAFC", "#CFEAF6", "#A7C7E7", "#5878A6", "#2E6FA8", "#1B4A75"]

# Diverging: sea blue <-> coral, neutral gray midpoint
DIV_BLUE_CORAL = ["#1B4A75", "#2E6FA8", "#A7C7E7", NEUTRAL, "#F4A7AE", "#E0705F", "#9E3F4C"]

SAVEFIG = dict(bbox_inches="tight", facecolor=SURFACE, dpi=300)


def sequential_cmap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("sea_blue", SEQ_BLUE)


def diverging_cmap() -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list("sea_blue_coral", DIV_BLUE_CORAL)


def apply_style() -> None:
    """Apply the shared rcParams. Call once before creating figures."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "axes.titleweight": "normal",
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "axes.linewidth": 0.8,
            "axes.edgecolor": SPINE,
            "axes.labelcolor": TEXT,
            "xtick.color": TEXT,
            "ytick.color": TEXT,
            "text.color": TEXT,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.alpha": 0.8,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "legend.handlelength": 1.6,
            "figure.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "savefig.bbox": "tight",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "lines.linewidth": 1.6,
            "lines.markersize": 4,
            "errorbar.capsize": 2,
            "patch.linewidth": 0.6,
        }
    )


def panel_label(ax, letter: str, x: float = -0.12, y: float = 1.05) -> None:
    """Small deep-blue rounded panel label, white letter."""
    ax.text(
        x,
        y,
        letter,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=8,
        fontweight="bold",
        color="white",
        bbox=dict(boxstyle="round,pad=0.28", facecolor=COLORS["accent"], edgecolor="none"),
        clip_on=False,
        zorder=10,
    )


def soften(ax) -> None:
    """Recessive frame: remove top/right spines, lighten the rest."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=TEXT, width=0.8, length=3)
