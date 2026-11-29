"""Figures for the corrected Q2 package.

  figures/F5_v2.pdf                 composite fidelity + logistic4 with k-profile band
  figures/F6_v2.pdf                 corrected distance forest (point, same-estimator
                                    CI, profile range, model-form range)
  figures/F_behavior_effects.pdf    identified call-vs-control and within-call
                                    fidelity effects, expID and track clusters
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q2_v2_common as common  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "paper_work" / "style"))
import sci_style  # noqa: E402

sci_style.apply_style()

OUT = common.PACKAGE_DIR
FIG = common.FIGURE_DIR

# Unified "Sea Salt Coral" mapping: call families keep their fixed slots, and
# the three behaviour rows reuse the same three slots.
SERIES = {
    "flat": sci_style.COLORS["flat"],
    "mod": sci_style.COLORS["mod"],
    "tv": sci_style.COLORS["tv"],
    "vocal": sci_style.COLORS["flat"],
    "head_up": sci_style.COLORS["mod"],
    "approach": sci_style.COLORS["tv"],
}
FILL = {
    "flat": sci_style.FILLS["flat"],
    "mod": sci_style.FILLS["mod"],
    "tv": sci_style.FILLS["tv"],
    "control": sci_style.FILLS["control"],
}
INK = sci_style.TEXT
MUTED = sci_style.MUTED
GRID = sci_style.GRID
BAND = sci_style.FILLS["flat"]
SURFACE = sci_style.SURFACE


def panel_axes(ax):
    """Recessive frame and soft grid from the shared style."""
    sci_style.soften(ax)
    ax.grid(True)
    ax.set_axisbelow(True)


def figure_f5():
    composite = pd.read_csv(OUT / "q2_composite_v2.csv")
    params = pd.read_csv(OUT / "q2_selected_parameters_v2.csv")
    profile = pd.read_csv(OUT / "q2_profile_k_detail.csv")
    grid = np.exp(np.linspace(np.log(4.0), np.log(256.0), 300))
    fig, axes = plt.subplots(1, 3, figsize=(9.6, 3.35), sharey=True)
    for ax, call_type in zip(axes, common.CALL_ORDER):
        panel_axes(ax)
        color = SERIES[call_type]
        subset = composite[composite["call_type"] == call_type]
        observed = (
            subset.groupby("distance_m")["fidelity"]
            .agg(["mean", "std", "count"])
            .reindex(common.DISTANCES)
        )
        # k-profile band: min/max fitted curve among profile-inside fits.
        inside = profile[
            (profile["call_type"] == call_type) & (profile["inside_95_profile"])
        ]
        curves = []
        for _, row in inside.iterrows():
            p = json.loads(row["parameters_json"])
            curves.append(common.fidelity_from_params(p, grid))
        if curves:
            curves = np.asarray(curves)
            ax.fill_between(
                grid,
                curves.min(axis=0),
                curves.max(axis=0),
                color=BAND,
                alpha=0.35,
                linewidth=0,
                zorder=1,
                label="k-profile 95% range",
            )
        point = params[params["call_type"] == call_type].iloc[0]
        p = {
            "L": point["L"],
            "U": point["U"],
            "k": point["k_raw_numeric"],
            "d50": point["d50_m"],
        }
        ax.plot(
            grid,
            common.fidelity_from_params(p, grid),
            color=color,
            linewidth=1.6,
            zorder=3,
            label="logistic4 fit",
        )
        ax.errorbar(
            observed.index.to_numpy(float),
            observed["mean"].to_numpy(float),
            yerr=observed["std"].to_numpy(float),
            fmt="o",
            markersize=4.0,
            color=color,
            ecolor=color,
            elinewidth=1.0,
            capsize=2,
            markeredgecolor=SURFACE,
            markeredgewidth=0.8,
            zorder=4,
            label="observed mean ± SD",
        )
        # Highlight the observed 256 m mean (the point that anchors the far end).
        last = observed.iloc[-1]
        ax.plot(
            [256],
            [last["mean"]],
            marker="D",
            markersize=5.2,
            color=color,
            markeredgecolor=INK,
            markeredgewidth=0.6,
            zorder=5,
        )
        ax.annotate(
            f"256 m: mean {last['mean']:.3f}\nmax {subset[subset['distance_m']==256]['fidelity'].max():.3f}, n={int(last['count'])}",
            xy=(256, last["mean"]),
            xytext=(0.02, 0.06),
            textcoords="axes fraction",
            fontsize=6.6,
            color=MUTED,
            ha="left",
            va="bottom",
        )
        for threshold in common.THRESHOLDS:
            ax.axhline(threshold, color=MUTED, linewidth=0.6, linestyle=(0, (3, 3)), zorder=0)
        ax.set_xscale("log")
        ax.set_xlim(3.6, 290)
        ax.set_ylim(0.0, 1.02)
        ax.set_xticks([4, 16, 64, 256])
        ax.set_xticklabels(["4", "16", "64", "256"])
        ax.set_title({"flat": "Flat", "mod": "Modulated", "tv": "Two-voice"}[call_type])
        sci_style.panel_label(ax, {"flat": "a", "mod": "b", "tv": "c"}[call_type])
        ax.set_xlabel("Distance (m, log scale)")
        if call_type == "flat":
            ax.set_ylabel("Composite acoustic fidelity F(d)")
            ax.text(
                0.04,
                0.90,
                "0.50 / 0.60 / 0.70 thresholds",
                fontsize=6.6,
                color=MUTED,
                transform=ax.transAxes,
            )
    handles = [
        Line2D([0], [0], color=INK, linewidth=1.6, label="logistic4 primary fit"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=INK,
               markeredgecolor=SURFACE, markersize=4.5, label="distance mean ± SD"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=INK,
               markeredgecolor=SURFACE, markersize=5.2, label="observed 256 m mean"),
        Patch(facecolor=BAND, alpha=0.5, label="k-profile 95% range"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, -0.015),
        handletextpad=0.5,
        columnspacing=1.2,
    )
    fig.suptitle(
        "Composite fidelity and the four-parameter logistic (primary acoustic model)",
        y=0.995,
        fontsize=10,
        color=INK,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(FIG / "F5_v2.pdf", **sci_style.SAVEFIG)
    plt.close(fig)


def figure_f6():
    table = pd.read_csv(OUT / "q2_distance_table_v2.csv")
    fig, ax = plt.subplots(figsize=(9.4, 5.6))
    fig.subplots_adjust(left=0.19, right=0.87, top=0.80, bottom=0.22)
    panel_axes(ax)
    y_positions = {}
    y = 0.0
    labels = []
    row_order = []
    for threshold in (0.70, 0.60, 0.50):
        for call_type in common.CALL_ORDER:
            row_order.append((threshold, call_type))
            labels.append(
                f"{ {'flat':'Flat','mod':'Modulated','tv':'Two-voice'}[call_type] }  {threshold:.2f}"
            )
            y_positions[(threshold, call_type)] = y
            y += 1.0
        y += 0.7
    for threshold, call_type in row_order:
        row = table[
            (table["call_type"] == call_type)
            & np.isclose(table["threshold"], threshold)
        ].iloc[0]
        yy = y_positions[(threshold, call_type)]
        color = SERIES[call_type]
        ax.plot(
            [row["model_form_low_m"], row["model_form_high_m"]],
            [yy, yy],
            color=FILL[call_type],
            alpha=0.9,
            linewidth=8.0,
            solid_capstyle="butt",
            zorder=1,
        )
        ax.plot(
            [row["profile_distance_low_m"], row["profile_distance_high_m"]],
            [yy, yy],
            color=MUTED,
            linewidth=1.0,
            zorder=2,
        )
        for bound in (row["profile_distance_low_m"], row["profile_distance_high_m"]):
            ax.plot([bound, bound], [yy - 0.16, yy + 0.16], color=MUTED, linewidth=0.8, zorder=2)
        ax.plot(
            [row["ci_low_m"], row["ci_high_m"]],
            [yy, yy],
            color=color,
            linewidth=3.4,
            solid_capstyle="round",
            zorder=3,
        )
        ax.plot(
            [row["point_distance_m"]],
            [yy],
            marker="o",
            markersize=6.0,
            markerfacecolor=color,
            markeredgecolor=SURFACE,
            markeredgewidth=1.0,
            zorder=4,
        )
        ax.text(
            225,
            yy,
            f"{row['point_distance_m']:.1f}",
            fontsize=7.2,
            color=INK,
            va="center",
            ha="right",
        )
    # threshold-group separators
    for threshold in (0.70, 0.60):
        last_y = y_positions[(threshold, "tv")]
        ax.axhline(last_y + 0.5, color=GRID, linewidth=1.0)
    ax.set_yticks([y_positions[key] for key in row_order])
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(20, 232)
    ax.set_xlabel("Distance (m)")
    fig.text(
        0.02,
        0.955,
        "Effective distance: same-estimator CI, k-profile range and model-form range",
        fontsize=10,
        color=INK,
        ha="left",
    )
    fig.text(
        0.02,
        0.912,
        "Point and CI use the same weighted distance-mean logistic4 fit "
        "(2,000 replicate bootstrap draws per call type).",
        fontsize=7.2,
        color=MUTED,
        ha="left",
    )
    handles = [
        Line2D([0], [0], marker="o", color=INK, linewidth=3.4, markersize=6,
               label="point + same-estimator 95% CI"),
        Line2D([0], [0], color=MUTED, linewidth=1.0, marker="|", markersize=6,
               label="k-profile 95% distance range"),
        Patch(facecolor=FILL["control"], label="model-form range (incl. anchored logistic3)"),
    ]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        frameon=False,
        ncol=3,
        handletextpad=0.5,
        columnspacing=1.5,
    )
    fig.text(
        0.02,
        0.025,
        "Two-voice same-estimator CIs are <0.2 m wide: they describe uncertainty of the "
        "mean curve, not replicate-level spread. Replicate-refit spread and explicit "
        "censoring states are in q2_distance_table_v2.csv.",
        fontsize=6.6,
        color=MUTED,
        ha="left",
    )
    fig.savefig(FIG / "F6_v2.pdf", **sci_style.SAVEFIG)
    plt.close(fig)


def figure_behavior():
    effects = pd.read_csv(OUT / "q2_behavior_effects.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.3))
    fig.subplots_adjust(left=0.10, right=0.98, top=0.80, bottom=0.20, wspace=0.45)

    behaviors = ["vocal", "head_up", "approach"]
    y_base = {"vocal": 2.0, "head_up": 1.0, "approach": 0.0}

    # Panel A: call-vs-control on the log-odds scale, tick labels in OR units.
    ax = axes[0]
    panel_axes(ax)
    marker_map = {"call_indicator_group_noF": "o", "call_indicator_F_group": "D"}
    for behavior in behaviors:
        for model, offset, filled in (
            ("call_indicator_group_noF", -0.13, True),
            ("call_indicator_F_group", 0.13, False),
        ):
            row = effects[
                (effects["behavior"] == behavior)
                & (effects["effect"] == "call_vs_control")
                & (effects["model"] == model)
                & (effects["term"] == "call")
            ]
            if row.empty:
                continue
            row = row.iloc[0]
            yy = y_base[behavior] + offset
            color = SERIES[behavior]
            if behavior == "approach" and model == "call_indicator_group_noF":
                ax.text(
                    1.8e4,
                    yy,
                    "not identified\n(0/139 controls)",
                    fontsize=6.2,
                    color=MUTED,
                    va="center",
                    ha="left",
                )
                continue
            estimate = float(row["estimate"])
            or_estimate = float(np.exp(estimate))
            or_low = float(np.exp(row["ci_low_expid"]))
            or_high = float(np.exp(row["ci_high_expid"]))
            or_low_track = float(np.exp(row["ci_low_track"]))
            or_high_track = float(np.exp(row["ci_high_track"]))
            ax.plot(
                [or_low, or_high],
                [yy, yy],
                color=color,
                linewidth=1.6,
                zorder=3,
            )
            ax.plot(
                [or_low_track, or_high_track],
                [yy, yy],
                color=color,
                linewidth=0.8,
                linestyle=(0, (2, 2)),
                zorder=2,
            )
            ax.plot(
                [or_estimate],
                [yy],
                marker=marker_map[model],
                markersize=4.0,
                markerfacecolor=color if filled else SURFACE,
                markeredgecolor=color,
                markeredgewidth=1.0,
                zorder=4,
            )
            label = f"OR {or_estimate:.2f}"
            if row["status"] == "separation_ridge_unreliable":
                label += " (ridge)"
            ax.annotate(
                label,
                xy=(or_estimate, yy),
                xytext=(6, 3),
                textcoords="offset points",
                fontsize=6.3,
                color=INK,
                va="bottom",
                ha="left",
            )
    ax.axvline(1.0, color=MUTED, linewidth=0.8, linestyle=(0, (3, 3)))
    ax.set_xscale("log")
    ax.set_xticks([0.25, 1, 10, 1000, 100000])
    ax.set_xticklabels(["0.25", "1", "10", "1,000", "100,000"], fontsize=6.8)
    ax.set_xlim(0.18, 3000000.0)
    ax.set_ylim(-0.65, 2.6)
    ax.set_yticks([y_base[b] for b in behaviors])
    ax.set_yticklabels(["Vocal", "Heads-up", "Approach"])
    ax.set_xlabel("Call-vs-control odds ratio (log scale; ticks are OR)")
    ax.set_title("Identified call-vs-control contrast", loc="left")
    sci_style.panel_label(ax, "a")

    # Panel B: within-call fidelity slope.
    ax = axes[1]
    panel_axes(ax)
    for behavior in behaviors:
        for model, offset, filled in (
            ("call_only_F_group", -0.13, True),
            ("call_indicator_F_group", 0.13, False),
        ):
            row = effects[
                (effects["behavior"] == behavior)
                & (effects["effect"] == "within_call_fidelity")
                & (effects["model"] == model)
                & (effects["term"] == "fidelity")
            ]
            if row.empty:
                continue
            row = row.iloc[0]
            yy = y_base[behavior] + offset
            color = SERIES[behavior]
            ax.plot(
                [row["ci_low_expid"], row["ci_high_expid"]],
                [yy, yy],
                color=color,
                linewidth=1.6,
                zorder=3,
            )
            ax.plot(
                [row["ci_low_track"], row["ci_high_track"]],
                [yy, yy],
                color=color,
                linewidth=0.8,
                linestyle=(0, (2, 2)),
                zorder=2,
            )
            ax.plot(
                [row["estimate"]],
                [yy],
                marker="o" if filled else "D",
                markersize=4.0,
                markerfacecolor=color if filled else SURFACE,
                markeredgecolor=color,
                markeredgewidth=1.0,
                zorder=4,
            )
            p_value = float(row["p_expid"])
            p_text = "<0.001" if p_value < 0.001 else f"{p_value:.3f}"
            ax.text(
                11.2,
                yy,
                f"{row['estimate']:+.2f} (p={p_text})",
                fontsize=6.3,
                color=INK,
                va="center",
                ha="left",
            )
    ax.axvline(0.0, color=MUTED, linewidth=0.8, linestyle=(0, (3, 3)))
    ax.set_xlim(-5.0, 17.5)
    ax.set_ylim(-0.65, 2.6)
    ax.set_yticks([y_base[b] for b in behaviors])
    ax.set_yticklabels(["Vocal", "Heads-up", "Approach"])
    ax.set_xlabel("Within-call fidelity slope β$_F$ (log-odds per unit F)")
    ax.set_title("Within-call fidelity association", loc="left")
    sci_style.panel_label(ax, "b")

    fig.text(
        0.02,
        0.955,
        "Behavior layer: what is identified after separating call-vs-control from fidelity",
        fontsize=10,
        color=INK,
        ha="left",
    )
    fig.text(
        0.10,
        0.045,
        "a: filled = call indicator + group (no F); open = call indicator + F + group. "
        "Thick bar = expID cluster 95% CI; dashed = playback-track cluster 95% CI. "
        "Approach controls are all zero (structural separation), so its finite ridge OR is not identified.\n"
        "b: filled = call-only model (139 trials); open = call-indicator + F + group. "
        "Vocal is negative and non-significant; heads-up/approach are weak positive tendencies, not proven fidelity effects.",
        fontsize=6.4,
        color=MUTED,
        ha="left",
        va="bottom",
    )
    fig.savefig(FIG / "F_behavior_effects.pdf", **sci_style.SAVEFIG)
    plt.close(fig)


def main():
    common.ensure_dirs()
    figure_f5()
    figure_f6()
    figure_behavior()
    print("Wrote:")
    for name in ("F5_v2.pdf", "F6_v2.pdf", "F_behavior_effects.pdf"):
        print(" ", FIG / name)


if __name__ == "__main__":
    main()
