"""Q4 v2 analysis: communication-effectiveness index rebuilt on the corrected
Q2 v2 acoustic model and Q3 v2 response model, restricted to the 5-200 m
playback support.

Run with:
    C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py

All outputs go to q4_work/analysis/.  No tracked file is modified.

Inputs (read-only):
    q2_work/model_v2/q2_distance_table_v2.csv
    q2_work/model_v2/q2_selected_parameters_v2.csv
    q2_work/model_v2/q2_model_form_distances_v2.csv
    q2_work/model_v2/q2_profile_k_detail.csv
    q2_work/model_v2/q2_composite_v2.csv
    q3_work/fix/q3_presp_v2.csv
    ex1_work/analysis/q1_information.csv
    2026APMCM_C_Q1Q3/data/derived/q2_fit.csv, q3_presp.csv (old Q4 inputs,
        comparison only)
    2026APMCM_C_Q1Q3/data/raw/Data03-11_*.csv (family-level acoustic
        correlations, for the weighting sensitivity)

Method summary
--------------
E(d,c) = F(d) * P(d,c), an index (not a probability).
F(d)   = Q2 v2 logistic4 point curve, F = L + (U-L)/(1+exp(k(d-d50))).
F band = pointwise min/max over (i) every k-profile refit inside the 95%
         profile and (ii) the distinct model forms logistic4, hill4, weibull4,
         logistic3_anchor.  This is a plausibility envelope, not a CI.
P(d)   = Q3 v2 context="all" response probability (context-free logit,
         Npenguins=8); P_low/P_high = its 2.5/97.5 percentile bootstrap CI.
E band = F_low*P_low to F_high*P_high, an outer envelope, not a joint CI.
Radius = largest root of E(d)=threshold on 5<=d<=200 m.

Fixed seed: 20261128 + sum(ord(call_type + "logistic4")) for the weighted
logistic fits, identical to Q2 v2.  No Monte Carlo is run here; the Q3 CI is
read from q3_presp_v2.csv.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
Q2 = ROOT / "q2_work" / "model_v2"
Q3 = ROOT / "q3_work" / "fix"
EX1 = ROOT / "ex1_work" / "analysis"
DERIVED = ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
FIG = HERE / "figures"
FIG.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(Q2))
import q2_v2_common as q2common  # corrected Q2 v2 helpers

CALLS = ["flat", "mod", "tv"]
CALL_LABEL = {"flat": "Flat call", "mod": "Modulated call", "tv": "Two-voice call"}
THRESHOLDS = [0.5, 0.6, 0.7]
DECAYS = [0, 5, 10, 20]  # percent
N_VALUES = [3, 8, 15]
Q_VALUES = [0.3, 0.5, 0.7, 1.0]
DISTANCES = np.array([5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200], dtype=float)

COLOR = {"flat": "#257de0", "mod": "#f47230", "tv": "#00b894"}
INK = "#191919"
INK2 = "#666666"
GRID = "#dddddd"

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def as_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "1.0"])


def f_logistic4(p: dict, d):
    d = np.asarray(d, dtype=float)
    return p["L"] + (p["U"] - p["L"]) / (
        1.0 + np.exp(np.clip(p["k"] * (d - p["d50"]), -50.0, 50.0))
    )


def f_hill4(p: dict, d):
    d = np.asarray(d, dtype=float)
    ratio = np.clip((d - 4.0) / p["scale"], 0.0, 1e12)
    return p["L"] + (p["U"] - p["L"]) / (1.0 + np.power(ratio, p["b"]))


def f_weibull4(p: dict, d):
    d = np.asarray(d, dtype=float)
    ratio = np.clip((d - 4.0) / p["scale"], 0.0, 1e12)
    return p["L"] + (p["U"] - p["L"]) * np.exp(-np.power(ratio, p["b"]))


def f_logistic3_anchor(p: dict, d):
    d = np.asarray(d, dtype=float)
    return p["L"] + (1.0 - p["L"]) / (
        1.0 + np.exp(np.clip(p["k"] * (d - p["d50"]), -50.0, 50.0))
    )


def f_curve(model: str, p: dict, d):
    if model == "logistic4":
        return f_logistic4(p, d)
    if model == "hill4":
        return f_hill4(p, d)
    if model == "weibull4":
        return f_weibull4(p, d)
    if model in ("logistic3_anchor", "logistic3_upper1"):
        return f_logistic3_anchor(p, d)
    raise ValueError(model)


def build_candidates(ct: str, q2sel: pd.DataFrame, q2forms: pd.DataFrame,
                     q2prof: pd.DataFrame):
    """Primary logistic4 + distinct alternative model forms + profile refits."""
    out = []
    r = q2sel[q2sel["call_type"] == ct].iloc[0]
    out.append({
        "source": "primary logistic4",
        "model": "logistic4",
        "params": {"L": float(r["L"]), "U": float(r["U"]),
                   "d50": float(r["d50_m"]), "k": float(r["k_raw_numeric"])},
    })
    forms = q2forms[(q2forms["call_type"] == ct)
                    & as_bool(q2forms["distinct_curve_family"])
                    & (q2forms["model"] != "logistic4")]  # primary already in
    for _, x in forms.iterrows():
        out.append({"source": f"model form {x['model']}", "model": x["model"],
                    "params": json.loads(x["parameters_json"])})
    prof = q2prof[(q2prof["call_type"] == ct) & as_bool(q2prof["inside_95_profile"])]
    for _, x in prof.iterrows():
        out.append({"source": f"profile k={x['k']:.6g}", "model": "logistic4",
                    "params": json.loads(x["parameters_json"])})
    return out


def envelope(candidates, d):
    vals = np.array([f_curve(c["model"], c["params"], d) for c in candidates])
    return vals.min(axis=0), vals.max(axis=0)


def roots_on_support(g, grid):
    """All sign-change roots of g on grid, largest last."""
    v = np.asarray(g(grid), dtype=float)
    idx = np.where(np.sign(v[:-1]) * np.sign(v[1:]) < 0.0)[0]
    roots = []
    for i in idx:
        try:
            roots.append(float(brentq(lambda x: float(g(x)), grid[i], grid[i + 1],
                                      xtol=1e-10, rtol=1e-12, maxiter=200)))
        except Exception:
            pass
    return sorted(roots)


def effective_radius(g, grid):
    """Largest crossing on the support (index is decreasing by construction)."""
    rr = roots_on_support(g, grid)
    return rr[-1] if rr else np.nan


def radius_status(radius, e_at_5, e_at_200, threshold):
    if np.isfinite(radius):
        return "crossed"
    if e_at_5 < threshold:
        return "not_crossed"
    if e_at_200 > threshold:
        return "beyond_200m"
    return "not_crossed"


def md_table(header, rows):
    out = "| " + " | ".join(header) + " |\n"
    out += "|" + "|".join(["---"] * len(header)) + "|\n"
    for r in rows:
        out += "| " + " | ".join(str(x) for x in r) + " |\n"
    return out


def fmt(x, nd=2):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    return f"{x:.{nd}f}"


# ---------------------------------------------------------------------------
# load inputs
# ---------------------------------------------------------------------------
q2sel = pd.read_csv(Q2 / "q2_selected_parameters_v2.csv")
q2forms = pd.read_csv(Q2 / "q2_model_form_distances_v2.csv")
q2prof = pd.read_csv(Q2 / "q2_profile_k_detail.csv")
q2dist = pd.read_csv(Q2 / "q2_distance_table_v2.csv")
q2comp_ref = pd.read_csv(Q2 / "q2_composite_v2.csv")
q3all = pd.read_csv(Q3 / "q3_presp_v2.csv")
assert set(q3all["context"]) == {"after", "commuting", "searching", "all"}
q3all = q3all[q3all["context"] == "all"].copy()
for ct in CALLS:
    q = q3all[q3all["call_type"] == ct].sort_values("distance_m")
    assert np.allclose(q["distance_m"].to_numpy(), DISTANCES), ct
    assert q["in_support"].astype(str).str.lower().eq("true").all()

# ---------------------------------------------------------------------------
# per-call-type curves and P functions
# ---------------------------------------------------------------------------
PRIMARY = {}
CANDIDATES = {}
P_FUN = {}
for ct in CALLS:
    r = q2sel[q2sel["call_type"] == ct].iloc[0]
    PRIMARY[ct] = {"L": float(r["L"]), "U": float(r["U"]),
                   "d50": float(r["d50_m"]), "k": float(r["k_raw_numeric"])}
    CANDIDATES[ct] = build_candidates(ct, q2sel, q2forms, q2prof)
    q = q3all[q3all["call_type"] == ct].sort_values("distance_m")
    P_FUN[ct] = {
        "point": PchipInterpolator(q["distance_m"].to_numpy(), q["p_resp"].to_numpy()),
        "low": PchipInterpolator(q["distance_m"].to_numpy(), q["ci_low"].to_numpy()),
        "high": PchipInterpolator(q["distance_m"].to_numpy(), q["ci_high"].to_numpy()),
        "table": q,
    }

GRID = np.linspace(5.0, 200.0, 20001)

F_GRID = {}
for ct in CALLS:
    fpt = f_logistic4(PRIMARY[ct], GRID)
    flo, fhi = envelope(CANDIDATES[ct], GRID)
    F_GRID[ct] = {"pt": fpt, "low": flo, "high": fhi}

# ---------------------------------------------------------------------------
# 1. index table on 5-200 m
# ---------------------------------------------------------------------------
rows = []
for ct in CALLS:
    q = P_FUN[ct]["table"]
    fpt = f_logistic4(PRIMARY[ct], DISTANCES)
    flo, fhi = envelope(CANDIDATES[ct], DISTANCES)
    p = q["p_resp"].to_numpy()
    plo = q["ci_low"].to_numpy()
    phi = q["ci_high"].to_numpy()
    for i, d in enumerate(DISTANCES):
        rows.append({
            "call_type": ct,
            "distance_m": float(d),
            "F": float(fpt[i]), "F_low": float(flo[i]), "F_high": float(fhi[i]),
            "P": float(p[i]), "P_low": float(plo[i]), "P_high": float(phi[i]),
            "E": float(fpt[i] * p[i]),
            "E_low": float(flo[i] * plo[i]),
            "E_high": float(fhi[i] * phi[i]),
            "support_status": "in_support",
        })
index_df = pd.DataFrame(rows, columns=[
    "call_type", "distance_m", "F", "F_low", "F_high", "P", "P_low", "P_high",
    "E", "E_low", "E_high", "support_status"])
index_df.to_csv(HERE / "q4_index_v2.csv", index=False)

assert index_df["distance_m"].between(5, 200).all()
assert not index_df["distance_m"].isin([4.0, 256.0]).any()
assert (index_df["F_low"] <= index_df["F"] + 1e-12).all()
assert (index_df["F"] <= index_df["F_high"] + 1e-12).all()
assert (index_df["E_low"] <= index_df["E"] + 1e-12).all()
assert (index_df["E"] <= index_df["E_high"] + 1e-12).all()

# ---------------------------------------------------------------------------
# 2. effective radius with uncertainty
# ---------------------------------------------------------------------------
def make_curve_func(ct):
    flo = lambda d: np.interp(d, GRID, F_GRID[ct]["low"])
    fhi = lambda d: np.interp(d, GRID, F_GRID[ct]["high"])
    fpt = lambda d: np.interp(d, GRID, F_GRID[ct]["pt"])
    p = P_FUN[ct]["point"]
    plo = P_FUN[ct]["low"]
    phi = P_FUN[ct]["high"]
    return fpt, flo, fhi, p, plo, phi


radius_rows = []
for ct in CALLS:
    fpt, flo, fhi, p, plo, phi = make_curve_func(ct)
    for t in THRESHOLDS:
        r_pt = effective_radius(lambda d: fpt(d) * p(d) - t, GRID)
        r_lo = effective_radius(lambda d: flo(d) * plo(d) - t, GRID)
        r_hi = effective_radius(lambda d: fhi(d) * phi(d) - t, GRID)
        r_f_lo = effective_radius(lambda d: flo(d) * p(d) - t, GRID)
        r_f_hi = effective_radius(lambda d: fhi(d) * p(d) - t, GRID)
        r_p_lo = effective_radius(lambda d: fpt(d) * plo(d) - t, GRID)
        r_p_hi = effective_radius(lambda d: fpt(d) * phi(d) - t, GRID)
        e5_pt = float(fpt(5.0)) * float(p(5.0))
        e5_lo = float(flo(5.0)) * float(plo(5.0))
        e5_hi = float(fhi(5.0)) * float(phi(5.0))
        e200_pt = float(fpt(200.0)) * float(p(200.0))
        e200_lo = float(flo(200.0)) * float(plo(200.0))
        e200_hi = float(fhi(200.0)) * float(phi(200.0))
        radius_rows.append({
            "threshold": t, "call_type": ct,
            "radius": r_pt, "radius_low": r_lo, "radius_high": r_hi,
            "status": radius_status(r_pt, e5_pt, e200_pt, t),
            "radius_low_status": radius_status(r_lo, e5_lo, e200_lo, t),
            "radius_high_status": radius_status(r_hi, e5_hi, e200_hi, t),
            "radius_f_low": r_f_lo, "radius_f_high": r_f_hi,
            "radius_p_low": r_p_lo, "radius_p_high": r_p_hi,
            "e_at_5m": e5_pt, "e_low_at_5m": e5_lo, "e_high_at_5m": e5_hi,
            "e_at_200m": e200_pt,
            "n_f_candidates": len(CANDIDATES[ct]),
        })
radius_df = pd.DataFrame(radius_rows)
radius_df.to_csv(HERE / "q4_radius_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 3. expected responders
# ---------------------------------------------------------------------------
resp_rows = []
for ct in CALLS:
    q = P_FUN[ct]["table"]
    for _, x in q.iterrows():
        for n in N_VALUES:
            for qq in Q_VALUES:
                resp_rows.append({
                    "call_type": ct,
                    "distance": float(x["distance_m"]),
                    "N": n, "q": qq,
                    "P": float(x["p_resp"]),
                    "expected": float(n * qq * x["p_resp"]),
                    "expected_low": float(n * qq * x["ci_low"]),
                    "expected_high": float(n * qq * x["ci_high"]),
                    "is_primary": bool(n == 8 and qq == 1.0),
                })
resp_df = pd.DataFrame(resp_rows, columns=[
    "call_type", "distance", "N", "q", "P", "expected", "expected_low",
    "expected_high", "is_primary"])
resp_df.to_csv(HERE / "q4_responders_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 4. threshold x correlation-decay scenarios
# ---------------------------------------------------------------------------
scen_rows = []
for ct in CALLS:
    fpt, flo, fhi, p, plo, phi = make_curve_func(ct)
    for t in THRESHOLDS:
        for dec in DECAYS:
            k = 1.0 - dec / 100.0
            r_pt = effective_radius(lambda d: k * fpt(d) * p(d) - t, GRID)
            r_lo = effective_radius(lambda d: k * flo(d) * plo(d) - t, GRID)
            r_hi = effective_radius(lambda d: k * fhi(d) * phi(d) - t, GRID)
            e5_pt = k * float(fpt(5.0)) * float(p(5.0))
            e5_lo = k * float(flo(5.0)) * float(plo(5.0))
            e5_hi = k * float(fhi(5.0)) * float(phi(5.0))
            e200_pt = k * float(fpt(200.0)) * float(p(200.0))
            e200_lo = k * float(flo(200.0)) * float(plo(200.0))
            e200_hi = k * float(fhi(200.0)) * float(phi(200.0))
            scen_rows.append({
                "threshold": t, "decay": dec, "call_type": ct,
                "radius": r_pt, "low": r_lo, "high": r_hi,
                "status": radius_status(r_pt, e5_pt, e200_pt, t),
                "low_status": radius_status(r_lo, e5_lo, e200_lo, t),
                "high_status": radius_status(r_hi, e5_hi, e200_hi, t),
            })
scen_df = pd.DataFrame(scen_rows)
scen_df.to_csv(HERE / "q4_scen_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 5. F-composite weighting sensitivity
# ---------------------------------------------------------------------------
FAMS = list(q2common.FAMILY_ORDER)


def family_arrays(ct):
    return {f: pd.read_csv(q2common.CALL_FILES[ct][f]).to_numpy(dtype=float)
            for f in FAMS}


def weighted_composite(ct, weights):
    fa = family_arrays(ct)
    shape = fa[FAMS[0]].shape
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    out = np.full(shape, np.nan)
    for i in range(shape[0]):
        for j in range(shape[1]):
            z, ww = [], []
            for fi, f in enumerate(FAMS):
                x = fa[f][i, j]
                if np.isfinite(x):
                    z.append(float(np.arctanh(np.clip(x, 1e-6, 1 - 1e-6))))
                    ww.append(w[fi])
            if z:
                out[i, j] = float(np.tanh(np.average(z, weights=ww)))
    return out


def distance_means(arr):
    """Distance means on the seven Q2 acoustic distances (4-256 m)."""
    y = np.nanmean(arr, axis=0)
    cnt = np.sum(np.isfinite(arr), axis=0).astype(float)
    return q2common.DISTANCES.astype(float), y, cnt


def entropy_weights(ct, level):
    fa = family_arrays(ct)
    entropies = []
    for f in FAMS:
        x = fa[f]
        v = np.nanmean(x, axis=0) if level == "means" else x[np.isfinite(x)]
        v = (v - np.nanmin(v)) / (np.nanmax(v) - np.nanmin(v))
        p = v / v.sum()
        n = len(v)
        e = -sum(float(pi) * math.log(float(pi)) for pi in p if pi > 0) / math.log(n)
        entropies.append(e)
    d = 1.0 - np.asarray(entropies)
    return d / d.sum(), np.asarray(entropies), n


# Q1-information weights: sum of Q1 mutual information over the continuous
# features mapped to each correlation family, normalised.
q1info = pd.read_csv(EX1 / "q1_information.csv").set_index("feature")["MI_nats"]
Q1_GROUPS = {
    "spectrogram": ["F01", "Fpeak"],          # source features
    "amplitude": ["Q25", "Q50", "Q75"],       # spectral filter features
    "envelope": ["Duration"],                 # temporal envelope feature
}
q1_raw = {f: float(sum(float(q1info[x]) for x in g)) for f, g in Q1_GROUPS.items()}
q1_total = sum(q1_raw.values())
Q1_WEIGHTS = {f: q1_raw[f] / q1_total for f in FAMS}

# validate the equal-weight reconstruction against the shipped Q2 v2 composite
equal_check = weighted_composite("flat", [1 / 3] * 3)  # shape check only
ref = q2comp_ref[q2comp_ref["call_type"] == "flat"]
ref_arr = ref.pivot(index="rep_id", columns="distance_m", values="fidelity").to_numpy()
assert equal_check.shape == ref_arr.shape
max_comp_diff = float(np.nanmax(np.abs(equal_check - ref_arr)))
assert max_comp_diff < 1e-12

scheme_specs = [
    ("equal", {ct: [1 / 3] * 3 for ct in CALLS}),
    ("q1_information", {ct: [Q1_WEIGHTS[f] for f in FAMS] for ct in CALLS}),
    ("entropy_distance_means", {ct: entropy_weights(ct, "means")[0] for ct in CALLS}),
    ("entropy_replicate_level", {ct: entropy_weights(ct, "all")[0] for ct in CALLS}),
]

sens_rows = []
weight_params = {}
for scheme, wmap in scheme_specs:
    for ct in CALLS:
        w = np.asarray(wmap[ct], dtype=float)
        w = w / w.sum()
        arr = weighted_composite(ct, w)
        d, y, cnt = distance_means(arr)
        theta0 = q2common.logistic4_theta(q2common.COMMITTED_PARAMETERS[ct])
        seed = 20261128 + sum(map(ord, ct + "logistic4"))
        theta, sse = q2common.fit_logistic4_wls(
            d, y, cnt, seed, n_random_starts=18,
            start_values=theta0, tie_break_theta=theta0)
        params = q2common.logistic4_params(theta)
        weight_params[(scheme, ct)] = params
        if scheme == "equal":
            r = q2sel[q2sel["call_type"] == ct].iloc[0]
            diffs = [abs(params["L"] - r["L"]), abs(params["U"] - r["U"]),
                     abs(params["d50"] - r["d50_m"]), abs(params["k"] - r["k_raw_numeric"])]
            assert max(diffs) < 1e-6, (ct, diffs, params)
        p = P_FUN[ct]["point"]
        for t in THRESHOLDS:
            r_pt = effective_radius(
                lambda dd, pp=params, tt=t: f_logistic4(pp, dd) * p(dd) - tt,
                GRID)
            e5 = float(f_logistic4(params, 5.0)) * float(p(5.0))
            e200 = float(f_logistic4(params, 200.0)) * float(p(200.0))
            sens_rows.append({
                "weight_scheme": scheme, "threshold": t, "call_type": ct,
                "radius": r_pt,
                "status": radius_status(r_pt, e5, e200, t),
                "w_spectrogram": float(w[0]), "w_amplitude": float(w[1]),
                "w_envelope": float(w[2]),
                "L": params["L"], "U": params["U"], "d50_m": params["d50"],
                "k": params["k"], "sse_weighted": float(sse),
            })
sens_df = pd.DataFrame(sens_rows)
sens_df.to_csv(HERE / "q4_sensitivity.csv", index=False)

# ---------------------------------------------------------------------------
# 6. old-Q4 comparison (reproduce the committed radii)
# ---------------------------------------------------------------------------
old_q2 = pd.read_csv(DERIVED / "q2_fit.csv")
old_q3 = pd.read_csv(DERIVED / "q3_presp.csv")
old_radius = {}
old_method = {}
for ct in CALLS:
    r = old_q2[old_q2["call_type"] == ct].iloc[0]
    o = old_q3[(old_q3["context"] == "all") & (old_q3["call_type"] == ct)].sort_values("distance_m")

    def old_f(d, r=r):
        return r["L"] + (r["U"] - r["L"]) / (1 + np.exp(r["k"] * (d - r["d50"])))

    e_old = old_f(o["distance_m"].to_numpy()) * o["p_resp"].to_numpy()
    pchip_old = PchipInterpolator(o["distance_m"].to_numpy(), e_old)
    old_method[ct] = float(brentq(lambda d: float(pchip_old(d)) - 0.5, 4.0, 256.0))
old_pub = {"flat": 39.7, "mod": 89.1, "tv": 128.8}
assert all(abs(old_method[ct] - old_pub[ct]) < 0.05 for ct in CALLS)

# ---------------------------------------------------------------------------
# 7. figures
# ---------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": INK2,
    "axes.linewidth": 0.8,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "grid.color": "#dddddd",
    "grid.linewidth": 0.6,
})

# ---- Figure 1: F and E versus distance -----------------------------------
fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.1), sharex=True)
for col, ct in enumerate(CALLS):
    c = COLOR[ct]
    ax = axes[0, col]
    ax.fill_between(GRID, F_GRID[ct]["low"], F_GRID[ct]["high"],
                    color=c, alpha=0.20, linewidth=0)
    ax.plot(GRID, F_GRID[ct]["pt"], color=c, linewidth=1.8)
    ax.set_xlim(5, 200)
    ax.set_ylim(0, 1.03)
    ax.set_title(CALL_LABEL[ct], color=INK)
    ax.grid(True, axis="y", alpha=0.7)
    if col == 0:
        ax.set_ylabel("Signal fidelity F(d)")

    ax = axes[1, col]
    q = P_FUN[ct]["table"]
    dnodes = q["distance_m"].to_numpy()
    e_pt = f_logistic4(PRIMARY[ct], dnodes) * q["p_resp"].to_numpy()
    e_lo = np.interp(dnodes, GRID, F_GRID[ct]["low"]) * q["ci_low"].to_numpy()
    e_hi = np.interp(dnodes, GRID, F_GRID[ct]["high"]) * q["ci_high"].to_numpy()
    ax.fill_between(GRID, np.interp(GRID, GRID, F_GRID[ct]["low"]) * P_FUN[ct]["low"](GRID),
                    np.interp(GRID, GRID, F_GRID[ct]["high"]) * P_FUN[ct]["high"](GRID),
                    color=c, alpha=0.20, linewidth=0)
    ax.plot(GRID, F_GRID[ct]["pt"] * P_FUN[ct]["point"](GRID), color=c, linewidth=1.8)
    for t in THRESHOLDS:
        ax.axhline(t, color=INK2, linestyle=(0, (4, 3)), linewidth=0.8)
        ax.text(198, t + 0.012, f"{t:.1f}", ha="right", va="bottom",
                color=INK2, fontsize=7)
    rr = radius_df[(radius_df["call_type"] == ct) & (radius_df["threshold"] == 0.5)].iloc[0]
    if np.isfinite(rr["radius"]):
        ax.plot([rr["radius"]], [0.5], marker="o", color=c, markersize=5,
                markeredgecolor="white", markeredgewidth=0.8, zorder=5)
        ax.axvline(rr["radius"], color=c, linestyle=(0, (1, 2)), linewidth=0.8)
        ax.text(0.04, 0.06,
                f"r(0.5) = {rr['radius']:.0f} m\nupper bound {rr['radius_high']:.0f} m\nlower bound not crossed",
                transform=ax.transAxes, ha="left", va="bottom", color=INK2, fontsize=7)
    ax.set_xlim(5, 200)
    ax.set_ylim(0, 0.95)
    ax.grid(True, axis="y", alpha=0.7)
    if col == 0:
        ax.set_ylabel("Effectiveness index E(d) = F × P")
    ax.set_xlabel("Distance (m)")

handles = [
    Line2D([0], [0], color=INK2, linewidth=1.8, label="Q2 v2 logistic4 point curve (F)"),
    Patch(facecolor="#bbbbbb", alpha=0.35,
          label="Envelope: F k-profile/model-form × P 95% CI"),
    Line2D([0], [0], color=INK2, linewidth=0.8, linestyle=(0, (4, 3)),
           label="E thresholds 0.5 / 0.6 / 0.7"),
]
fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
           bbox_to_anchor=(0.5, -0.005))
fig.suptitle("Communication-effectiveness index on the 5–200 m playback support",
             color=INK, fontsize=10.5)
fig.tight_layout(rect=(0, 0.05, 1, 0.96))
fig.savefig(FIG / "F_index_v2.pdf", bbox_inches="tight")
plt.close(fig)

# ---- Figure 2: effective radius with ranges ------------------------------
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9), sharey=True)
for col, ct in enumerate(CALLS):
    ax = axes[col]
    c = COLOR[ct]
    sub = radius_df[radius_df["call_type"] == ct].set_index("threshold")
    xs = np.arange(len(THRESHOLDS))
    for i, t in enumerate(THRESHOLDS):
        r = sub.loc[t]
        if np.isfinite(r["radius"]):
            ax.plot([i, i], [5, r["radius_high"]], color=c, linewidth=1.2,
                    linestyle=(0, (3, 2)), alpha=0.9, zorder=2)
            ax.plot([i], [r["radius"]], marker="o", color=c, markersize=6,
                    markeredgecolor="white", markeredgewidth=0.9, zorder=4)
            ax.annotate(f"{r['radius']:.0f}", (i, r["radius"]), textcoords="offset points",
                        xytext=(8, 4), color=INK, fontsize=8)
            if np.isfinite(r["radius_high"]):
                ax.annotate(f"{r['radius_high']:.0f}", (i, r["radius_high"]),
                            textcoords="offset points", xytext=(6, 2),
                            color=INK2, fontsize=7)
        else:
            ax.plot([i], [6], marker="x", color=c, markersize=6, zorder=4)
            ax.annotate("NC", (i, 6), textcoords="offset points", xytext=(5, 2),
                        color=INK, fontsize=8)
    # old Q4 radius at 0.5
    ax.plot([-0.22], [old_pub[ct]], marker="s", markerfacecolor="none",
            markeredgecolor=INK2, markersize=5, zorder=3)
    ax.text(0.03, 0.97, f"old r(0.5) = {old_pub[ct]:.1f} m (open square)",
            transform=ax.transAxes, ha="left", va="top", color=INK2, fontsize=7)
    ax.axhline(5, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
    ax.set_xlim(-0.45, 2.45)
    ax.set_ylim(0, 200)
    ax.set_xticks(xs)
    ax.set_xticklabels(["0.5", "0.6", "0.7"])
    ax.set_title(CALL_LABEL[ct], color=INK)
    ax.grid(True, axis="y", alpha=0.7)
    ax.set_xlabel("Index threshold")
    if col == 0:
        ax.set_ylabel("Effective radius (m)")
fig.suptitle("Effective radius: point (circle) and F/P outer upper bound (dashed). The lower bound is not identified\n"
             "(the envelope never reaches the threshold on 5–200 m), so the whisker starts at the 5 m floor; NC = not crossed.",
             color=INK, fontsize=8.5)
fig.tight_layout(rect=(0, 0, 1, 0.89))
fig.savefig(FIG / "F_radius_v2.pdf", bbox_inches="tight")
plt.close(fig)

# ---- Figure 3: threshold x decay scenarios -------------------------------
fig, axes = plt.subplots(3, 3, figsize=(7.2, 6.1), sharex=True, sharey=True)
for row, ct in enumerate(CALLS):
    c = COLOR[ct]
    for col, t in enumerate(THRESHOLDS):
        ax = axes[row, col]
        sub = scen_df[(scen_df["call_type"] == ct)
                      & (scen_df["threshold"] == t)].sort_values("decay")
        x = sub["decay"].to_numpy()
        r = sub["radius"].to_numpy()
        hi = sub["high"].to_numpy()
        good = np.isfinite(r)
        ax.plot(x[good], r[good], color=c, linewidth=1.7, marker="o",
                markersize=4.5, markeredgecolor="white", markeredgewidth=0.7,
                zorder=4, label="point")
        ax.plot(x[np.isfinite(hi)], hi[np.isfinite(hi)], color=c, linewidth=1.1,
                linestyle=(0, (3, 2)), alpha=0.9, zorder=3, label="upper bound")
        # label the no-decay point in every panel (helps when it is isolated)
        if np.isfinite(r[0]):
            ax.annotate(f"{r[0]:.0f}", (0, r[0]), textcoords="offset points",
                        xytext=(5, 4), color=INK, fontsize=7)
        for xi, ri in zip(x[~good], r[~good]):
            ax.plot([xi], [6], marker="x", color=c, markersize=5, zorder=4)
            ax.annotate("NC", (xi, 6), textcoords="offset points", xytext=(4, 2),
                        color=INK, fontsize=7)
        ax.axhline(5, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
        ax.set_xlim(-1, 21)
        ax.set_ylim(0, 200)
        ax.set_xticks([0, 5, 10, 20])
        ax.grid(True, axis="y", alpha=0.7)
        if row == 0:
            ax.set_title(f"threshold {t:.1f}", color=INK)
        if row == 2:
            ax.set_xlabel("Correlation decay (%)")
        if col == 0:
            ax.set_ylabel(f"{CALL_LABEL[ct]}\nradius (m)")
handles = [Line2D([0], [0], color=INK2, linewidth=1.7, marker="o", markersize=4.5,
                  label="point radius"),
           Line2D([0], [0], color=INK2, linewidth=1.1, linestyle=(0, (3, 2)),
                  label="F/P outer upper bound")]
fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
           bbox_to_anchor=(0.5, -0.005))
fig.suptitle("Effective radius under threshold and correlation-decay scenarios "
             "(5–200 m; NC = not crossed)", color=INK, fontsize=10)
fig.tight_layout(rect=(0, 0.05, 1, 0.95))
fig.savefig(FIG / "F_scen_v2.pdf", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------------------
# 8. notes.md generated from the written CSVs
# ---------------------------------------------------------------------------
index_df = pd.read_csv(HERE / "q4_index_v2.csv")
radius_df = pd.read_csv(HERE / "q4_radius_v2.csv")
resp_df = pd.read_csv(HERE / "q4_responders_v2.csv")
scen_df = pd.read_csv(HERE / "q4_scen_v2.csv")
sens_df = pd.read_csv(HERE / "q4_sensitivity.csv")

# compact index table at selected distances
sel_d = [5, 50, 100, 150, 200]
idx_rows = []
for ct in CALLS:
    for d in sel_d:
        r = index_df[(index_df["call_type"] == ct) & (index_df["distance_m"] == d)].iloc[0]
        idx_rows.append([ct, f"{d:.0f}", fmt(r["F"], 3),
                         f"{fmt(r['F_low'], 3)}–{fmt(r['F_high'], 3)}",
                         fmt(r["P"], 3), f"{fmt(r['P_low'], 3)}–{fmt(r['P_high'], 3)}",
                         fmt(r["E"], 3), f"{fmt(r['E_low'], 3)}–{fmt(r['E_high'], 3)}"])

# radius table
rad_rows = []
for t in THRESHOLDS:
    for ct in CALLS:
        r = radius_df[(radius_df["threshold"] == t)
                      & (radius_df["call_type"] == ct)].iloc[0]
        rad_rows.append([
            f"{t:.1f}", ct,
            fmt(r["radius"], 1 if np.isfinite(r["radius"]) else 1),
            fmt(r["radius_low"], 1), fmt(r["radius_high"], 1),
            r["status"], r["radius_low_status"], r["radius_high_status"],
            fmt(r["radius_f_low"], 1), fmt(r["radius_f_high"], 1),
            fmt(r["radius_p_low"], 1), fmt(r["radius_p_high"], 1),
        ])

# responders primary table
resp_rows_md = []
for ct in CALLS:
    for d in sel_d:
        r = resp_df[(resp_df["call_type"] == ct) & (resp_df["distance"] == d)
                    & (resp_df["N"] == 8) & (resp_df["q"] == 1.0)].iloc[0]
        resp_rows_md.append([ct, f"{d:.0f}", fmt(r["P"], 3), fmt(r["expected"], 2),
                             f"{fmt(r['expected_low'], 2)}–{fmt(r['expected_high'], 2)}"])

# responder sensitivity envelope at 5 m/200 m across N,q
sens_resp_rows = []
for ct in CALLS:
    sub = resp_df[resp_df["call_type"] == ct]
    for d in [5, 50, 200]:
        s = sub[sub["distance"] == d]
        lo = s["expected_low"].min()
        hi = s["expected_high"].max()
        sens_resp_rows.append([ct, f"{d:.0f}", fmt(s["expected"].min(), 2),
                               fmt(s["expected"].max(), 2), fmt(lo, 2), fmt(hi, 2)])

# scenario table (point radius / upper bound / status)
scen_rows_md = []
for t in THRESHOLDS:
    for dec in DECAYS:
        cells = []
        for ct in CALLS:
            r = scen_df[(scen_df["threshold"] == t) & (scen_df["decay"] == dec)
                        & (scen_df["call_type"] == ct)].iloc[0]
            if np.isfinite(r["radius"]):
                cells.append(f"{ct}: {r['radius']:.1f} (≤{fmt(r['high'], 1)})")
            else:
                cells.append(f"{ct}: NC (≤{fmt(r['high'], 1)})")
        scen_rows_md.append([f"{t:.1f}", f"{dec}", cells[0], cells[1], cells[2]])

# weighting table
w_rows = []
for scheme in ["equal", "q1_information", "entropy_distance_means",
               "entropy_replicate_level"]:
    for ct in CALLS:
        w = sens_df[(sens_df["weight_scheme"] == scheme)
                    & (sens_df["call_type"] == ct)].iloc[0]
        radii = []
        for t in THRESHOLDS:
            r = sens_df[(sens_df["weight_scheme"] == scheme)
                        & (sens_df["call_type"] == ct)
                        & (sens_df["threshold"] == t)].iloc[0]
            radii.append("NC" if not np.isfinite(r["radius"]) else f"{r['radius']:.1f}")
        w_rows.append([scheme, ct, f"{w['w_spectrogram']:.3f}",
                       f"{w['w_amplitude']:.3f}", f"{w['w_envelope']:.3f}",
                       f"{w['d50_m']:.1f}", radii[0], radii[1], radii[2]])

# min/max driver at a few distances (for F envelope explanation)
driver_rows = []
for ct in CALLS:
    for d in [5, 50, 100, 150, 200]:
        vals = np.array([f_curve(c["model"], c["params"], np.array([d]))[0]
                         for c in CANDIDATES[ct]])
        lo_i = int(vals.argmin())
        hi_i = int(vals.argmax())
        driver_rows.append([ct, f"{d:.0f}", fmt(vals.min(), 3),
                            CANDIDATES[ct][lo_i]["source"],
                            fmt(vals.max(), 3), CANDIDATES[ct][hi_i]["source"]])

# old vs new radii
old_rows = []
for ct in CALLS:
    r = radius_df[(radius_df["threshold"] == 0.5)
                  & (radius_df["call_type"] == ct)].iloc[0]
    old_rows.append([ct, f"{old_pub[ct]:.1f}", f"{old_method[ct]:.3f}",
                     fmt(r["radius"], 2), fmt(r["radius_high"], 1),
                     r["radius_low_status"]])

p_primary = resp_df[(resp_df["is_primary"]) & (resp_df["distance"] == 5)]
notes = f"""# Q4 v2 analysis notes — communication-effectiveness index on the corrected Q2/Q3

