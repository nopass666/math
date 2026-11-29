"""Q3-C Part A -- playback-track cluster sensitivity for the Q3 estimates.

Why: the 139 call trials are produced by only 28 playback tracks (up to 10
trials per track).  The original Q3 analysis clusters at the trial level
(expID), which treats those trials as independent.  This script recomputes the
key Q3 estimates under a track-cluster bootstrap (resample tracks with
replacement, keep every trial belonging to a drawn track) and compares with an
independently recomputed expID-cluster bootstrap.

Design note (important): PlaybackTrack == "control" for all 139 control rows,
i.e. the control arm carries no track identifier.  A pure track resample of the
control arm is therefore not identifiable.  The primary track design used here
resamples the 28 call tracks and carries each drawn track's call trials *and
their matched control trials* (the expID pairing), so the paired call/control
contrast is preserved.  A secondary design resamples controls i.i.d. (pairing
ignored) and is reported for the rate differences only.

Estimands:
  * response-rate difference (call - control) for any / headsup / vocal / approach
  * pooled Type odds ratio (any response), model A of q3_response.py
  * P(no response combination HU0_VO0_AP0) in the call and control arms

Outputs (all under q3_work/analysis/):
  q3_track_inventory.csv
  q3_track_dates.csv
  q3_cluster_sensitivity.csv
  figures/F_cluster_sensitivity.pdf

Fixed seeds; every plotted number is read back from the CSV.
"""

from __future__ import annotations

import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import chi2 as chi2_dist

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]                       # .../math
DATA = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data02_AfricanPenguins_playbacks_data.csv"
OUT = ROOT / "q3_work" / "analysis"
FIG = OUT / "figures"

SEED_EXPID = 20261129
SEED_TRACK = 20261130
SEED_UNPAIRED = 20261131
SEED_TRACK_OR = 20261132

BEHAVIOURS = {
    "any": "ResponseYesNo",
    "headsup": "HeadsUpYesNo",
    "vocal": "VocalYesNo",
    "approach": "ApproachYesNo",
}
BEHAVIOUR_LABEL = {
    "any": "Any response",
    "headsup": "Heads-up",
    "vocal": "Vocalisation",
    "approach": "Approach",
}
FORMULA = (
    "ResponseYesNo ~ C(Type, Treatment(reference='control')) + "
    "C(Context, Treatment(reference='after')) + Distance + Npenguins"
)

# Validated categorical palette (dataviz skill, light mode):
# blue #257de0 / orange #f47230, both single- and all-pair safe.
BLUE = "#257de0"
ORANGE = "#f47230"
GREY = "#6b6b6b"
INK = "#191919"


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
def load_pairs():
    df = pd.read_csv(DATA)
    assert df.shape[0] == 278, df.shape
    assert df["expID"].nunique() == 139
    assert (df.groupby("expID").size() == 2).all()
    call = df[df["Type"] == "call"].set_index("expID").sort_index().copy()
    ctrl = df[df["Type"] == "control"].set_index("expID").sort_index().copy()
    assert np.array_equal(call.index.to_numpy(), ctrl.index.to_numpy())
    # Outcomes are the YesNo flags only.  Latency non-missing is never used to
    # define a response (Q3-A audit: the shipped latency table accidentally
    # counted 5 approach and 2 vocal non-responders).
    # ResponseYesNo must be the union of the three behaviours (combo analysis
    # uses HU/VO/AP while the rate analysis uses ResponseYesNo).
    union = (
        (df["HeadsUpYesNo"] == 1) | (df["VocalYesNo"] == 1) | (df["ApproachYesNo"] == 1)
    ).astype(int)
    assert np.array_equal(union.to_numpy(), df["ResponseYesNo"].to_numpy())
    return df, call, ctrl


def build_structures(call, ctrl):
    ids = call.index.to_numpy()
    tracks = sorted(call["PlaybackTrack"].unique())
    assert "control" not in tracks
    tcode = call["PlaybackTrack"].map({t: i for i, t in enumerate(tracks)}).to_numpy()
    members = [np.where(tcode == k)[0] for k in range(len(tracks))]
    assert sum(len(m) for m in members) == len(ids)

    y_call = {b: call[col].to_numpy().astype(float) for b, col in BEHAVIOURS.items()}
    y_ctrl = {b: ctrl[col].to_numpy().astype(float) for b, col in BEHAVIOURS.items()}
    none_call = (
        (call["HeadsUpYesNo"] == 0)
        & (call["VocalYesNo"] == 0)
        & (call["ApproachYesNo"] == 0)
    ).to_numpy().astype(float)
    none_ctrl = (
        (ctrl["HeadsUpYesNo"] == 0)
        & (ctrl["VocalYesNo"] == 0)
        & (ctrl["ApproachYesNo"] == 0)
    ).to_numpy().astype(float)
    return ids, tracks, members, y_call, y_ctrl, none_call, none_ctrl