- Date: 2026-11-30
- Agent: Q4-B
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6,
  pandas 3.0.3, scipy 1.18.0, matplotlib 3.11.0).
- Scope: everything under `q4_work/analysis/`; no tracked file was modified.
- Reproduce: `C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py`
  (deterministic; fixed fit seeds `20261128 + sum(ord(call_type + "logistic4"))`,
  no Monte Carlo in this script — the Q3 bootstrap CI is read from CSV).

## 0. Verdict

| Item | Result |
|---|---|
| Support | Index reported only on 5–200 m (13 Q3 v2 distances). No 4 m or 256 m index rows. |
| Primary index | `E(d,c) = F(d) × P(d,c)`, an **index, not a probability**. |
| Primary weights | Equal-weight Fisher-z composite of the three acoustic families (the Q2 v2 definition). |
| Radius at E=0.5 | flat **{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius.iloc[0],2)} m**, mod **{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius.iloc[0],2)} m**, tv **{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius.iloc[0],2)} m** (point); upper outer bounds **{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius_high.iloc[0],1)} / {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius_high.iloc[0],1)} / {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius_high.iloc[0],1)} m**; lower envelope not crossed for all three. |
| 20% decay | **All point radii not crossed** (old conclusion survives at the point estimate), but the F/P upper envelope still crosses E=0.5 (flat {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='flat')].high.iloc[0],1)} m, mod {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='mod')].high.iloc[0],1)} m, tv {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='tv')].high.iloc[0],1)} m). |
| Weight ranking | tv > mod > flat at E=0.5 under all four weight schemes; at E=0.6 the tv/mod ordering flips under the replicate-level entropy scheme (tv not crossed, mod {fmt(sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='mod')&(sens_df.threshold==0.6)].radius.iloc[0],1)} m) and flat crosses only under Q1-information weights. |

## 1. What changed versus the old Q4

| Aspect | Old Q4 (`2026APMCM_C_Q1Q3/data_derived/q4_*.csv`) | This rebuild |
|---|---|---|
| Distance support | 4–256 m (4, 8, 16, 32, 64, 128, 256) | **5–200 m**, 13 observed distances; 4/256 m are outside support |
| F source | `q2_fit.csv` logistic4 (same functional form) | `q2_selected_parameters_v2.csv` (Q2 v2 weighted fit) |
| F uncertainty | none | pointwise **k-profile (95% profile) + model-form envelope** |
| P source | old `q3_presp.csv` context="all" | `q3_presp_v2.csv` context="all" (robust bootstrap; 50/100/150 m explicit) |
| P uncertainty | none | 2.5/97.5 percentile bootstrap CI per distance |
| Radius method | PCHIP interpolation of E on the 7-node 4–256 m grid | continuous `F(d)·P(d)` with P PCHIP on the 13-node 5–200 m grid |
| Radius output | point only | **point + lower/upper outer bounds + status** |
| Weights | text claimed entropy, code used equal | equal primary; Q1-information and entropy sensitivities reported |
| Responders | N=8 only | N∈{{3,8,15}} × q∈{{0.3,0.5,0.7,1.0}}; q is a scenario, not estimated |
| Scenarios | threshold 0.5 with decay only, point only | full 3×4 grid with ranges and not-crossed flags |