def model_frame(call, ctrl, pos_call, pos_ctrl):
    """Pooled two-row-per-expID frame for the Type logit."""
    c = call.iloc[pos_call]
    t = ctrl.iloc[pos_ctrl]
    return pd.DataFrame(
        {
            "expID": np.concatenate(
                [c.index.to_numpy(), t.index.to_numpy()]
            ),
            "ResponseYesNo": np.concatenate(
                [c["ResponseYesNo"].to_numpy(), t["ResponseYesNo"].to_numpy()]
            ).astype(int),
            "Type": np.concatenate(
                [np.full(len(c), "call"), np.full(len(t), "control")]
            ),
            "Context": np.concatenate([c["Context"].to_numpy(), t["Context"].to_numpy()]),
            "Distance": np.concatenate(
                [c["Distance"].to_numpy(), t["Distance"].to_numpy()]
            ).astype(float),
            "Npenguins": np.concatenate(
                [c["Npenguins"].to_numpy(), t["Npenguins"].to_numpy()]
            ).astype(float),
        }
    )


def fit_type_or(frame):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = smf.logit(FORMULA, data=frame).fit(disp=0, maxiter=200)
    key = [k for k in m.params.index if k.startswith("C(Type") and "T.call" in k]
    if len(key) != 1:
        raise RuntimeError(f"cannot identify Type=call term in {list(m.params.index)}")
    return float(np.exp(m.params[key[0]]))


# ---------------------------------------------------------------------------
# bootstraps
# ---------------------------------------------------------------------------
def run_bootstrap(kind, B, call, ctrl, members, y_call, y_ctrl, none_call, none_ctrl,
                  seed):
    """kind in {'expid','track'}; returns dict of B-length arrays."""
    rng = np.random.default_rng(seed)
    n = len(y_call["any"])
    K = len(members)
    out = {f"diff_{b}": np.full(B, np.nan) for b in BEHAVIOURS}
    out["p_none_call"] = np.full(B, np.nan)
    out["p_none_ctrl"] = np.full(B, np.nan)
    out["or_type"] = np.full(B, np.nan)
    out["rate_call_any"] = np.full(B, np.nan)
    out["rate_ctrl_any"] = np.full(B, np.nan)
    fails = []

    for b in range(B):
        if kind == "expid":
            pos = rng.integers(0, n, n)
        else:
            picks = rng.integers(0, K, K)
            pos = np.concatenate([members[k] for k in picks])
        for beh in BEHAVIOURS:
            out[f"diff_{beh}"][b] = y_call[beh][pos].mean() - y_ctrl[beh][pos].mean()
        out["p_none_call"][b] = none_call[pos].mean()
        out["p_none_ctrl"][b] = none_ctrl[pos].mean()
        out["rate_call_any"][b] = y_call["any"][pos].mean()
        out["rate_ctrl_any"][b] = y_ctrl["any"][pos].mean()
        try:
            out["or_type"][b] = fit_type_or(model_frame(call, ctrl, pos, pos))
        except Exception as exc:  # separation / non-convergence: leave NaN
            fails.append(f"{type(exc).__name__}: {exc}")
    if fails:
        print(f"  [{kind}] {len(fails)}/{B} OR replicates not estimable; "
              f"first: {fails[0][:180]}")
    return out


def run_track_unpaired(B, call, ctrl, members, y_call, y_ctrl, none_call, none_ctrl, seed):
    """Call arm: resample tracks. Control arm: i.i.d. trial resample (pairing ignored)."""
    rng = np.random.default_rng(seed)
    n = len(y_call["any"])
    K = len(members)
    out = {f"diff_{b}": np.full(B, np.nan) for b in BEHAVIOURS}
    for b in range(B):
        picks = rng.integers(0, K, K)
        pos_c = np.concatenate([members[k] for k in picks])
        pos_t = rng.integers(0, n, n)
        for beh in BEHAVIOURS:
            out[f"diff_{beh}"][b] = y_call[beh][pos_c].mean() - y_ctrl[beh][pos_t].mean()
    return out


# ---------------------------------------------------------------------------
# summaries
# ---------------------------------------------------------------------------
def pct_ci(x, lo=2.5, hi=97.5):
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan"), float("nan")
    return float(np.percentile(x, lo)), float(np.percentile(x, hi))


def log_pct_ci(x):
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan"), float("nan")
    lg = np.log(x)
    return float(np.exp(np.percentile(lg, 2.5))), float(np.exp(np.percentile(lg, 97.5)))