## 2. Index definition and data sources

**Index.** `E(d,c) = F(d) × P(d,c)`. Multiplication encodes the requirement that a
call must be both recognisable (F) and acted upon (P); neither factor alone is
communication. E is a dimensionless **index**, not a probability: it is the
product of a fidelity (0–1) and a response probability (0–1), so it lies in
[0,1], but it is not the probability of any event.

**F(d).** Q2 v2 four-parameter logistic
`F(d) = L + (U−L)/(1+exp(k(d−d50)))`, weighted least squares to the seven Q2
distance means (4–256 m). Parameters:

{md_table(["call_type", "L", "U", "k", "d50 (m)", "SSE (weighted)"],
          [[ct, f"{PRIMARY[ct]['L']:.5f}", f"{PRIMARY[ct]['U']:.5f}",
            f"{PRIMARY[ct]['k']:.5f}", f"{PRIMARY[ct]['d50']:.2f}",
            f"{float(q2sel[q2sel.call_type==ct].sse_weighted.iloc[0]):.6f}"]
           for ct in CALLS])}

**F envelope.** At every distance, `F_low`/`F_high` are the pointwise minimum and
maximum over {len(CANDIDATES['flat'])}/{len(CANDIDATES['mod'])}/{len(CANDIDATES['tv'])}
curves (flat/mod/tv): the primary curve, the three alternative model forms
(hill4, weibull4, anchored logistic3; the model-form logistic4 row duplicates
the primary and is not double-counted), and every k-profile refit inside the
95% profile ({len(CANDIDATES['flat'])-4}/{len(CANDIDATES['mod'])-4}/{len(CANDIDATES['tv'])-4}
profile fits). This is a **plausibility envelope, not a confidence interval**.
It mixes a profile-likelihood range (k) with a model-selection range (form).

**P(d).** `q3_presp_v2.csv`, `context="all"`. That context is the **context-free
logit** `ResponseYesNo ~ CallType + Distance + Npenguins` with `Npenguins=8`,
i.e. a model-based marginalisation over contexts (context is dropped, not
averaged with observed context weights). `p_resp` is the mean over 200 robust
bootstrap fits; `ci_low`/`ci_high` are the 2.5/97.5 percentiles. P is claimed
only on the observed playback support 5–200 m.

**E envelope.** `E_low = F_low × P_low`, `E_high = F_high × P_high`, evaluated
pointwise. This is an **outer envelope, not a joint 95% CI**: F and P are
independent data sources, and the envelope pairs the low (high) end of each at
every distance. It is deliberately conservative.

## 3. Support: 5–200 m only

| Distance | Status | Reason |
|---|---|---|
| 4 m | **outside support** | Below the minimum observed playback distance (5 m); Q3 v2 has no 4 m prediction. No index is reported. |
| 5–200 m | in support | 13 observed distances with Q3 v2 predictions and CIs. |
| 256 m | **outside support** | Q2 has observed 256 m fidelity means ({fmt(float(q2dist[q2dist.call_type=='flat'].observed_256_mean.iloc[0]),3)} / {fmt(float(q2dist[q2dist.call_type=='mod'].observed_256_mean.iloc[0]),3)} / {fmt(float(q2dist[q2dist.call_type=='tv'].observed_256_mean.iloc[0]),3)} for flat/mod/tv), but Q3 v2 has no 256 m response prediction. No index is reported. |