def summarize(point, boot_e, boot_t, boot_u, log_scale=False,
              n_pairs=139, n_tracks=28):
    if log_scale:
        ve = np.var(np.log(boot_e[np.isfinite(boot_e)]), ddof=1)
        vt = np.var(np.log(boot_t[np.isfinite(boot_t)]), ddof=1)
        ei = log_pct_ci(boot_e)
        ti = log_pct_ci(boot_t)
        ui = log_pct_ci(boot_u)
    else:
        ve = float(np.var(boot_e[np.isfinite(boot_e)], ddof=1))
        vt = float(np.var(boot_t[np.isfinite(boot_t)], ddof=1))
        ei, ti, ui = pct_ci(boot_e), pct_ci(boot_t), pct_ci(boot_u)
    de = vt / ve
    # Approximate 95% interval for the design effect, driven by the uncertainty
    # of the 28-cluster between-track variance (chi-square with 27 df).  The
    # denominator (139 pairs) is much more precise and is ignored here.
    df_de = float(n_tracks - 1)
    de_lo = de * df_de / chi2_dist.ppf(0.975, df_de)
    de_hi = de * df_de / chi2_dist.ppf(0.025, df_de)
    return {
        "expID_ci_low": ei[0], "expID_ci_high": ei[1],
        "track_ci_low": ti[0], "track_ci_high": ti[1],
        "track_unpaired_ci_low": ui[0] if np.isfinite(boot_u).any() else np.nan,
        "track_unpaired_ci_high": ui[1] if np.isfinite(boot_u).any() else np.nan,
        "sd_expID": float(np.sqrt(ve)), "sd_track": float(np.sqrt(vt)),
        "design_effect": de,
        "design_effect_ci_low": de_lo,
        "design_effect_ci_high": de_hi,
        "n_eff_tracks": n_tracks / de, "n_eff_pairs": n_pairs / de,
        "n_pairs_used": n_pairs, "n_tracks_used": n_tracks,
        "n_valid_expID": int(np.isfinite(boot_e).sum()),
        "n_valid_track": int(np.isfinite(boot_t).sum()),
    }


# ---------------------------------------------------------------------------
# inventory
# ---------------------------------------------------------------------------
def track_inventory(df):
    call = df[df["Type"] == "call"]
    ctrl = df[df["Type"] == "control"]
    rows = []
    for trk, g in call.groupby("PlaybackTrack", sort=True):
        rows.append(
            {
                "group": trk,
                "arm": "call",
                "stimulus_call_type": g["CallType"].iloc[0],
                "n_trials": len(g),
                "n_pairs": len(g),  # each call trial has exactly one matched control
                "n_dates": g["Date"].nunique(),
                "first_date": g["Date_iso"].min().date().isoformat(),
                "last_date": g["Date_iso"].max().date().isoformat(),
                "dates": ";".join(sorted(g["Date_iso"].dt.date.astype(str).unique())),
                "n_contexts": g["Context"].nunique(),
                "contexts": ";".join(sorted(g["Context"].unique())),
                "n_distances": g["Distance"].nunique(),
                "distances_m": ";".join(str(int(x)) for x in sorted(g["Distance"].unique())),
                "resp_any_n": int(g["ResponseYesNo"].sum()),
                "resp_any_rate": float(g["ResponseYesNo"].mean()),
                "resp_vocal_n": int(g["VocalYesNo"].sum()),
                "resp_headsup_n": int(g["HeadsUpYesNo"].sum()),
                "resp_approach_n": int(g["ApproachYesNo"].sum()),
            }
        )
    rows.append(
        {
            "group": "ALL_CALL",
            "arm": "call",
            "stimulus_call_type": "all",
            "n_trials": len(call),
            "n_pairs": len(call),
            "n_dates": call["Date"].nunique(),
            "first_date": call["Date_iso"].min().date().isoformat(),
            "last_date": call["Date_iso"].max().date().isoformat(),
            "dates": "",
            "n_contexts": call["Context"].nunique(),
            "contexts": ";".join(sorted(call["Context"].unique())),
            "n_distances": call["Distance"].nunique(),
            "distances_m": "",
            "resp_any_n": int(call["ResponseYesNo"].sum()),
            "resp_any_rate": float(call["ResponseYesNo"].mean()),
            "resp_vocal_n": int(call["VocalYesNo"].sum()),
            "resp_headsup_n": int(call["HeadsUpYesNo"].sum()),
            "resp_approach_n": int(call["ApproachYesNo"].sum()),
        }
    )
    rows.append(
        {
            "group": "control",
            "arm": "control",
            "stimulus_call_type": "control",
            "n_trials": len(ctrl),
            "n_pairs": len(ctrl),
            "n_dates": ctrl["Date"].nunique(),
            "first_date": ctrl["Date_iso"].min().date().isoformat(),
            "last_date": ctrl["Date_iso"].max().date().isoformat(),
            "dates": "",
            "n_contexts": ctrl["Context"].nunique(),
            "contexts": ";".join(sorted(ctrl["Context"].unique())),
            "n_distances": ctrl["Distance"].nunique(),
            "distances_m": "",
            "resp_any_n": int(ctrl["ResponseYesNo"].sum()),
            "resp_any_rate": float(ctrl["ResponseYesNo"].mean()),
            "resp_vocal_n": int(ctrl["VocalYesNo"].sum()),
            "resp_headsup_n": int(ctrl["HeadsUpYesNo"].sum()),
            "resp_approach_n": int(ctrl["ApproachYesNo"].sum()),
        }
    )
    inv = pd.DataFrame(rows)
    # date confound flags for real tracks
    inv["single_date_track"] = np.where(inv["arm"] == "call",
                                        (inv["n_dates"] == 1).astype(int), np.nan)
    return inv