`q4_index_v2.csv` therefore contains 3 × 13 = 39 rows, all
`support_status="in_support"`; the old 4 m and 256 m rows are withdrawn.

## 4. Index values (selected distances; full table in `q4_index_v2.csv`)

{md_table(["call_type", "d (m)", "F", "F range", "P", "P range", "E", "E range"], idx_rows)}

At the point estimate E crosses 0.5 at
{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius.iloc[0],1)} /
{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius.iloc[0],1)} /
{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius.iloc[0],1)} m
(flat/mod/tv); by 150 m E is
{fmt(float(index_df[(index_df.call_type=='flat')&(index_df.distance_m==150)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='mod')&(index_df.distance_m==150)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='tv')&(index_df.distance_m==150)].E.iloc[0]),3)}.
The lower envelope is below 0.5 everywhere on the support (see §5).

### 4.1 Which curves drive the F envelope

{md_table(["call_type", "d (m)", "F_low", "driver of F_low", "F_high", "driver of F_high"], driver_rows)}

The upper envelope at long range is often driven by the anchored logistic3,
which has no fitted noise floor (U=1). For tv that form has weighted SSE
0.01983 versus 0.00719 for logistic4, so the tv upper envelope is a
conservative model-form bound rather than an equally good fit. The tv
k-profile also touches the grid ceiling (k_high = 50; the fitted curve is
clipped at k=exp(2)=7.389 by the parameter transform), i.e. tv steepness is not
identified above that value.

## 5. Effective radius with uncertainty

`q4_radius_v2.csv`. All radii solve the relevant curve on 5 ≤ d ≤ 200 m; the
largest crossing is used (some pointwise CI bounds are not monotone, see §10
item 8).
`radius_low`/`radius_high` are the crossings of `E_low`/`E_high`.

{md_table(["t", "call_type", "radius", "radius_low", "radius_high", "status",
           "low status", "high status", "F-only low", "F-only high",
           "P-only low", "P-only high"], rad_rows)}

Key facts:

- At E=0.5 the point radii are flat {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius.iloc[0],2)} m,
  mod {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius.iloc[0],2)} m,
  tv {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius.iloc[0],2)} m.
- **The lower bound is not identified**: `E_low(5 m)` is
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].e_low_at_5m.iloc[0],3)} /
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].e_low_at_5m.iloc[0],3)} /
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].e_low_at_5m.iloc[0],3)}
  (flat/mod/tv), all below 0.5, so no `radius_low` exists on the support. This is
  driven mainly by the P lower CI (P_low(5 m) =
  {fmt(P_FUN['flat']['low'](5.0),3)}/{fmt(P_FUN['mod']['low'](5.0),3)}/{fmt(P_FUN['tv']['low'](5.0),3)})
  combined with the F lower envelope, not by F alone: the F-only ranges are finite
  and much narrower (e.g. flat {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius_f_low.iloc[0],1)}–{fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius_f_high.iloc[0],1)} m).
- The upper bounds at E=0.5 are
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius_high.iloc[0],1)} /
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius_high.iloc[0],1)} /
  {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius_high.iloc[0],1)} m
  (flat/mod/tv). The mod and tv upper bounds are inflated by the anchored
  logistic3 form; they are outer bounds, not expected values.
- At E=0.6 only mod ({fmt(radius_df[(radius_df.threshold==0.6)&(radius_df.call_type=='mod')].radius.iloc[0],1)} m)
  and tv ({fmt(radius_df[(radius_df.threshold==0.6)&(radius_df.call_type=='tv')].radius.iloc[0],1)} m)
  cross at the point estimate; flat does not (E(5 m)=
  {fmt(radius_df[(radius_df.threshold==0.6)&(radius_df.call_type=='flat')].e_at_5m.iloc[0],3)} < 0.6).
- At E=0.7 **no call type crosses** at the point estimate (maximum E on the
  support is below 0.7); the upper envelopes do cross near the colony
  (flat {fmt(radius_df[(radius_df.threshold==0.7)&(radius_df.call_type=='flat')].radius_high.iloc[0],1)} m,
  mod {fmt(radius_df[(radius_df.threshold==0.7)&(radius_df.call_type=='mod')].radius_high.iloc[0],1)} m,
  tv {fmt(radius_df[(radius_df.threshold==0.7)&(radius_df.call_type=='tv')].radius_high.iloc[0],1)} m).

## 6. Expected responders

Primary definition: `R(d) = N × P(d)` with `N = 8`, the **median** group size in
Data02 (quartiles 3 and 15; mean 10.8). The same table also reports
`R = N × q × P` with N∈{{3,8,15}} and q∈{{0.3,0.5,0.7,1.0}}. **q is a scenario
for the proportion of a group that responds (e.g. because of individual
heterogeneity or partial group attendance); it is not an estimated parameter**
and multiplying by q is not a substitute for a group-level response model.

Primary values (N=8, q=1.0; full grid in `q4_responders_v2.csv`):

{md_table(["call_type", "d (m)", "P", "expected", "expected range"], resp_rows_md)}

Across the N×q grid the expected responder count spans:

{md_table(["call_type", "d (m)", "min expected", "max expected", "min low", "max high"], sens_resp_rows)}

## 7. Threshold × correlation-decay scenarios

Scenario definition: `F'(d) = (1 − decay/100) × F(d)` applied to the point
curve and to both envelope ends; thresholds 0.5/0.6/0.7; decay 0/5/10/20%.
`q4_scen_v2.csv` has 36 rows. Cell format below: point radius (upper outer
bound); `NC` means the point curve never reaches the threshold on 5–200 m.

{md_table(["threshold", "decay %", "flat", "mod", "tv"], scen_rows_md)}

**Does the old “20% decay → all not crossed” conclusion survive?**
At the point estimate, **yes**: with a 20% correlation loss the maximum index on
the support is {fmt(float((1-0.2)*radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].e_at_5m.iloc[0]),3)} /
{fmt(float((1-0.2)*radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].e_at_5m.iloc[0]),3)} /
{fmt(float((1-0.2)*radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].e_at_5m.iloc[0]),3)}
(flat/mod/tv), all below 0.5. With uncertainty, **no**: the upper envelope still
reaches 0.5 (flat {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='flat')].high.iloc[0],1)} m,
mod {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='mod')].high.iloc[0],1)} m,
tv {fmt(scen_df[(scen_df.threshold==0.5)&(scen_df.decay==20)&(scen_df.call_type=='tv')].high.iloc[0],1)} m).
The honest statement is therefore: *a 20% loss puts every point estimate below
the 0.5 threshold, but the data uncertainty does not exclude a usable radius at
the upper envelope.* At 0.6 with 20% decay only mod has an upper-bound crossing
({fmt(scen_df[(scen_df.threshold==0.6)&(scen_df.decay==20)&(scen_df.call_type=='mod')].high.iloc[0],1)} m);
at 0.7, 10% decay already leaves no crossing even at the upper envelope.

## 8. F-composite weighting sensitivity

Primary: equal-weight Fisher-z composite across the three acoustic families
(spectrogram, amplitude, envelope), exactly as Q2 v2. Alternative schemes:

- **q1_information**: weight each family by the sum of Q1 mutual information
  (quartile-discretised, `ex1_work/analysis/q1_information.csv`) over the
  continuous features mapped to it: source (F01, Fpeak) → spectrogram;
  filter (Q25, Q50, Q75) → amplitude; temporal (Duration) → envelope. Raw
  sums {q1_raw['spectrogram']:.6f} / {q1_raw['amplitude']:.6f} / {q1_raw['envelope']:.6f},
  normalised {Q1_WEIGHTS['spectrogram']:.3f} / {Q1_WEIGHTS['amplitude']:.3f} /
  {Q1_WEIGHTS['envelope']:.3f}.
- **entropy_distance_means**: entropy-weight method on the seven family
  distance means (min–max scaled per family), per call type.
- **entropy_replicate_level**: entropy-weight method on all valid replicate ×
  distance values per family (min–max scaled), per call type; this is the more
  stable entropy variant.

The equal-weight refit reproduces the shipped Q2 v2 parameters (max parameter
difference < 1e-6), confirming the composite reconstruction.

{md_table(["scheme", "call_type", "w_spec", "w_amp", "w_env", "d50 (m)", "r(0.5)", "r(0.6)", "r(0.7)"], w_rows)}