def date_inventory(df):
    call = df[df["Type"] == "call"]
    rows = []
    for date, g in call.groupby("Date_iso", sort=True):
        n_ctrl_date = int(((df["Type"] == "control") & (df["Date_iso"] == date)).sum())
        rows.append(
            {
                "date": date.date().isoformat(),
                "n_call_trials": len(g),
                "n_control_trials": n_ctrl_date,
                "n_tracks": g["PlaybackTrack"].nunique(),
                "tracks": ";".join(sorted(g["PlaybackTrack"].unique())),
                "n_call_types": g["CallType"].nunique(),
                "call_types": ";".join(sorted(g["CallType"].unique())),
                "n_contexts": g["Context"].nunique(),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# figure
# ---------------------------------------------------------------------------
def setup_mpl():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "legend.frameon": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.6,
            "axes.axisbelow": True,
            "axes.edgecolor": "#4d4d4d",
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": "#4d4d4d",
            "ytick.color": "#4d4d4d",
        }
    )
    return plt


def make_figure(sens):
    plt = setup_mpl()
    import matplotlib.gridspec as gridspec
    from matplotlib.ticker import NullLocator

    s = sens.set_index("estimand")
    fig = plt.figure(figsize=(11.0, 6.6))
    gs = gridspec.GridSpec(
        2, 2, width_ratios=[1.35, 1.0], height_ratios=[0.9, 1.25],
        wspace=0.42, hspace=0.55, figure=fig,
    )
    axA = fig.add_subplot(gs[:, 0])
    axB = fig.add_subplot(gs[0, 1])
    axC = fig.add_subplot(gs[1, 1])

    # ---- (a) response-rate differences -------------------------------------
    est = [
        ("response_rate_diff_any", "Any response"),
        ("response_rate_diff_headsup", "Heads-up"),
        ("response_rate_diff_vocal", "Vocalisation"),
        ("response_rate_diff_approach", "Approach"),
    ]
    y = np.arange(len(est))[::-1].astype(float)
    for i, (key, lab) in enumerate(est):
        r = s.loc[key]
        yy = y[i]
        axA.errorbar(
            r["point"], yy + 0.14,
            xerr=[[r["point"] - r["expID_ci_low"]], [r["expID_ci_high"] - r["point"]]],
            fmt="o", color=BLUE, ms=6.5, lw=1.7, capsize=3.2,
            markeredgecolor="white", markeredgewidth=0.9, zorder=3,
            label="expID cluster (n = 139 pairs)" if i == 0 else None,
        )
        axA.errorbar(
            r["point"], yy - 0.14,
            xerr=[[r["point"] - r["track_ci_low"]], [r["track_ci_high"] - r["point"]]],
            fmt="s", color=ORANGE, ms=5.8, lw=1.7, capsize=3.2,
            markeredgecolor="white", markeredgewidth=0.9, zorder=3,
            label="track cluster (n = 28 tracks)" if i == 0 else None,
        )
        axA.text(
            0.785, yy, f"{r['point']:.2f}", ha="right", va="center",
            fontsize=8, color=INK,
        )
    axA.axvline(0, color=GREY, lw=0.9, ls="--", zorder=1)
    axA.set_yticks(y)
    axA.set_yticklabels([lab for _, lab in est])
    axA.set_xlim(-0.02, 0.80)
    axA.set_xlabel("Response-rate difference (call $-$ control)")
    axA.set_title("(a) Response-rate differences: expID vs track cluster")
    axA.legend(loc="lower right", handletextpad=0.4, borderaxespad=0.2)
    axA.grid(axis="y", visible=False)

    # ---- (b) pooled Type OR ------------------------------------------------
    r = s.loc["pooled_type_or_any"]
    rows = [
        ("expID bootstrap", r["expID_ci_low"], r["expID_ci_high"], BLUE, "o", True, 3.0),
        ("expID robust Wald", r["wald_expID_ci_low"], r["wald_expID_ci_high"], BLUE, "D", False, 2.0),
        ("track bootstrap", r["track_ci_low"], r["track_ci_high"], ORANGE, "s", True, 1.0),
        ("track robust Wald", r["wald_track_ci_low"], r["wald_track_ci_high"], ORANGE, "D", False, 0.0),
    ]
    for lab, lo, hi, col, mk, filled, yy in rows:
        axB.errorbar(
            [r["point"]], [yy],
            xerr=[[r["point"] - lo], [hi - r["point"]]],
            fmt=mk, color=col, ms=5.5, lw=1.6, capsize=3,
            markeredgecolor="white" if filled else col, markeredgewidth=0.8,
            markerfacecolor=col if filled else "white", zorder=3,
        )
    axB.axvline(1, color=GREY, lw=0.9, ls="--", zorder=1)
    axB.set_xscale("log")
    max_hi = max(hi for _, _, hi, *_ in rows)
    axB.set_xlim(3.0, max(60.0, max_hi * 1.15))
    axB.set_xticks([5, 10, 20, 50])
    axB.set_xticklabels(["5", "10", "20", "50"])
    axB.xaxis.set_minor_locator(NullLocator())
    axB.text(
        0.02, 0.06, f"OR = {r['point']:.1f}; filled = bootstrap, open = Wald",
        transform=axB.transAxes, fontsize=6.8, color=INK, ha="left", va="bottom",
    )
    axB.set_yticks([3, 2, 1, 0])
    axB.set_yticklabels([lab for lab, *_ in rows])
    axB.set_ylim(-0.7, 3.7)
    axB.set_xlabel("Odds ratio, call vs control (log scale)")
    axB.set_title("(b) Pooled Type OR (any response)")
    axB.grid(axis="y", visible=False)

    # ---- (c) design effect -------------------------------------------------
    order = [
        ("response_rate_diff_any", "Any resp. diff"),
        ("response_rate_diff_headsup", "Heads-up diff"),
        ("response_rate_diff_vocal", "Vocal diff"),
        ("response_rate_diff_approach", "Approach diff"),
        ("pooled_type_or_any", "Pooled Type OR"),
        ("p_none_call", "P(no response), call"),
        ("p_none_control", "P(no response), control"),
    ]
    yy = np.arange(len(order))[::-1].astype(float)
    de = np.array([s.loc[k, "design_effect"] for k, _ in order])
    de_lo = np.array([s.loc[k, "design_effect_ci_low"] for k, _ in order])
    de_hi = np.array([s.loc[k, "design_effect_ci_high"] for k, _ in order])
    axC.errorbar(
        de, yy, xerr=[de - de_lo, de_hi - de],
        fmt="o", color=BLUE, ms=6.5, lw=1.4, capsize=3,
        markeredgecolor="white", markeredgewidth=1.0, zorder=3,
    )
    axC.axvline(1, color=GREY, lw=0.9, ls="--", zorder=1)
    for val, val_hi, y0, (key, _) in zip(de, de_hi, yy, order):
        if key in ("response_rate_diff_any", "pooled_type_or_any"):
            axC.text(
                val_hi * 1.07, y0, f"DE {val:.2f}",
                ha="left", va="center", fontsize=7.4, color=INK,
            )
    lo = min(0.30, de_lo.min() * 0.80)
    hi = max(2.3, de_hi.max() * 1.15)
    axC.set_xscale("log")
    axC.set_xlim(lo, hi)
    ticks_c = [t for t in (0.3, 0.5, 1.0, 2.0) if lo < t < hi]
    axC.set_xticks(ticks_c)
    axC.set_xticklabels([f"{t:g}" for t in ticks_c])
    axC.xaxis.set_minor_locator(NullLocator())
    axC.set_yticks(yy)
    axC.set_yticklabels([lab for _, lab in order])
    axC.set_ylim(-0.6, len(order) - 0.4)
    axC.set_xlabel("Design effect = Var$_{track}$ / Var$_{expID}$  (log scale)")
    axC.set_title("(c) Design effect and effective number of tracks")
    axC.grid(axis="y", visible=False)

    fig.suptitle(
        "Track-level clustering is modest, but the control arm has no track ID",
        fontsize=10.5, color=INK, y=0.985,
    )
    fig.savefig(FIG / "F_cluster_sensitivity.pdf", format="pdf",
                bbox_inches="tight", metadata={"Creator": "matplotlib"})
    plt.close(fig)
    print("[fig] wrote", FIG / "F_cluster_sensitivity.pdf")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="B=150 for a smoke test")
    args = ap.parse_args()
    B = 150 if args.quick else 2000

    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    df, call, ctrl = load_pairs()
    df["Date_iso"] = pd.to_datetime(df["Date"], format="%d/%m/%Y")
    call["Date_iso"] = pd.to_datetime(call["Date"], format="%d/%m/%Y")
    ctrl["Date_iso"] = pd.to_datetime(ctrl["Date"], format="%d/%m/%Y")

    ids, tracks, members, y_call, y_ctrl, none_call, none_ctrl = build_structures(call, ctrl)
    print(f"pairs={len(ids)}  call tracks={len(tracks)}  "
          f"trials/track min={min(len(m) for m in members)} max={max(len(m) for m in members)}")

    # --- pair-level balance: call and control are not always at the same distance
    dist_diff = (call["Distance"] - ctrl["Distance"]).to_numpy()
    npeng_diff = (call["Npenguins"] - ctrl["Npenguins"]).to_numpy()
    ctx_diff = call["Context"].to_numpy() != ctrl["Context"].to_numpy()
    pair_balance = pd.DataFrame({
        "expID": ids,
        "PlaybackTrack": call["PlaybackTrack"].to_numpy(),
        "Date": call["Date"].to_numpy(),
        "Context_call": call["Context"].to_numpy(),
        "Context_control": ctrl["Context"].to_numpy(),
        "context_mismatch": ctx_diff.astype(int),
        "Distance_call": call["Distance"].to_numpy(),
        "Distance_control": ctrl["Distance"].to_numpy(),
        "distance_diff": dist_diff,
        "abs_distance_diff": np.abs(dist_diff),
        "Npenguins_call": call["Npenguins"].to_numpy(),
        "Npenguins_control": ctrl["Npenguins"].to_numpy(),
        "npenguins_diff": npeng_diff,
        "resp_any_call": y_call["any"].astype(int),
        "resp_any_control": y_ctrl["any"].astype(int),
        "resp_vocal_call": y_call["vocal"].astype(int),
        "resp_vocal_control": y_ctrl["vocal"].astype(int),
        "distance_matched": (dist_diff == 0).astype(int),
    })
    pair_balance.to_csv(OUT / "q3_pair_balance.csv", index=False)
    print("[table] wrote", OUT / "q3_pair_balance.csv")
    n_dm = int((dist_diff == 0).sum())
    print(f"  distance mismatch {len(ids)-n_dm}/{len(ids)}; median |diff| "
          f"{np.median(np.abs(dist_diff)):.0f} m; max {np.abs(dist_diff).max():.0f} m; "
          f"Npenguins mismatch {int((npeng_diff != 0).sum())}; "
          f"context mismatch {int(ctx_diff.sum())}; matched pairs {n_dm}")

    # point estimates
    point = {}
    for beh in BEHAVIOURS:
        point[f"response_rate_diff_{beh}"] = float(
            y_call[beh].mean() - y_ctrl[beh].mean()
        )
    point["p_none_call"] = float(none_call.mean())
    point["p_none_control"] = float(none_ctrl.mean())
    frame_full = model_frame(call, ctrl, np.arange(len(ids)), np.arange(len(ids)))
    point["pooled_type_or_any"] = fit_type_or(frame_full)

    # analytic cluster-robust Wald CI for the OR (validation anchor)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mfull = smf.logit(FORMULA, data=frame_full).fit(
            cov_type="cluster", cov_kwds={"groups": frame_full["expID"].to_numpy()}, disp=0
        )
    key = [k for k in mfull.params.index if k.startswith("C(Type") and "T.call" in k][0]
    wald = mfull.conf_int().loc[key]
    wald_low, wald_high = float(np.exp(wald.iloc[0])), float(np.exp(wald.iloc[1]))
    bse_exp = float(mfull.bse[key])

    # analytic track-robust Wald, same model: both rows of a pair share the
    # track of their call trial (the only feasible track assignment for controls)
    tcode = call["PlaybackTrack"].map({t: i for i, t in enumerate(tracks)}).to_numpy()
    groups_track = np.concatenate([tcode, tcode])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mtrk = smf.logit(FORMULA, data=frame_full).fit(
            cov_type="cluster", cov_kwds={"groups": groups_track}, disp=0
        )
    wald_t = mtrk.conf_int().loc[key]
    wald_trk_low, wald_trk_high = float(np.exp(wald_t.iloc[0])), float(np.exp(wald_t.iloc[1]))
    bse_trk = float(mtrk.bse[key])
    de_wald = (bse_trk / bse_exp) ** 2
    print(f"  analytic Wald expID [{wald_low:.3f}, {wald_high:.3f}]  "
          f"track [{wald_trk_low:.3f}, {wald_trk_high:.3f}]  DE_wald={de_wald:.3f}")

    print("\nPoint estimates")
    for k, v in point.items():
        print(f"  {k:32s} {v:.6f}")

    print(f"\nBootstrap expID (B={B}) ...")
    be = run_bootstrap("expid", B, call, ctrl, members, y_call, y_ctrl,
                       none_call, none_ctrl, SEED_EXPID)
    print(f"Bootstrap track (B={B}) ...")
    bt = run_bootstrap("track", B, call, ctrl, members, y_call, y_ctrl,
                       none_call, none_ctrl, SEED_TRACK)
    print(f"Bootstrap track + iid control (B={B}) ...")
    bu = run_track_unpaired(B, call, ctrl, members, y_call, y_ctrl,
                            none_call, none_ctrl, SEED_UNPAIRED)

    specs = [
        ("response_rate_diff_any", "response_rate_diff_any", "diff_any", "difference", False,
         "Any response (ResponseYesNo); paired call-control difference."),
        ("response_rate_diff_headsup", "response_rate_diff_headsup", "diff_headsup", "difference", False,
         "Heads-up (HeadsUpYesNo)."),
        ("response_rate_diff_vocal", "response_rate_diff_vocal", "diff_vocal", "difference", False,
         "Vocalisation (VocalYesNo); 4 rows where VocalYesNo=0 but VocalNcalls>0 are kept as non-vocal per the original definition."),
        ("response_rate_diff_approach", "response_rate_diff_approach", "diff_approach", "difference", False,
         "Approach (ApproachYesNo); control arm 0/139, so the difference equals the call rate."),
        ("pooled_type_or_any", "pooled_type_or_any", "or_type", "odds_ratio", True,
         "Model A of q3_response.py: ResponseYesNo ~ Type + Context + Distance + Npenguins; expID is the trial unit."),
        ("p_none_call", "p_none_call", "p_none_call", "probability", False,
         "P(HU0,VO0,AP0) among call trials; complement of any-response rate."),
        ("p_none_control", "p_none_control", "p_none_ctrl", "probability", False,
         "P(HU0,VO0,AP0) among control trials. Control rows all carry PlaybackTrack='control', so this track CI assumes controls inherit their paired call trial's track."),
    ]
    rows = []
    for estimand, pkey, bkey, scale, logscale, note in specs:
        summ = summarize(point[pkey], be[bkey], bt[bkey],
                         bu[bkey] if bkey in bu else np.array([np.nan]),
                         log_scale=logscale)
        if estimand == "pooled_type_or_any" and min(
            summ["n_valid_expID"], summ["n_valid_track"]
        ) < 0.95 * B:
            raise RuntimeError(
                "Too many non-estimable OR replicates: "
                f"expID {summ['n_valid_expID']}/{B}, track {summ['n_valid_track']}/{B}"
            )
        note2 = note
        if estimand == "pooled_type_or_any":
            note2 += f" Analytic cluster-robust Wald CI [{wald_low:.3f}, {wald_high:.3f}] given for comparison."
        rows.append(
            {
                "estimand": estimand,
                "scale": scale,
                "point": point[pkey],
                **summ,
                "wald_expID_ci_low": wald_low if estimand == "pooled_type_or_any" else np.nan,
                "wald_expID_ci_high": wald_high if estimand == "pooled_type_or_any" else np.nan,
                "wald_track_ci_low": wald_trk_low if estimand == "pooled_type_or_any" else np.nan,
                "wald_track_ci_high": wald_trk_high if estimand == "pooled_type_or_any" else np.nan,
                "design_effect_wald": de_wald if estimand == "pooled_type_or_any" else np.nan,
                "B_expID": B,
                "B_track": B,
                "n_clusters_expID": len(ids),
                "n_clusters_track": len(tracks),
                "notes": note2,
            }
        )
    # --- distance-matched sensitivity (Q3-A audit: 90/139 pairs differ in distance)
    msk = dist_diff == 0
    call_m = call.iloc[np.where(msk)[0]]
    ctrl_m = ctrl.iloc[np.where(msk)[0]]
    tracks_m = sorted(call_m["PlaybackTrack"].unique())
    tcode_m = call_m["PlaybackTrack"].map(
        {t: i for i, t in enumerate(tracks_m)}
    ).to_numpy()
    members_m = [np.where(tcode_m == k)[0] for k in range(len(tracks_m))]
    y_call_m = {b: y_call[b][msk] for b in BEHAVIOURS}
    y_ctrl_m = {b: y_ctrl[b][msk] for b in BEHAVIOURS}
    none_call_m, none_ctrl_m = none_call[msk], none_ctrl[msk]
    point_m = {
        f"response_rate_diff_{b}": float(y_call_m[b].mean() - y_ctrl_m[b].mean())
        for b in BEHAVIOURS
    }
    point_m["p_none_call"] = float(none_call_m.mean())
    or_m_ok = True
    try:
        frame_m = model_frame(call_m, ctrl_m, np.arange(len(call_m)), np.arange(len(call_m)))
        point_m["pooled_type_or_any"] = fit_type_or(frame_m)
    except Exception as exc:
        point_m["pooled_type_or_any"] = np.nan
        or_m_ok = False
        print("  [warn] distance-matched OR not estimable:", exc)
    print(f"Distance-matched subset: {len(call_m)} pairs, {len(tracks_m)} tracks")
    print(f"Bootstrap distance-matched expID (B={B}) ...")
    be_m = run_bootstrap("expid", B, call_m, ctrl_m, members_m, y_call_m, y_ctrl_m,
                         none_call_m, none_ctrl_m, SEED_EXPID + 101)
    print(f"Bootstrap distance-matched track (B={B}) ...")
    bt_m = run_bootstrap("track", B, call_m, ctrl_m, members_m, y_call_m, y_ctrl_m,
                         none_call_m, none_ctrl_m, SEED_TRACK + 101)

    matched_specs = [
        ("response_rate_diff_any__distance_matched", "response_rate_diff_any", "diff_any",
         "difference", False),
        ("response_rate_diff_headsup__distance_matched", "response_rate_diff_headsup",
         "diff_headsup", "difference", False),
        ("response_rate_diff_vocal__distance_matched", "response_rate_diff_vocal",
         "diff_vocal", "difference", False),
        ("response_rate_diff_approach__distance_matched", "response_rate_diff_approach",
         "diff_approach", "difference", False),
        ("p_none_call__distance_matched", "p_none_call", "p_none_call",
         "probability", False),
    ]
    if or_m_ok:
        matched_specs.append(
            ("pooled_type_or_any__distance_matched", "pooled_type_or_any", "or_type",
             "odds_ratio", True)
        )
    for est, pkey, bkey, scale, logscale in matched_specs:
        summ = summarize(point_m[pkey], be_m[bkey], bt_m[bkey], np.array([np.nan]),
                         log_scale=logscale, n_pairs=len(call_m), n_tracks=len(tracks_m))
        note_m = (
            f"Distance-matched sensitivity: {len(call_m)}/{len(ids)} pairs with identical "
            f"call and control distance; {len(tracks_m)} tracks. Descriptive, not the "
            "primary estimand; distance differs in the other pairs."
        )
        rows.append({
            "estimand": est, "scale": scale, "point": point_m[pkey], **summ,
            "wald_expID_ci_low": np.nan, "wald_expID_ci_high": np.nan,
            "wald_track_ci_low": np.nan, "wald_track_ci_high": np.nan,
            "design_effect_wald": np.nan,
            "B_expID": B, "B_track": B,
            "n_clusters_expID": len(call_m), "n_clusters_track": len(tracks_m),
            "notes": note_m,
        })

    sens = pd.DataFrame(rows)
    sens.to_csv(OUT / "q3_cluster_sensitivity.csv", index=False)
    print("\n[table] wrote", OUT / "q3_cluster_sensitivity.csv")
    with pd.option_context("display.width", 220):
        print(sens[["estimand", "point", "expID_ci_low", "expID_ci_high",
                    "track_ci_low", "track_ci_high", "design_effect",
                    "n_eff_tracks"]].to_string(index=False))

    # inventories
    inv = track_inventory(df)
    inv.to_csv(OUT / "q3_track_inventory.csv", index=False)
    print("[table] wrote", OUT / "q3_track_inventory.csv")
    dts = date_inventory(df)
    dts.to_csv(OUT / "q3_track_dates.csv", index=False)
    print("[table] wrote", OUT / "q3_track_dates.csv")

    # console summary of the date confound
    print("\nTracks: ", len(tracks), " call tracks + 1 control label")
    print("trials per track:", pd.Series([len(m) for m in members]).describe().to_dict())
    n_single = int(sum(1 for m in members if call.iloc[m]["Date"].nunique() == 1))
    n_in_single = int(sum(len(m) for m in members
                          if call.iloc[m]["Date"].nunique() == 1))
    print(f"single-date tracks: {n_single}; call trials inside them: {n_in_single}/{len(ids)}")
    print("tracks per date:", dts["n_tracks"].describe().to_dict())

    make_figure(sens)


if __name__ == "__main__":
    main()