**Ranking.** At E=0.5 the order **tv > mod > flat** holds under all four
schemes (tv {fmt(sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='tv')&(sens_df.threshold==0.5)].radius.iloc[0],1)}–{fmt(sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='tv')&(sens_df.threshold==0.5)].radius.iloc[0],1)} m,
mod {fmt(sens_df[(sens_df.weight_scheme=='entropy_distance_means')&(sens_df.call_type=='mod')&(sens_df.threshold==0.5)].radius.iloc[0],1)}–{fmt(sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='mod')&(sens_df.threshold==0.5)].radius.iloc[0],1)} m,
flat {fmt(sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].radius.iloc[0],1)}–{fmt(sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].radius.iloc[0],1)} m).
But magnitudes move a lot: the flat point radius at 0.5 ranges from
{fmt(sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].radius.iloc[0],1)} m
(replicate-level entropy, which up-weights the envelope family to
{sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].w_envelope.iloc[0]:.3f}
and lowers the flat curve) to
{fmt(sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].radius.iloc[0],1)} m
(Q1-information, which down-weights the envelope family to
{sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].w_envelope.iloc[0]:.3f}
and raises the fitted flat upper plateau to U =
{sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='flat')&(sens_df.threshold==0.5)].U.iloc[0]:.3f}).
At E=0.6 the tv/mod ordering **flips** under
`entropy_replicate_level` (tv not crossed; mod
{fmt(sens_df[(sens_df.weight_scheme=='entropy_replicate_level')&(sens_df.call_type=='mod')&(sens_df.threshold==0.6)].radius.iloc[0],1)} m),
and flat crosses only under `q1_information`
({fmt(sens_df[(sens_df.weight_scheme=='q1_information')&(sens_df.call_type=='flat')&(sens_df.threshold==0.6)].radius.iloc[0],1)} m).
So the qualitative headline (two-voice longest, flat shortest at 0.5) is robust,
but the 0.6 threshold statements are weight-dependent.

## 9. Comparison with the old Q4 radii

The committed old radii were 39.7 / 89.1 / 128.8 m (flat/mod/tv) at E=0.5.
Reproducing the old method (PCHIP interpolation of E on the old 4–256 m,
7-node grid with the old `q2_fit` and `q3_presp`) gives
{old_method['flat']:.3f} / {old_method['mod']:.3f} / {old_method['tv']:.3f} m, confirming the
comparison baseline.

{md_table(["call_type", "old published (m)", "old method reproduced (m)",
           "new point (m)", "new upper bound (m)", "new lower status"], old_rows)}

New point radii differ from the old by
{radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='flat')].radius.iloc[0]-old_pub['flat']:+.2f} /
{radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius.iloc[0]-old_pub['mod']:+.2f} /
{radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='tv')].radius.iloc[0]-old_pub['tv']:+.2f} m
(flat/mod/tv). The causes, in order of size:

1. **Grid/interpolation.** The old radius interpolated E with PCHIP on only
   seven nodes (4, 8, …, 256); the new radius evaluates the continuous
   F(d)·P(d) with P PCHIP on 13 nodes (5–200). The old grid's largest gap is
   64→128 m, exactly where the mod crossing lies; PCHIP through that gap bends
   the curve and moves the mod crossing by ~2.9 m. Re-solving with the old
   E-grid interpolation reproduces 89.1 m; the new continuous solve gives
   {fmt(radius_df[(radius_df.threshold==0.5)&(radius_df.call_type=='mod')].radius.iloc[0],2)} m.
2. **P source.** Old and new context="all" P curves agree to <0.004 at shared
   distances (max |Δ| ≈ 0.0022 at 200 m), so P source is a minor contributor;
   the new grid adds 50/100/150 m and removes 4/256 m.
3. **F source.** The old `q2_fit` and Q2 v2 logistic4 parameters are
   numerically identical (committed vs v2 delta ~1e-9), so F is not a source
   of the difference.

## 10. Estimability and caveats

1. **P(d) is identified only on 5–200 m.** No statement is made beyond 200 m,
   and no index is reported at 4 m or 256 m. The 256 m Q2 fidelity means exist,
   but without a Q3 response support there is no defensible E(256).
2. **“context=all” is a context-free model**, not an average over the observed
   context mix. It answers a marginal call-type/distance question. Context-specific
   radii are out of scope here.
3. **F and P envelopes are not CIs and cannot be combined into one.** `E_low`/
   `E_high` are pointwise outer bounds; no joint coverage is claimed. The F part
   mixes a 95% profile-likelihood range in k with a model-form range; the P part
   is a 95% bootstrap CI. `E_low` is especially conservative because it pairs
   the lowest F with the lowest P at every distance.
4. **tv steepness is not identified.** The k profile touches the grid ceiling
   (k_high = 50; the curve transform clips k at exp(2) = 7.389). The near-field
   tv index is bounded by U, but the transition location is uncertain, which is
   why the tv F band is wide at 100–200 m.
5. **The anchored logistic3 upper envelope is conservative for tv.** Its
   weighted SSE is 0.01983 versus 0.00719 for logistic4; it is included because
   Q2 v2 reports it as a distinct model form, not because it fits equally well.
6. **Radius lower bound not identified.** At every threshold considered, the
   lower envelope never reaches the threshold on 5–200 m, so `radius_low` is
   undefined and the lower status is `not_crossed`. Reporting a point radius
   without this caveat would overstate precision.
7. **N and q are scenarios.** N=8 is the sample median group size; q is an
   assumed responding proportion, not estimated from Data02. Neither enters the
   index E itself; they only scale expected responders.
8. **Non-monotone CI bounds.** Some P CI endpoints are not monotone in distance
   (sampling noise), so an envelope can have more than one crossing. The radius
   is defined as the **largest** crossing (last distance at which the curve is
   at or above the threshold). This affects only a few P-only crossings, not the
   joint point/upper radii.
9. **Q3 bootstrap size.** P CIs use 200 bootstrap replicates (Q3 v2 convention);
   Monte Carlo error in the CI endpoints is not propagated separately.
10. **E is an index, not a probability.** Its scale is the product of two
    bounded factors; comparisons are meaningful, absolute probability
    statements are not.

## 11. File manifest

| File | Rows | Content |
|---|---|---|
| `q4_index_v2.csv` | 39 | call_type × 13 distances; F/F_low/F_high, P/P_low/P_high, E/E_low/E_high, support_status |
| `q4_radius_v2.csv` | 9 | threshold × call_type; point radius, joint lower/upper, statuses, F-only/P-only decomposition |
| `q4_responders_v2.csv` | 468 | call_type × 13 distances × N{{3,8,15}} × q{{0.3,0.5,0.7,1.0}}; P, expected and CI range |
| `q4_scen_v2.csv` | 36 | threshold × decay × call_type; point radius, low/high, statuses |
| `q4_sensitivity.csv` | 36 | weight scheme × threshold × call_type; radius, weights, fitted parameters |
| `figures/F_index_v2.pdf` | — | F(d) and E(d) with envelopes and thresholds |
| `figures/F_radius_v2.pdf` | — | point radius, upper bound, NC, old 0.5 radius |
| `figures/F_scen_v2.pdf` | — | radius vs decay for 3 thresholds × 3 call types |
| `build_q4_v2.py` | — | deterministic build script |
| `notes.md` | — | this file |

All figures are vector PDFs with DejaVu Sans and `pdf.fonttype=42`.
"""

(HERE / "notes.md").write_text(notes, encoding="utf-8")

print("wrote q4_index_v2.csv rows=%d" % len(index_df))
print("wrote q4_radius_v2.csv rows=%d" % len(radius_df))
print("wrote q4_responders_v2.csv rows=%d" % len(resp_df))
print("wrote q4_scen_v2.csv rows=%d" % len(scen_df))
print("wrote q4_sensitivity.csv rows=%d" % len(sens_df))
print("max |equal composite - q2_composite_v2| = %.3e" % max_comp_diff)
for ct in CALLS:
    r = radius_df[(radius_df.threshold == 0.5) & (radius_df.call_type == ct)].iloc[0]
    print("r(0.5) %-4s point %.2f low %s high %.1f (%s/%s)"
          % (ct, r["radius"], r["radius_low"], r["radius_high"],
             r["radius_low_status"], r["radius_high_status"]))
print("old radii reproduced:", {ct: round(old_method[ct], 3) for ct in CALLS})
print("figures:", sorted(p.name for p in FIG.glob("*.pdf")))
