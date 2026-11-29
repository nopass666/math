"""Q4 v2 analysis: communication-effectiveness index rebuilt on the corrected
Q2 v2 acoustic model and Q3 v2 response model, restricted to the 5-200 m
playback support.

Run with:
    C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py

All outputs go to q4_work/analysis/.  No tracked file is modified.  All paths
are derived from this file's location, so the script works from any cwd.

Semantic corrections (Q4-A audit)
--------------------------------
* The problem's 0.5/0.6/0.7 levels are **recognition thresholds on F**, not
  thresholds on the effectiveness index E.  E=0.5 is kept as the effectiveness
  radius; recognition radii are reported separately for F=0.5/0.6/0.7.
* F weighting: equal-weight Fisher-z is the actual primary (Q2 v2).  The two
  Q2 sensitivity schemes are reported explicitly: Q1-information (weighted
  Fisher-z) and entropy (weighted geometric mean).  No invariance claim.
* R = N*P is an all-or-none upper bound (P is a group-level any-response
  probability).  Expected individuals are reported as N*q*P with q scenario
  values, plus an independent-bird conversion q = 1-(1-P)^(1/N).
* P is used only on 5-200 m, flagged by the Q3 v2 `in_support` column.

Inputs (read-only)
------------------
    q2_work/model_v2/q2_distance_table_v2.csv
    q2_work/model_v2/q2_selected_parameters_v2.csv
    q2_work/model_v2/q2_model_form_distances_v2.csv
    q2_work/model_v2/q2_profile_k_detail.csv
    q2_work/model_v2/q2_composite_v2.csv
    q3_work/fix/q3_presp_v2.csv
    q2 yazeli/q2_analysis/q2_weight_schemes.csv          (canonical weights)
    q2 yazeli/q2_analysis/q2_sensitivity_parameters.csv  (old sensitivity fits)
    q2 yazeli/q2_analysis/q2_sensitivity_distances.csv   (old sensitivity radii)
    2026APMCM_C_Q1Q3/data_derived/q2_fit.csv, q3_presp.csv, q4_radius.csv
    2026APMCM_C_Q1Q3/data/raw/Data03-11_*.csv             (family correlations)

Method summary
--------------
E(d,c) = F(d) * P(d,c), an index (not a probability).
F(d)   = Q2 v2 logistic4 point curve, F = L + (U-L)/(1+exp(k(d-d50))).
F band = pointwise min/max over (i) every k-profile refit inside the 95%
         profile and (ii) the distinct model forms logistic4, hill4, weibull4,
         logistic3_anchor.  Plausibility envelope, not a CI.
P(d)   = Q3 v2 context="all" response probability (context-free logit,
         Npenguins=8); P_low/P_high = its 2.5/97.5 percentile bootstrap CI.
E band = F_low*P_low to F_high*P_high, an outer envelope, not a joint CI.
Radius = largest root on 5<=d<=200 m (some pointwise P CI bounds are not
         monotone, so the largest crossing is used).

Fixed seed: 20261128 + sum(ord(call_type + "logistic4")) for the weighted
logistic fits, identical to Q2 v2.  No Monte Carlo is run here; the Q3 CI is
read from q3_presp_v2.csv.
"""

from __future__ import annotations

import hashlib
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
Q2OLD = ROOT / "q2 yazeli" / "q2_analysis"
DERIVED = ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
FIG = HERE / "figures"
FIG.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(Q2))
import q2_v2_common as q2common  # corrected Q2 v2 helpers

# Unified "Sea Salt Coral" figure style (single source: paper_work/style).
sys.path.insert(0, str(ROOT / "paper_work" / "style"))
import sci_style  # noqa: E402

CALLS = ["flat", "mod", "tv"]
CALL_LABEL = {"flat": "Flat call", "mod": "Modulated call", "tv": "Two-voice call"}
THRESHOLDS = [0.5, 0.6, 0.7]
DECAYS = [0, 5, 10, 20]  # percent
N_VALUES = [3, 8, 15]
Q_VALUES = [0.3, 0.5, 0.7, 1.0]
DISTANCES = np.array([5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200], dtype=float)

COLOR = {ct: sci_style.COLORS[ct] for ct in CALLS}
FILL = {ct: sci_style.FILLS[ct] for ct in CALLS}
INK = sci_style.TEXT
INK2 = sci_style.MUTED
REF = sci_style.COLORS["control"]  # reference / old-fit marks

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
    """All sign-change roots of g on grid, ascending."""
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


def largest_root(g, grid):
    rr = roots_on_support(g, grid)
    return rr[-1] if rr else np.nan


def radius_status(radius, value_start, value_end, threshold,
                  beyond_label="beyond_200m"):
    if np.isfinite(radius):
        return "crossed"
    if value_start < threshold:
        return "not_crossed"
    if value_end > threshold:
        return beyond_label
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
    try:
        v = float(x)
    except Exception:
        return str(x)
    if not np.isfinite(v):
        return "—"
    return f"{v:.{nd}f}"


# ---------------------------------------------------------------------------
# load inputs
# ---------------------------------------------------------------------------
q2sel = pd.read_csv(Q2 / "q2_selected_parameters_v2.csv")
q2forms = pd.read_csv(Q2 / "q2_model_form_distances_v2.csv")
q2prof = pd.read_csv(Q2 / "q2_profile_k_detail.csv")
q2dist = pd.read_csv(Q2 / "q2_distance_table_v2.csv")
q2comp_ref = pd.read_csv(Q2 / "q2_composite_v2.csv")
q3raw = pd.read_csv(Q3 / "q3_presp_v2.csv")
assert set(q3raw["context"]) == {"after", "commuting", "searching", "all"}
q3all = q3raw[q3raw["context"] == "all"].copy()
for ct in CALLS:
    q = q3all[q3all["call_type"] == ct].sort_values("distance_m")
    assert np.allclose(q["distance_m"].to_numpy(), DISTANCES), ct
    assert q["in_support"].astype(str).str.lower().eq("true").all()
    assert (q["distance_m"].between(5, 200)).all()

# canonical Q2 weighting schemes (used only for sensitivity)
weight_schemes = pd.read_csv(Q2OLD / "q2_weight_schemes.csv").set_index("family")
assert list(weight_schemes.index) == list(q2common.FAMILY_ORDER)
W_EQUAL = weight_schemes["equal"].to_numpy(dtype=float)
W_Q1 = weight_schemes["q1_information"].to_numpy(dtype=float)
W_ENT = weight_schemes["entropy"].to_numpy(dtype=float)
W_SCHEMES = {
    "equal": {"weights": W_EQUAL, "mode": "fisher",
              "source": "Q2 v2 primary: equal-weight Fisher-z"},
    "q1_information": {"weights": W_Q1, "mode": "fisher",
                       "source": "Q2 sensitivity q1_information: weighted Fisher-z"},
    "entropy": {"weights": W_ENT, "mode": "geometric",
                "source": "Q2 sensitivity entropy: weighted geometric mean"},
}

# ---------------------------------------------------------------------------
# input snapshot (Q2 v2 files were regenerated at 00:36 during this build)
# ---------------------------------------------------------------------------
def sha16(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


snapshot_files = [
    Q2 / "q2_distance_table_v2.csv",
    Q2 / "q2_selected_parameters_v2.csv",
    Q2 / "q2_model_form_distances_v2.csv",
    Q2 / "q2_profile_k_detail.csv",
    Q2 / "q2_profile_distance_ranges.csv",
    Q2 / "q2_composite_v2.csv",
    Q3 / "q3_presp_v2.csv",
    Q2OLD / "q2_weight_schemes.csv",
    Q2OLD / "q2_sensitivity_parameters.csv",
    Q2OLD / "q2_sensitivity_distances.csv",
]
snapshot_rows = []
for p in snapshot_files:
    stat = p.stat()
    n_rows = ""
    if p.suffix == ".csv":
        n_rows = str(len(pd.read_csv(p)))
    snapshot_rows.append({
        "file": str(p.relative_to(ROOT)).replace("\\", "/"),
        "mtime": pd.Timestamp(stat.st_mtime, unit="s", tz="Asia/Shanghai").strftime("%Y-%m-%d %H:%M:%S"),
        "size_bytes": int(stat.st_size),
        "sha256_16": sha16(p),
        "rows": n_rows,
    })
snapshot_df = pd.DataFrame(snapshot_rows)
snapshot_df.to_csv(HERE / "q4_input_snapshot.csv", index=False)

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

GRID = np.linspace(5.0, 200.0, 20001)       # playback/P support
GRID_F = np.linspace(4.0, 256.0, 25201)     # Q2 acoustic (F) support
F_GRID = {}
for ct in CALLS:
    fpt = f_logistic4(PRIMARY[ct], GRID)
    flo, fhi = envelope(CANDIDATES[ct], GRID)
    F_GRID[ct] = {"pt": fpt, "low": flo, "high": fhi}

# old Q2/Q3 inputs, used only to reproduce the audit's old-grid numbers
old_q2 = pd.read_csv(DERIVED / "q2_fit.csv")
q3old = pd.read_csv(DERIVED / "q3_presp.csv")
q3old_all = q3old[q3old["context"] == "all"]
OLD_GRID = np.linspace(4.0, 256.0, 25201)


def old_grid_p_high_radius(ct, factor, threshold):
    """Audit reproduction: old 7-node PCHIP of factor*F_point*P_high, 4-256 m."""
    r = old_q2[old_q2["call_type"] == ct].iloc[0]
    q = q3old_all[q3old_all["call_type"] == ct].sort_values("distance_m")
    p = {"L": float(r["L"]), "U": float(r["U"]),
         "d50": float(r["d50"]), "k": float(r["k"])}
    e = factor * f_logistic4(p, q["distance_m"].to_numpy()) * q["ci_high"].to_numpy()
    pch = PchipInterpolator(q["distance_m"].to_numpy(), e)
    return largest_root(lambda d: pch(d) - threshold, OLD_GRID)


def make_curve_func(ct):
    fpt = lambda d: np.interp(d, GRID, F_GRID[ct]["pt"])
    flo = lambda d: np.interp(d, GRID, F_GRID[ct]["low"])
    fhi = lambda d: np.interp(d, GRID, F_GRID[ct]["high"])
    p = P_FUN[ct]["point"]
    plo = P_FUN[ct]["low"]
    phi = P_FUN[ct]["high"]
    return fpt, flo, fhi, p, plo, phi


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
# 2. effectiveness radius: E=0.5 primary, E=0.6/0.7 supplementary
# ---------------------------------------------------------------------------
radius_rows = []
for ct in CALLS:
    fpt, flo, fhi, p, plo, phi = make_curve_func(ct)
    for t in THRESHOLDS:
        r_pt = largest_root(lambda d: fpt(d) * p(d) - t, GRID)
        r_lo = largest_root(lambda d: flo(d) * plo(d) - t, GRID)
        r_hi = largest_root(lambda d: fhi(d) * phi(d) - t, GRID)
        r_f_lo = largest_root(lambda d: flo(d) * p(d) - t, GRID)
        r_f_hi = largest_root(lambda d: fhi(d) * p(d) - t, GRID)
        r_p_lo = largest_root(lambda d: fpt(d) * plo(d) - t, GRID)
        r_p_hi = largest_root(lambda d: fpt(d) * phi(d) - t, GRID)
        e5_pt = float(fpt(5.0)) * float(p(5.0))
        e5_lo = float(flo(5.0)) * float(plo(5.0))
        e5_hi = float(fhi(5.0)) * float(phi(5.0))
        e200_pt = float(fpt(200.0)) * float(p(200.0))
        e200_lo = float(flo(200.0)) * float(plo(200.0))
        e200_hi = float(fhi(200.0)) * float(phi(200.0))
        note = ("E=0.5 is the effectiveness radius used in the report; "
                "0.6/0.7 are supplementary E levels and are usually unreachable.")
        radius_rows.append({
            "threshold": t, "call_type": ct,
            "radius": r_pt, "radius_low": r_lo, "radius_high": r_hi,
            "status": radius_status(r_pt, e5_pt, e200_pt, t),
            "threshold_basis": "E_effectiveness",
            "radius_low_status": radius_status(r_lo, e5_lo, e200_lo, t),
            "radius_high_status": radius_status(r_hi, e5_hi, e200_hi, t),
            "radius_f_low": r_f_lo, "radius_f_high": r_f_hi,
            "radius_p_low": r_p_lo, "radius_p_high": r_p_hi,
            "radius_p_high_oldgrid": old_grid_p_high_radius(ct, 1.0, t),
            "e_at_5m": e5_pt, "e_low_at_5m": e5_lo, "e_high_at_5m": e5_hi,
            "e_at_200m": e200_pt,
            "n_f_candidates": len(CANDIDATES[ct]),
            "note": note,
        })
radius_df = pd.DataFrame(radius_rows)
radius_df.to_csv(HERE / "q4_radius_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 3. recognition radius on F = 0.5 / 0.6 / 0.7
# ---------------------------------------------------------------------------
def candidate_crossings(ct, threshold, grid=GRID_F):
    out = []
    for c in CANDIDATES[ct]:
        r = largest_root(
            lambda d, cc=c: f_curve(cc["model"], cc["params"], d) - threshold, grid)
        if np.isfinite(r):
            out.append((r, c["source"]))
    return out


rec_rows = []
for ct in CALLS:
    q2row = q2dist[q2dist["call_type"] == ct].set_index("threshold")
    for t in THRESHOLDS:
        r0 = q2row.loc[t]
        rr = candidate_crossings(ct, t)
        rvals = [x[0] for x in rr]
        lo_r, lo_src = min(rr, key=lambda x: x[0])
        hi_r, hi_src = max(rr, key=lambda x: x[0])
        # validate the curve envelope against Q2 v2's own profile/model-form table
        ref_lo = min(float(r0["profile_distance_low_m"]), float(r0["model_form_low_m"]))
        ref_hi = max(float(r0["profile_distance_high_m"]), float(r0["model_form_high_m"]))
        # independent brentq solve vs Q2's own table; 5 cm tolerance
        assert abs(lo_r - ref_lo) < 0.05, (ct, t, lo_r, ref_lo)
        assert abs(hi_r - ref_hi) < 0.05, (ct, t, hi_r, ref_hi)
        assert abs(float(r0["point_distance_m"]) -
                   largest_root(lambda d: f_logistic4(PRIMARY[ct], d) - t, GRID_F)) < 1e-6
        rec_rows.append({
            "threshold": t, "call_type": ct,
            "radius": float(r0["point_distance_m"]),
            "radius_low": float(lo_r), "radius_high": float(hi_r),
            "status": "crossed",
            "ci_low": float(r0["ci_low_m"]), "ci_high": float(r0["ci_high_m"]),
            "ci_type": "same-estimator percentile bootstrap of the weighted fit",
            "profile_low": float(r0["profile_distance_low_m"]),
            "profile_high": float(r0["profile_distance_high_m"]),
            "model_form_low": float(r0["model_form_low_m"]),
            "model_form_high": float(r0["model_form_high_m"]),
            "n_f_candidates": len(rr),
            "low_driver": lo_src, "high_driver": hi_src,
            "basis": "F_recognition",
        })
recognition_df = pd.DataFrame(rec_rows)
recognition_df.to_csv(HERE / "q4_recognition_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 4. expected responders: grid + effective-radius rows
# ---------------------------------------------------------------------------
def responder_row(ct, distance, n, q, p, plo, phi, at_d_star, q_basis, interpretation):
    return {
        "call_type": ct, "distance": float(distance), "N": int(n), "q": float(q),
        "P": float(p), "expected": float(n * q * p),
        "expected_low": float(n * q * plo), "expected_high": float(n * q * phi),
        "at_d_star": bool(at_d_star), "q_basis": q_basis,
        "interpretation": interpretation, "formula": "N*q*P",
    }


resp_rows = []
for ct in CALLS:
    q = P_FUN[ct]["table"]
    for _, x in q.iterrows():
        for n in N_VALUES:
            for qq in Q_VALUES:
                interp = ("all_or_none_upper_bound" if qq == 1.0
                          else "scenario_proportion")
                resp_rows.append(responder_row(
                    ct, x["distance_m"], n, qq, x["p_resp"], x["ci_low"],
                    x["ci_high"], False, "scenario", interp))

# rows at the E=0.5 effectiveness radius d*
d_star = {}
for ct in CALLS:
    r = radius_df[(radius_df["threshold"] == 0.5)
                  & (radius_df["call_type"] == ct)].iloc[0]
    d_star[ct] = float(r["radius"])
    d = d_star[ct]
    p = float(P_FUN[ct]["point"](d))
    plo = float(P_FUN[ct]["low"](d))
    phi = float(P_FUN[ct]["high"](d))
    for n in N_VALUES:
        for qq in Q_VALUES:
            interp = ("all_or_none_upper_bound" if qq == 1.0
                      else "scenario_proportion")
            resp_rows.append(responder_row(
                ct, d, n, qq, p, plo, phi, True, "scenario", interp))
    # independent-bird conversion q = 1-(1-P)^(1/N), monotone in P
    for n in N_VALUES:
        q_alt = 1.0 - (1.0 - p) ** (1.0 / n)
        q_lo = 1.0 - (1.0 - plo) ** (1.0 / n)
        q_hi = 1.0 - (1.0 - phi) ** (1.0 / n)
        resp_rows.append({
            "call_type": ct, "distance": d, "N": int(n), "q": float(q_alt),
            "P": p, "expected": float(n * q_alt),
            "expected_low": float(n * q_lo), "expected_high": float(n * q_hi),
            "at_d_star": True, "q_basis": "independent_bird",
            "interpretation": "independent_bird_expected_count",
            "formula": "N*q with q=1-(1-P)^(1/N)",
        })
resp_df = pd.DataFrame(resp_rows)
resp_df["is_primary"] = (resp_df["at_d_star"] & (resp_df["N"] == 8)
                         & (resp_df["q"] == 1.0) & (resp_df["q_basis"] == "scenario"))
resp_df = resp_df[["call_type", "distance", "N", "q", "P", "expected",
                   "expected_low", "expected_high", "at_d_star", "q_basis",
                   "interpretation", "formula", "is_primary"]]
resp_df.to_csv(HERE / "q4_responders_v2.csv", index=False)
assert (resp_df["distance"].between(5, 200)).all()

# ---------------------------------------------------------------------------
# 5. recognition-threshold x correlation-decay scenarios (F thresholds)
# ---------------------------------------------------------------------------
scen_rows = []
for ct in CALLS:
    # F scenarios use the Q2 acoustic support 4-256 m, not the P support.
    fpt = lambda d, pp=PRIMARY[ct]: f_logistic4(pp, d)
    f_lo_grid, f_hi_grid = envelope(CANDIDATES[ct], GRID_F)
    flo = lambda d: np.interp(d, GRID_F, f_lo_grid)
    fhi = lambda d: np.interp(d, GRID_F, f_hi_grid)
    for t in THRESHOLDS:
        for dec in DECAYS:
            k = 1.0 - dec / 100.0
            r_pt = largest_root(lambda d: k * fpt(d) - t, GRID_F)
            rr = []
            for c in CANDIDATES[ct]:
                r = largest_root(
                    lambda d, cc=c: k * f_curve(cc["model"], cc["params"], d) - t, GRID_F)
                if np.isfinite(r):
                    rr.append(r)
            r_lo = min(rr) if rr else np.nan
            r_hi = max(rr) if rr else np.nan
            f4_pt = k * float(f_logistic4(PRIMARY[ct], 4.0))
            f256_pt = k * float(f_logistic4(PRIMARY[ct], 256.0))
            f4_lo = k * float(envelope(CANDIDATES[ct], np.array([4.0]))[0][0])
            f256_lo = k * float(envelope(CANDIDATES[ct], np.array([256.0]))[0][0])
            f4_hi = k * float(envelope(CANDIDATES[ct], np.array([4.0]))[1][0])
            f256_hi = k * float(envelope(CANDIDATES[ct], np.array([256.0]))[1][0])
            scen_rows.append({
                "threshold": t, "decay": dec, "call_type": ct,
                "radius": r_pt, "low": r_lo, "high": r_hi,
                "status": radius_status(r_pt, f4_pt, f256_pt, t,
                                        beyond_label="beyond_256m"),
                "low_status": radius_status(r_lo, f4_lo, f256_lo, t,
                                            beyond_label="beyond_256m"),
                "high_status": radius_status(r_hi, f4_hi, f256_hi, t,
                                             beyond_label="beyond_256m"),
                "basis": "F_recognition",
                "scaled_threshold": t / k,
            })
scen_df = pd.DataFrame(scen_rows)
scen_df.to_csv(HERE / "q4_scen_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 6. effectiveness E=0.5 under correlation decay
# ---------------------------------------------------------------------------
scen_e_rows = []
for ct in CALLS:
    fpt, flo, fhi, p, plo, phi = make_curve_func(ct)
    for dec in DECAYS:
        k = 1.0 - dec / 100.0
        t = 0.5
        r_pt = largest_root(lambda d: k * fpt(d) * p(d) - t, GRID)
        r_lo = largest_root(lambda d: k * flo(d) * plo(d) - t, GRID)
        r_hi = largest_root(lambda d: k * fhi(d) * phi(d) - t, GRID)
        r_p_hi = largest_root(lambda d: k * fpt(d) * phi(d) - t, GRID)
        r_p_lo = largest_root(lambda d: k * fpt(d) * plo(d) - t, GRID)
        r_f_hi = largest_root(lambda d: k * fhi(d) * p(d) - t, GRID)
        r_f_lo = largest_root(lambda d: k * flo(d) * p(d) - t, GRID)
        e5 = k * float(fpt(5.0)) * float(p(5.0))
        e5_lo = k * float(flo(5.0)) * float(plo(5.0))
        e5_hi = k * float(fhi(5.0)) * float(phi(5.0))
        e200 = k * float(fpt(200.0)) * float(p(200.0))
        e200_lo = k * float(flo(200.0)) * float(plo(200.0))
        e200_hi = k * float(fhi(200.0)) * float(phi(200.0))
        scen_e_rows.append({
            "decay": dec, "call_type": ct,
            "radius": r_pt, "low": r_lo, "high": r_hi,
            "status": radius_status(r_pt, e5, e200, t),
            "low_status": radius_status(r_lo, e5_lo, e200_lo, t),
            "high_status": radius_status(r_hi, e5_hi, e200_hi, t),
            "radius_p_high": r_p_hi, "radius_p_low": r_p_lo,
            "radius_p_high_oldgrid": old_grid_p_high_radius(ct, k, 0.5),
            "radius_f_high": r_f_hi, "radius_f_low": r_f_lo,
            "e_at_5m": e5, "e_low_at_5m": e5_lo, "e_high_at_5m": e5_hi,
            "margin_to_0p5": 0.5 - e5,
            "basis": "E_effectiveness",
        })
scen_e_df = pd.DataFrame(scen_e_rows)
scen_e_df.to_csv(HERE / "q4_scen_e_v2.csv", index=False)

# ---------------------------------------------------------------------------
# 7. weighting sensitivity with the canonical Q2 schemes
# ---------------------------------------------------------------------------
FAMS = list(q2common.FAMILY_ORDER)


def family_arrays(ct):
    return {f: pd.read_csv(q2common.CALL_FILES[ct][f]).to_numpy(dtype=float)
            for f in FAMS}


def weighted_composite(ct, weights, mode):
    fa = family_arrays(ct)
    shape = fa[FAMS[0]].shape
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    out = np.full(shape, np.nan)
    for i in range(shape[0]):
        for j in range(shape[1]):
            vals, ww = [], []
            for fi, f in enumerate(FAMS):
                x = fa[f][i, j]
                if np.isfinite(x):
                    vals.append(float(x))
                    ww.append(w[fi])
            if not vals:
                continue
            if mode == "fisher":
                z = [float(np.arctanh(np.clip(v, 1e-6, 1 - 1e-6))) for v in vals]
                out[i, j] = float(np.tanh(np.average(z, weights=ww)))
            elif mode == "geometric":
                logs = [math.log(float(np.clip(v, 1e-9, None))) for v in vals]
                out[i, j] = float(np.exp(np.average(logs, weights=ww)))
            else:
                raise ValueError(mode)
    return out


def distance_means(arr):
    """Distance means on the seven Q2 acoustic distances (4-256 m)."""
    y = np.nanmean(arr, axis=0)
    cnt = np.sum(np.isfinite(arr), axis=0).astype(float)
    return q2common.DISTANCES.astype(float), y, cnt


def fit_scheme(ct, weights, mode):
    arr = weighted_composite(ct, weights, mode)
    d, y, cnt = distance_means(arr)
    theta0 = q2common.logistic4_theta(q2common.COMMITTED_PARAMETERS[ct])
    seed = 20261128 + sum(map(ord, ct + "logistic4"))
    theta, sse = q2common.fit_logistic4_wls(
        d, y, cnt, seed, n_random_starts=18,
        start_values=theta0, tie_break_theta=theta0)
    return q2common.logistic4_params(theta), float(sse), arr


# validate the equal-weight reconstruction against the shipped Q2 v2 composite
equal_check = weighted_composite("flat", W_EQUAL, "fisher")
ref = q2comp_ref[q2comp_ref["call_type"] == "flat"]
ref_arr = ref.pivot(index="rep_id", columns="distance_m", values="fidelity").to_numpy()
assert equal_check.shape == ref_arr.shape
max_comp_diff = float(np.nanmax(np.abs(equal_check - ref_arr)))
assert max_comp_diff < 1e-12

# old Q2 sensitivity fits + old Q3 P, for comparison only
q2old_sens = pd.read_csv(Q2OLD / "q2_sensitivity_parameters.csv")
q2old_sens_dist = pd.read_csv(Q2OLD / "q2_sensitivity_distances.csv")
old_scheme_name = {"equal": "equal_fisher",
                   "q1_information": "info_fisher",
                   "entropy": "entropy_geometric"}


def old_scheme_params(scheme, ct):
    name = old_scheme_name[scheme]
    return json.loads(q2old_sens[(q2old_sens["scheme"] == name)
                                 & (q2old_sens["call_type"] == ct)]
                      .iloc[0]["parameters_json"])


def old_e_radius(scheme, ct):
    p = old_scheme_params(scheme, ct)
    q = q3old_all[q3old_all["call_type"] == ct].sort_values("distance_m")
    e = f_logistic4(p, q["distance_m"].to_numpy()) * q["p_resp"].to_numpy()
    pch = PchipInterpolator(q["distance_m"].to_numpy(), e)
    return float(brentq(lambda d: float(pch(d)) - 0.5, 4.0, 256.0))


sens_rows = []
for scheme, spec in W_SCHEMES.items():
    w = np.asarray(spec["weights"], dtype=float)
    w = w / w.sum()
    for ct in CALLS:
        params, sse, arr = fit_scheme(ct, w, spec["mode"])
        if scheme == "equal":
            r = q2sel[q2sel["call_type"] == ct].iloc[0]
            diffs = [abs(params["L"] - r["L"]), abs(params["U"] - r["U"]),
                     abs(params["d50"] - r["d50_m"]), abs(params["k"] - r["k_raw_numeric"])]
            assert max(diffs) < 1e-6, (ct, diffs, params)
        p = P_FUN[ct]["point"]
        # E=0.5 effectiveness radius
        r_e = largest_root(lambda d: f_logistic4(params, d) * p(d) - 0.5, GRID)
        e5 = float(f_logistic4(params, 5.0)) * float(p(5.0))
        e200 = float(f_logistic4(params, 200.0)) * float(p(200.0))
        r_e6 = largest_root(lambda d: f_logistic4(params, d) * p(d) - 0.6, GRID)
        sens_rows.append({
            "weight_scheme": scheme, "radius_type": "E_effectiveness",
            "threshold": 0.5, "call_type": ct, "radius": r_e,
            "status": radius_status(r_e, e5, e200, 0.5),
            "w_spectrogram": float(w[0]), "w_amplitude": float(w[1]),
            "w_envelope": float(w[2]), "mode": spec["mode"],
            "L": params["L"], "U": params["U"], "d50_m": params["d50"],
            "k": params["k"], "sse_weighted": sse,
            "e_at_5m": e5, "e_at_200m": e200,
            "e_0p6_radius": r_e6,
            "e_0p6_status": radius_status(r_e6, e5, e200, 0.6),
            "old_reference_radius": old_e_radius(scheme, ct),
            "old_reference_source": "old Q2 sensitivity fit + old Q3 P, 4-256 m PCHIP grid",
        })
        # F recognition radii on the Q2 acoustic support 4-256 m
        for t in THRESHOLDS:
            r_f = largest_root(lambda d, tt=t: f_logistic4(params, d) - tt, GRID_F)
            f5 = float(f_logistic4(params, 4.0))
            f200 = float(f_logistic4(params, 256.0))
            old_match = q2old_sens_dist[(q2old_sens_dist["scheme"] == old_scheme_name[scheme])
                                        & (q2old_sens_dist["call_type"] == ct)
                                        & (np.isclose(q2old_sens_dist["threshold"], t))]
            old_ref = float(old_match["distance_m"].iloc[0]) if len(old_match) else np.nan
            sens_rows.append({
                "weight_scheme": scheme, "radius_type": "F_recognition",
                "threshold": t, "call_type": ct, "radius": r_f,
                "status": radius_status(r_f, f5, f200, t,
                                        beyond_label="beyond_256m"),
                "w_spectrogram": float(w[0]), "w_amplitude": float(w[1]),
                "w_envelope": float(w[2]), "mode": spec["mode"],
                "L": params["L"], "U": params["U"], "d50_m": params["d50"],
                "k": params["k"], "sse_weighted": sse,
                "old_reference_radius": old_ref,
                "old_reference_source": "q2_sensitivity_distances.csv (old Q2 fit)",
            })
sens_df = pd.DataFrame(sens_rows)
sens_df.to_csv(HERE / "q4_sensitivity.csv", index=False)

# ---------------------------------------------------------------------------
# 8. old-Q4 comparison (reproduce the committed equal-weight radii)
# ---------------------------------------------------------------------------
old_radius_method = {}
for ct in CALLS:
    r = old_q2[old_q2["call_type"] == ct].iloc[0]
    o = q3old_all[q3old_all["call_type"] == ct].sort_values("distance_m")
    e_old = f_logistic4({"L": float(r["L"]), "U": float(r["U"]),
                         "d50": float(r["d50"]), "k": float(r["k"])},
                        o["distance_m"].to_numpy()) * o["p_resp"].to_numpy()
    pchip_old = PchipInterpolator(o["distance_m"].to_numpy(), e_old)
    old_radius_method[ct] = float(brentq(lambda d: float(pchip_old(d)) - 0.5, 4.0, 256.0))
old_pub = {"flat": 39.7, "mod": 89.1, "tv": 128.8}
assert all(abs(old_radius_method[ct] - old_pub[ct]) < 0.05 for ct in CALLS)

# old 4 m maximum index (outside the v2 support) for the 20% margin comparison
old_e4 = {}
for ct in CALLS:
    r = old_q2[old_q2["call_type"] == ct].iloc[0]
    o = q3old_all[q3old_all["call_type"] == ct].sort_values("distance_m")
    f4 = float(f_logistic4({"L": float(r["L"]), "U": float(r["U"]),
                            "d50": float(r["d50"]), "k": float(r["k"])}, 4.0))
    p4 = float(o[o["distance_m"] == 4.0]["p_resp"].iloc[0])
    old_e4[ct] = f4 * p4

# ---------------------------------------------------------------------------
# 9. figures
# ---------------------------------------------------------------------------
sci_style.apply_style()

# ---- Figure 1: F and E versus distance -----------------------------------
fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.1), sharex=True)
for col, ct in enumerate(CALLS):
    c = COLOR[ct]
    ax = axes[0, col]
    sci_style.soften(ax)
    ax.fill_between(GRID, F_GRID[ct]["low"], F_GRID[ct]["high"],
                    color=FILL[ct], alpha=0.40, linewidth=0)
    ax.plot(GRID, F_GRID[ct]["pt"], color=c, linewidth=1.6)
    ax.set_xlim(5, 200)
    ax.set_ylim(0, 1.03)
    ax.set_title(CALL_LABEL[ct])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    if col == 0:
        ax.set_ylabel("Signal fidelity F(d)")
    sci_style.panel_label(ax, "abcdef"[col])

    ax = axes[1, col]
    sci_style.soften(ax)
    e_lo_curve = np.interp(GRID, GRID, F_GRID[ct]["low"]) * P_FUN[ct]["low"](GRID)
    e_hi_curve = np.interp(GRID, GRID, F_GRID[ct]["high"]) * P_FUN[ct]["high"](GRID)
    ax.fill_between(GRID, e_lo_curve, e_hi_curve, color=FILL[ct],
                    alpha=0.40, linewidth=0)
    ax.plot(GRID, F_GRID[ct]["pt"] * P_FUN[ct]["point"](GRID), color=c, linewidth=1.6)
    for tt, lw, ls, alpha in [(0.5, 1.0, (0, (4, 3)), 1.0),
                              (0.6, 0.8, (0, (1, 3)), 0.8),
                              (0.7, 0.8, (0, (1, 3)), 0.8)]:
        ax.axhline(tt, color=INK2, linestyle=ls, linewidth=lw, alpha=alpha)
        ax.text(198, tt + 0.012, f"{tt:.1f}", ha="right", va="bottom",
                color=INK2, fontsize=7)
    rr = radius_df[(radius_df["call_type"] == ct) & (radius_df["threshold"] == 0.5)].iloc[0]
    if np.isfinite(rr["radius"]):
        ax.plot([rr["radius"]], [0.5], marker="o", color=c, markersize=4.5,
                markeredgecolor=sci_style.SURFACE, markeredgewidth=0.8, zorder=5)
        ax.axvline(rr["radius"], color=c, linestyle=(0, (1, 2)), linewidth=0.8)
        ax.text(0.04, 0.06,
                f"E=0.5 radius {rr['radius']:.0f} m\nP-upper bound {rr['radius_p_high']:.0f} m\n"
                f"F/P upper {rr['radius_high']:.0f} m\nlower bound not crossed",
                transform=ax.transAxes, ha="left", va="bottom", color=INK2, fontsize=7,
                bbox=dict(facecolor=sci_style.SURFACE, edgecolor="none",
                          alpha=0.85, pad=1.5))
    ax.set_xlim(5, 200)
    ax.set_ylim(0, 0.95)
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    if col == 0:
        ax.set_ylabel("Effectiveness index E(d) = F × P")
    ax.set_xlabel("Distance (m)")
    sci_style.panel_label(ax, "def"[col])

handles = [
    Line2D([0], [0], color=INK2, linewidth=1.6, label="Q2 v2 logistic4 point curve (F)"),
    Patch(facecolor=FILL["flat"], alpha=0.40, edgecolor="none",
          label="Envelope: F k-profile/model-form × P 95% CI"),
    Line2D([0], [0], color=INK2, linewidth=1.0, linestyle=(0, (4, 3)),
           label="E=0.5 effectiveness threshold (0.6/0.7 dotted: supplementary E levels)"),
]
fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
           bbox_to_anchor=(0.5, -0.005))
fig.suptitle("Communication-effectiveness index on the 5–200 m playback support: "
             "E=0.5 is the effectiveness radius", fontsize=10)
fig.tight_layout(rect=(0, 0.05, 1, 0.96))
fig.savefig(FIG / "F_index_v2.pdf", **sci_style.SAVEFIG)
plt.close(fig)

# ---- Figure 2: E=0.5 radius + F-recognition radii ------------------------
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5),
                         gridspec_kw={"width_ratios": [1.0, 1.3]})
ax = axes[0]
sci_style.soften(ax)
for i, ct in enumerate(CALLS):
    c = COLOR[ct]
    r = radius_df[(radius_df["threshold"] == 0.5)
                  & (radius_df["call_type"] == ct)].iloc[0]
    if np.isfinite(r["radius"]):
        ax.plot([i], [r["radius"]], marker="o", color=c, markersize=5,
                markeredgecolor=sci_style.SURFACE, markeredgewidth=0.9, zorder=4)
        ax.plot([i, i], [5, r["radius_p_high"]], color=c, linewidth=1.0,
                linestyle=(0, (3, 2)), alpha=0.9, zorder=2)
        ax.plot([i, i], [r["radius_p_high"], r["radius_high"]], color=c,
                linewidth=0.9, linestyle=(0, (1, 2)), alpha=0.8, zorder=2)
        ax.plot([i - 0.07, i + 0.07], [r["radius_p_high"]] * 2, color=c,
                linewidth=1.0, zorder=2)
        ax.plot([i - 0.07, i + 0.07], [r["radius_high"]] * 2, color=c,
                linewidth=0.9, zorder=2)
        ax.annotate(f"{r['radius']:.0f}", (i, r["radius"]), textcoords="offset points",
                    xytext=(8, 4), ha="left", va="bottom", color=INK, fontsize=8)
        ax.plot([i - 0.20], [old_pub[ct]], marker="s", markerfacecolor="none",
                markeredgecolor=REF, markersize=5, zorder=3)
ax.axhline(5, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
ax.set_xlim(-0.5, 2.5)
ax.set_ylim(0, 200)
ax.set_xticks(range(len(CALLS)))
ax.set_xticklabels(["Flat", "Modulated", "Two-voice"])
ax.set_ylabel("Effective radius at E=0.5 (m)")
ax.set_title("Effectiveness radius, E=0.5")
ax.grid(True, axis="y")
ax.grid(False, axis="x")
ax.text(0.03, 0.97, "lower bound not identified\n(E_low never reaches 0.5)",
        transform=ax.transAxes, ha="left", va="top", color=INK2, fontsize=7,
        bbox=dict(facecolor=sci_style.SURFACE, edgecolor="none", alpha=0.85, pad=1))
sci_style.panel_label(ax, "a")

ax = axes[1]
sci_style.soften(ax)
offsets = {"flat": -0.10, "mod": 0.0, "tv": 0.10}
for ct in CALLS:
    c = COLOR[ct]
    sub = recognition_df[recognition_df["call_type"] == ct].set_index("threshold")
    for j, t in enumerate(THRESHOLDS):
        r = sub.loc[t]
        x = j + offsets[ct]
        ax.plot([x, x], [r["radius_low"], r["radius_high"]], color=c, linewidth=2.0,
                alpha=0.55, zorder=2, solid_capstyle="round")
        ax.plot([x, x], [r["ci_low"], r["ci_high"]], color=c, linewidth=3.2,
                alpha=0.25, zorder=1, solid_capstyle="round")
        ax.plot([x], [r["radius"]], marker="o", color=c, markersize=5,
                markeredgecolor=sci_style.SURFACE, markeredgewidth=0.8, zorder=4)
ax.set_xlim(-0.45, 2.45)
ax.set_ylim(0, 220)
ax.set_xticks(range(len(THRESHOLDS)))
ax.set_xticklabels(["0.5", "0.6", "0.7"])
ax.set_xlabel("Recognition threshold on F")
ax.set_ylabel("Recognition radius (m)")
ax.set_title("Recognition radius, F=0.5/0.6/0.7")
ax.grid(True, axis="y")
ax.grid(False, axis="x")
ax.text(0.03, 0.04, "pale thick bar: same-estimator 95% CI\n"
                    "medium bar: k-profile + model-form range",
        transform=ax.transAxes, ha="left", va="bottom", color=INK2, fontsize=6.5,
        bbox=dict(facecolor=sci_style.SURFACE, edgecolor="none", alpha=0.85, pad=1))
sci_style.panel_label(ax, "b")
handles_fig = [Line2D([0], [0], color=COLOR[ct], linewidth=1.6, marker="o",
                      markersize=5, label=CALL_LABEL[ct]) for ct in CALLS]
handles_fig += [
    Line2D([0], [0], color=INK2, linewidth=1.0, linestyle=(0, (3, 2)),
           label="P-upper bound (F point)"),
    Line2D([0], [0], color=INK2, linewidth=0.9, linestyle=(0, (1, 2)),
           label="F/P upper envelope"),
    Line2D([0], [0], color=REF, linewidth=0, marker="s", markerfacecolor="none",
           markersize=5, label="old equal-weight radius"),
]
fig.legend(handles=handles_fig, loc="lower center", ncol=3, frameon=False,
           fontsize=7, bbox_to_anchor=(0.5, 0.0))
fig.suptitle("Effectiveness radius E=0.5 (index support 5–200 m) and F-recognition radii "
             "(Q2 acoustic support 4–256 m)", fontsize=9)
fig.tight_layout(rect=(0, 0.08, 1, 0.92))
fig.savefig(FIG / "F_radius_v2.pdf", **sci_style.SAVEFIG)
plt.close(fig)

# ---- Figure 3: recognition thresholds x correlation decay ----------------
fig, axes = plt.subplots(3, 3, figsize=(7.2, 6.1), sharex=True, sharey=True)
# Decay is ordinal: single-hue blue ramp, light (0%) -> dark (20%).
decay_cmap = sci_style.sequential_cmap()
decay_face = {d: decay_cmap(0.20 + 0.75 * i / (len(DECAYS) - 1))
              for i, d in enumerate(DECAYS)}
for row, ct in enumerate(CALLS):
    c = COLOR[ct]
    for col, t in enumerate(THRESHOLDS):
        ax = axes[row, col]
        sci_style.soften(ax)
        sub = scen_df[(scen_df["call_type"] == ct)
                      & (scen_df["threshold"] == t)].sort_values("decay")
        x = sub["decay"].to_numpy()
        r = sub["radius"].to_numpy()
        lo = sub["low"].to_numpy()
        hi = sub["high"].to_numpy()
        good = np.isfinite(r)
        band_ok = np.isfinite(lo) & np.isfinite(hi)
        if band_ok.any():
            ax.fill_between(x[band_ok], lo[band_ok], hi[band_ok], color=FILL[ct],
                            alpha=0.40, linewidth=0)
        ax.plot(x[good], r[good], color=c, linewidth=1.6, zorder=4)
        ax.scatter(x[good], r[good], s=20,
                   c=[decay_face[v] for v in x[good]],
                   edgecolors=c, linewidths=0.7, zorder=5)
        for xi, ri in zip(x[~good], r[~good]):
            ax.plot([xi], [6], marker="x", color=c, markersize=5, zorder=4)
            last = xi >= DECAYS[-1]
            ax.annotate("NC", (xi, 6), textcoords="offset points",
                        xytext=(-4, 2) if last else (4, 2),
                        ha="right" if last else "left",
                        color=INK, fontsize=7)
        if np.isfinite(r[0]):
            ax.annotate(f"{r[0]:.0f}", (0, r[0]), textcoords="offset points",
                        xytext=(5, 4), color=INK, fontsize=7)
        ax.axhline(5, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
        ax.set_xlim(-1, 21)
        ax.set_ylim(0, 220)
        ax.set_xticks([0, 5, 10, 20])
        ax.grid(True, axis="y")
        ax.grid(False, axis="x")
        if row == 0:
            ax.set_title(f"F threshold {t:.1f}")
        if row == 2:
            ax.set_xlabel("Correlation decay (%)")
        if col == 0:
            ax.set_ylabel(f"{CALL_LABEL[ct]}\nradius (m)")
        sci_style.panel_label(ax, "abcdefghi"[row * 3 + col])
handles = [Line2D([0], [0], color=INK2, linewidth=1.6, marker="o", markersize=4.5,
                  label="point recognition radius"),
           Patch(facecolor=FILL["flat"], alpha=0.40, edgecolor="none",
                 label="k-profile + model-form range")]
fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
           bbox_to_anchor=(0.5, -0.005))
fig.suptitle("Recognition radius under F-threshold and correlation-decay scenarios "
             "(Q2 acoustic support 4–256 m; NC = not crossed within support).\n"
             "A 20% decay equals an F threshold of 0.625 at 0.5.",
             fontsize=9)
fig.tight_layout(rect=(0, 0.05, 1, 0.95))
fig.savefig(FIG / "F_scen_v2.pdf", **sci_style.SAVEFIG)
plt.close(fig)

# ---- Figure 4: E=0.5 effectiveness under decay ---------------------------
fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
for col, ct in enumerate(CALLS):
    ax = axes[col]
    sci_style.soften(ax)
    c = COLOR[ct]
    sub = scen_e_df[scen_e_df["call_type"] == ct].sort_values("decay")
    x = sub["decay"].to_numpy()
    ax.plot(x, sub["radius"], color=c, linewidth=1.6, zorder=4, label="point")
    ax.scatter(x, sub["radius"], s=20, c=[decay_face[v] for v in x],
               edgecolors=c, linewidths=0.7, zorder=5)
    ax.plot(x, sub["radius_p_high"], color=c, linewidth=1.1,
            linestyle=(0, (3, 2)), label="P-upper (F point)")
    ax.plot(x, sub["high"], color=c, linewidth=1.0, linestyle=(0, (1, 2)),
            label="F/P upper")
    for xi, ri in zip(x, sub["radius"]):
        if not np.isfinite(ri):
            ax.plot([xi], [6], marker="x", color=c, markersize=5)
            last = xi >= DECAYS[-1]
            ax.annotate("NC", (xi, 6), textcoords="offset points",
                        xytext=(-4, 2) if last else (4, 2),
                        ha="right" if last else "left",
                        color=INK, fontsize=7)
    ax.axhline(5, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
    ax.set_xlim(-1, 21)
    ax.set_ylim(0, 200)
    ax.set_xticks([0, 5, 10, 20])
    ax.set_title(CALL_LABEL[ct])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    ax.set_xlabel("Correlation decay (%)")
    if col == 0:
        ax.set_ylabel("E=0.5 radius (m)")
    if col == 2:
        ax.legend(frameon=False, fontsize=7, loc="lower left")
    sci_style.panel_label(ax, "abc"[col])
fig.suptitle("Effectiveness radius E=0.5 under correlation decay: point, P-upper bound, "
             "and F/P upper envelope (NC = point not crossed)", fontsize=9)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(FIG / "F_scen_e_v2.pdf", **sci_style.SAVEFIG)
plt.close(fig)

# ---------------------------------------------------------------------------
# 10. notes.md generated from the written CSVs
# ---------------------------------------------------------------------------
index_df = pd.read_csv(HERE / "q4_index_v2.csv")
radius_df = pd.read_csv(HERE / "q4_radius_v2.csv")
recognition_df = pd.read_csv(HERE / "q4_recognition_v2.csv")
resp_df = pd.read_csv(HERE / "q4_responders_v2.csv")
scen_df = pd.read_csv(HERE / "q4_scen_v2.csv")
scen_e_df = pd.read_csv(HERE / "q4_scen_e_v2.csv")
sens_df = pd.read_csv(HERE / "q4_sensitivity.csv")

# selected index values
sel_d = [5, 50, 100, 150, 200]
idx_rows = []
for ct in CALLS:
    for d in sel_d:
        r = index_df[(index_df["call_type"] == ct) & (index_df["distance_m"] == d)].iloc[0]
        idx_rows.append([ct, f"{d:.0f}", fmt(r["F"], 3),
                         f"{fmt(r['F_low'], 3)}–{fmt(r['F_high'], 3)}",
                         fmt(r["P"], 3), f"{fmt(r['P_low'], 3)}–{fmt(r['P_high'], 3)}",
                         fmt(r["E"], 3), f"{fmt(r['E_low'], 3)}–{fmt(r['E_high'], 3)}"])

# E=0.5 radius table
rad_rows = []
for ct in CALLS:
    r = radius_df[(radius_df["threshold"] == 0.5)
                  & (radius_df["call_type"] == ct)].iloc[0]
    rad_rows.append([ct, fmt(r["radius"], 2), fmt(r["radius_low"], 2),
                     fmt(r["radius_high"], 1), r["status"],
                     fmt(r["radius_p_low"], 1), fmt(r["radius_p_high"], 1),
                     fmt(r["radius_f_low"], 1), fmt(r["radius_f_high"], 1),
                     fmt(r["e_at_5m"], 3), fmt(r["e_low_at_5m"], 3),
                     fmt(r["e_high_at_5m"], 3)])

# E=0.6/0.7 supplementary table
rad_supp_rows = []
for t in [0.6, 0.7]:
    for ct in CALLS:
        r = radius_df[(radius_df["threshold"] == t)
                      & (radius_df["call_type"] == ct)].iloc[0]
        rad_supp_rows.append([f"{t:.1f}", ct, fmt(r["radius"], 1),
                              fmt(r["radius_high"], 1), r["status"],
                              fmt(r["e_at_5m"], 3)])

# recognition table
rec_rows_md = []
for t in THRESHOLDS:
    for ct in CALLS:
        r = recognition_df[(recognition_df["threshold"] == t)
                           & (recognition_df["call_type"] == ct)].iloc[0]
        rec_rows_md.append([f"{t:.1f}", ct, fmt(r["radius"], 1),
                            fmt(r["radius_low"], 1), fmt(r["radius_high"], 1),
                            f"{fmt(r['ci_low'], 1)}–{fmt(r['ci_high'], 1)}",
                            r["low_driver"], r["high_driver"]])

# responders at d*
resp_d_rows = []
for ct in CALLS:
    sub = resp_df[(resp_df["call_type"] == ct) & (resp_df["at_d_star"])
                  & (resp_df["q_basis"] == "scenario")]
    p = float(sub["P"].iloc[0])
    r8 = sub[(sub["N"] == 8) & np.isclose(sub["q"], 1.0)].iloc[0]
    r03 = sub[(sub["N"] == 8) & np.isclose(sub["q"], 0.3)].iloc[0]
    ind = resp_df[(resp_df["call_type"] == ct) & (resp_df["at_d_star"])
                  & (resp_df["q_basis"] == "independent_bird") & (resp_df["N"] == 8)].iloc[0]
    resp_d_rows.append([ct, fmt(d_star[ct], 1), fmt(p, 3),
                        fmt(r8["expected"], 2), fmt(r03["expected"], 2),
                        fmt(ind["q"], 3), fmt(ind["expected"], 2)])

# responders sensitivity range at d* across N,q
resp_sens_rows = []
for ct in CALLS:
    sub = resp_df[(resp_df["call_type"] == ct) & (resp_df["at_d_star"])
                  & (resp_df["q_basis"] == "scenario")]
    resp_sens_rows.append([ct, fmt(sub["expected"].min(), 2),
                           fmt(sub["expected"].max(), 2),
                           fmt(sub["expected_low"].min(), 2),
                           fmt(sub["expected_high"].max(), 2)])

# recognition scenarios table
scen_rows_md = []
for t in THRESHOLDS:
    for dec in DECAYS:
        cells = []
        for ct in CALLS:
            r = scen_df[(scen_df["threshold"] == t) & (scen_df["decay"] == dec)
                        & (scen_df["call_type"] == ct)].iloc[0]
            if np.isfinite(r["radius"]):
                cells.append(f"{r['radius']:.1f} ({fmt(r['low'], 1)}–{fmt(r['high'], 1)})")
            else:
                cells.append("NC")
        scen_rows_md.append([f"{t:.1f}", f"{dec}", cells[0], cells[1], cells[2]])

# effectiveness decay table
scen_e_rows_md = []
for dec in DECAYS:
    cells = []
    for ct in CALLS:
        r = scen_e_df[(scen_e_df["decay"] == dec)
                      & (scen_e_df["call_type"] == ct)].iloc[0]
        pt = f"{r['radius']:.1f}" if np.isfinite(r["radius"]) else "NC"
        cells.append(f"{pt} (P-up {fmt(r['radius_p_high'], 1)}; F/P-up {fmt(r['high'], 1)})")
    scen_e_rows_md.append([f"{dec}", cells[0], cells[1], cells[2]])

# weighting table
w_rows = []
for scheme in ["equal", "q1_information", "entropy"]:
    for ct in CALLS:
        w = sens_df[(sens_df["weight_scheme"] == scheme)
                    & (sens_df["call_type"] == ct)].iloc[0]
        def rr(rt, th):
            q = sens_df[(sens_df["weight_scheme"] == scheme)
                        & (sens_df["call_type"] == ct)
                        & (sens_df["radius_type"] == rt)
                        & (np.isclose(sens_df["threshold"], th))]
            if not len(q):
                return "—"
            x = q.iloc[0]
            return "NC" if not np.isfinite(x["radius"]) else f"{x['radius']:.1f}"
        w_rows.append([scheme, ct, f"{w['w_spectrogram']:.3f}",
                       f"{w['w_amplitude']:.3f}", f"{w['w_envelope']:.3f}",
                       w["mode"], rr("E_effectiveness", 0.5),
                       rr("F_recognition", 0.5), rr("F_recognition", 0.6),
                       rr("F_recognition", 0.7)])

# old vs new weighting comparison
w_old_rows = []
for scheme in ["equal", "q1_information", "entropy"]:
    for ct in CALLS:
        e = sens_df[(sens_df["weight_scheme"] == scheme) & (sens_df["call_type"] == ct)
                    & (sens_df["radius_type"] == "E_effectiveness")].iloc[0]
        f5 = sens_df[(sens_df["weight_scheme"] == scheme) & (sens_df["call_type"] == ct)
                     & (sens_df["radius_type"] == "F_recognition")
                     & (np.isclose(sens_df["threshold"], 0.5))].iloc[0]
        w_old_rows.append([scheme, ct, fmt(e["radius"], 2),
                           fmt(e["old_reference_radius"], 1),
                           fmt(f5["radius"], 1), fmt(f5["old_reference_radius"], 1)])

# old vs new equal radii
old_rows = []
for ct in CALLS:
    r = radius_df[(radius_df["threshold"] == 0.5)
                  & (radius_df["call_type"] == ct)].iloc[0]
    old_rows.append([ct, f"{old_pub[ct]:.1f}", f"{old_radius_method[ct]:.3f}",
                     fmt(r["radius"], 2), fmt(r["radius_p_high"], 1),
                     fmt(r["radius_high"], 1), r["radius_low_status"]])

# F envelope drivers at selected distances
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

# convenience values for the notes
r05 = {ct: radius_df[(radius_df.threshold == 0.5) & (radius_df.call_type == ct)].iloc[0]
       for ct in CALLS}
rec05 = {ct: recognition_df[(recognition_df.threshold == 0.5)
                            & (recognition_df.call_type == ct)].iloc[0] for ct in CALLS}
scen_e_20 = {ct: scen_e_df[(scen_e_df.decay == 20)
                           & (scen_e_df.call_type == ct)].iloc[0] for ct in CALLS}
sens_e = {(s, ct): sens_df[(sens_df.weight_scheme == s)
                           & (sens_df.call_type == ct)
                           & (sens_df.radius_type == "E_effectiveness")].iloc[0]
          for s in ["equal", "q1_information", "entropy"] for ct in CALLS}
sens_e6 = {ct: sens_e[("entropy", ct)] for ct in CALLS}
sens_f7 = {(s, ct): sens_df[(sens_df.weight_scheme == s)
                            & (sens_df.call_type == ct)
                            & (sens_df.radius_type == "F_recognition")
                            & (np.isclose(sens_df.threshold, 0.7))].iloc[0]
           for s in ["equal", "q1_information", "entropy"] for ct in CALLS}

notes = f"""# Q4 v2 analysis notes — effectiveness index, effectiveness radii, and recognition radii

- Date: 2026-11-30
- Agent: Q4-B (revision after Q4-A audit corrections)
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6,
  pandas 3.0.3, scipy 1.18.0, matplotlib 3.11.0).
- Scope: everything under `q4_work/analysis/`; no tracked file was modified.
- Reproduce: `C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py`
  from any working directory (all paths are derived from `__file__`).
  Deterministic; fixed fit seeds `20261128 + sum(ord(call_type + "logistic4"))`;
  no Monte Carlo in this script — the Q3 bootstrap CI is read from CSV.

## 0. Verdict

| Item | Result |
|---|---|
| Support | Index, P and all E-based radii use only the observed 5–200 m playback support (13 Q3 v2 distances); 4 m and 256 m are outside the P support. F-only recognition radii use Q2's acoustic support 4–256 m. |
| Index | `E(d,c) = F(d) × P(d,c)`, an **index, not a probability**. |
| Primary F weighting | **Equal-weight Fisher-z** — this is what Q2 v2 and the old Q4 code actually use. |
| Weight sensitivities | Q1-information (weighted Fisher-z) and entropy (weighted geometric mean), using Q2's canonical weights; **the old paper's invariance claim is false.** |
| Effectiveness radius | E=0.5 only: flat **{fmt(r05['flat']['radius'],2)} m**, mod **{fmt(r05['mod']['radius'],2)} m**, tv **{fmt(r05['tv']['radius'],2)} m** (point). |
| Recognition radii | F=0.5/0.6/0.7: flat {fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='flat')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.6)&(recognition_df.call_type=='flat')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.7)&(recognition_df.call_type=='flat')].radius.iloc[0],1)} m; mod {fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='mod')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.6)&(recognition_df.call_type=='mod')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.7)&(recognition_df.call_type=='mod')].radius.iloc[0],1)} m; tv {fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='tv')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.6)&(recognition_df.call_type=='tv')].radius.iloc[0],1)}/{fmt(recognition_df[(recognition_df.threshold==0.7)&(recognition_df.call_type=='tv')].radius.iloc[0],1)} m (all finite). |
| 20% decay, E=0.5 | All **point** radii not crossed (mod misses by {fmt(scen_e_20['mod']['margin_to_0p5'],4)} on 5–200 m; the old 4 m value was {fmt(0.5-0.8*old_e4['mod'],4)}). With the P upper CI the radii are {fmt(scen_e_20['flat']['radius_p_high'],1)} / {fmt(scen_e_20['mod']['radius_p_high'],1)} / {fmt(scen_e_20['tv']['radius_p_high'],1)} m; with the full F/P upper envelope {fmt(scen_e_20['flat']['high'],1)} / {fmt(scen_e_20['mod']['high'],1)} / {fmt(scen_e_20['tv']['high'],1)} m. The blanket “all not_crossed” is **not** uncertainty-robust. |
| Responders | `N×P` is an **all-or-none upper bound**, not an expected count. At d*, N=8, q=1: {fmt(resp_d_rows[0][3],2)} / {fmt(resp_d_rows[1][3],2)} / {fmt(resp_d_rows[2][3],2)}; with q=0.3: {fmt(resp_d_rows[0][4],2)} / {fmt(resp_d_rows[1][4],2)} / {fmt(resp_d_rows[2][4],2)}; independent-bird conversion (N=8): {fmt(resp_d_rows[0][6],2)} / {fmt(resp_d_rows[1][6],2)} / {fmt(resp_d_rows[2][6],2)}. |

## 1. What the Q4-A audit changed in this revision

| Issue | Old Q4 | This rebuild |
|---|---|---|
| Threshold semantics | 0.5/0.6/0.7 applied to E, labelled “recognition” | 0.5/0.6/0.7 are **F recognition thresholds**; E=0.5 is kept as the **effectiveness radius** |
| Weighting | Paper claimed entropy, code used equal; no sensitivity | Equal-weight Fisher-z is primary; Q1-information and entropy are explicit sensitivities with Q2's canonical weights |
| P support | 4–256 m grid | **5–200 m only**, Q3 v2 `in_support` asserted |
| Responders | `N×P` called expected responders | `N×P` labelled all-or-none upper bound; `N×q×P` and independent-bird conversion reported at d* |
| Uncertainty | point only | P 95% CI and F k-profile/model-form intervals propagated; point vs range labelled |
| 20% decay | “all not_crossed” as a conclusion | point-only status plus P-upper and F/P-upper radii |
| 0.5→0.7 equivalence | claimed | deleted; under `F'=(1-decay)F`, 20% decay equals an **F threshold of 0.625** (≈0.63 if correlations themselves are rescaled) |

## 2. Index definition and data sources

**Index.** `E(d,c) = F(d) × P(d,c)`. Multiplication encodes the requirement that a
call must be both recognisable (F) and acted upon (P); neither factor alone is
communication. E is a dimensionless **index, not a probability**: it is the
product of a fidelity and a response probability, so it lies in [0,1], but it is
not the probability of any event. In particular, **0.6 and 0.7 are not
effectiveness thresholds**; they are recognition thresholds on F and are
reported on F only.

**F(d).** Q2 v2 four-parameter logistic
`F(d) = L + (U−L)/(1+exp(k(d−d50)))`, weighted least squares to the seven Q2
distance means (4–256 m). Parameters:

{md_table(["call_type", "L", "U", "k", "d50 (m)", "SSE (weighted)"],
          [[ct, f"{PRIMARY[ct]['L']:.5f}", f"{PRIMARY[ct]['U']:.5f}",
            f"{PRIMARY[ct]['k']:.5f}", f"{PRIMARY[ct]['d50']:.2f}",
            f"{float(q2sel[q2sel.call_type==ct].sse_weighted.iloc[0]):.6f}"]
           for ct in CALLS])}

**F interval.** At every distance, `F_low`/`F_high` are the pointwise minimum and
maximum over {len(CANDIDATES['flat'])}/{len(CANDIDATES['mod'])}/{len(CANDIDATES['tv'])}
curves (flat/mod/tv): the primary curve, the three alternative model forms
(hill4, weibull4, anchored logistic3), and every k-profile refit inside the 95%
profile ({len(CANDIDATES['flat'])-4}/{len(CANDIDATES['mod'])-4}/{len(CANDIDATES['tv'])-4}
profile fits). This is a **plausibility interval, not a CI**. It mixes a
profile-likelihood range (k) with a model-selection range (form). The same
envelope, solved at F=0.5/0.6/0.7, defines the recognition-radius range.

**P(d).** `q3_presp_v2.csv`, `context="all"`. That context is the **context-free
logit** `ResponseYesNo ~ CallType + Distance + Npenguins` with `Npenguins=8`,
i.e. a model-based marginalisation over contexts (context is dropped, not
averaged with observed context weights). `p_resp` is the mean over 200 robust
bootstrap fits; `ci_low`/`ci_high` are the 2.5/97.5 percentiles. P is claimed
only on the observed playback support 5–200 m; the `in_support` flag is
asserted for every row used.

**E envelope.** `E_low = F_low × P_low`, `E_high = F_high × P_high`, pointwise.
This is an **outer envelope, not a joint 95% CI**: F and P are independent data
sources, and the envelope pairs the low (high) end of each at every distance.
It is deliberately conservative. The narrower P-only propagation (F point,
P CI) is reported separately.

### 2.1 Input snapshot

The Q2 v2 profile files were regenerated at 00:36 during this build; the
numbers below are from the files as read by this run. `q4_input_snapshot.csv`
records the same hashes for audit.

{md_table(["file", "mtime", "SHA-256 (16)", "rows"],
          [[r["file"], r["mtime"], r["sha256_16"], r["rows"]]
           for _, r in snapshot_df.iterrows()])}

## 3. Support: 5–200 m for P/E; 4–256 m for F-only recognition

| Distance | Status | Reason |
|---|---|---|
| 4 m | **outside P support** | Below the minimum observed playback distance (5 m); Q3 v2 has no 4 m response prediction. No index or E radius is reported there. |
| 5–200 m | in support | 13 observed distances with Q3 v2 predictions and CIs; used for E and all P-based quantities. |
| 256 m | **outside P support** | Q2 has observed 256 m fidelity means ({fmt(float(q2dist[q2dist.call_type=='flat'].observed_256_mean.iloc[0]),3)} / {fmt(float(q2dist[q2dist.call_type=='mod'].observed_256_mean.iloc[0]),3)} / {fmt(float(q2dist[q2dist.call_type=='tv'].observed_256_mean.iloc[0]),3)} for flat/mod/tv), but Q3 v2 has no 256 m response prediction. |

`q4_index_v2.csv` contains 3 × 13 = 39 rows, all `support_status="in_support"`.
The old 4 m and 256 m index rows are withdrawn. The F-only recognition radii
(`q4_recognition_v2.csv`) use Q2's acoustic support 4–256 m because they do not
involve P; the tv F=0.5 upper range reaches 204 m, which is an F uncertainty
statement, not a response-supported index distance.

## 4. Index values (selected distances; full table in `q4_index_v2.csv`)

{md_table(["call_type", "d (m)", "F", "F range", "P", "P range", "E", "E range"], idx_rows)}

At the point estimate E crosses 0.5 at
{fmt(r05['flat']['radius'],1)} / {fmt(r05['mod']['radius'],1)} / {fmt(r05['tv']['radius'],1)} m
(flat/mod/tv). By 150 m E is
{fmt(float(index_df[(index_df.call_type=='flat')&(index_df.distance_m==150)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='mod')&(index_df.distance_m==150)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='tv')&(index_df.distance_m==150)].E.iloc[0]),3)}.
The lower envelope is below 0.5 everywhere on the support.

### 4.1 Which curves drive the F interval

{md_table(["call_type", "d (m)", "F_low", "driver of F_low", "F_high", "driver of F_high"], driver_rows)}

The upper envelope at long range is often driven by the anchored logistic3,
which has no fitted noise floor (U=1). For tv that form has weighted SSE
0.01983 versus 0.00719 for logistic4, so the tv upper envelope is a
conservative model-form bound rather than an equally good fit. The tv
k-profile also touches the grid ceiling (k_high = 50; the fitted curve is
clipped at k=exp(2)=7.389 by the parameter transform), i.e. tv steepness is not
identified above that value.

## 5. Effectiveness radius: E=0.5 (the only E threshold used)

`q4_radius_v2.csv`. All radii solve the relevant curve on 5 ≤ d ≤ 200 m; the
largest crossing is used (some pointwise P CI bounds are not monotone). Only
the E=0.5 row is an effectiveness radius; the E=0.6/0.7 rows are kept only as
a supplementary E-level diagnostic and are not recognition thresholds.

{md_table(["call_type", "radius", "radius_low", "radius_high", "status",
           "P-only low", "P-only high", "F-only low", "F-only high",
           "E(5 m)", "E_low(5 m)", "E_high(5 m)"], rad_rows)}

Key facts:

- Point radii at E=0.5: flat {fmt(r05['flat']['radius'],2)} m, mod {fmt(r05['mod']['radius'],2)} m,
  tv {fmt(r05['tv']['radius'],2)} m.
- **The lower bound is not identified.** `E_low(5 m)` is
  {fmt(r05['flat']['e_low_at_5m'],3)} / {fmt(r05['mod']['e_low_at_5m'],3)} /
  {fmt(r05['tv']['e_low_at_5m'],3)} (flat/mod/tv), all below 0.5, so the joint
  lower envelope never reaches 0.5 on the support and `radius_low` is undefined
  (`radius_low_status = not_crossed`). The F-only ranges are finite and much
  narrower: flat {fmt(r05['flat']['radius_f_low'],1)}–{fmt(r05['flat']['radius_f_high'],1)} m,
  mod {fmt(r05['mod']['radius_f_low'],1)}–{fmt(r05['mod']['radius_f_high'],1)} m,
  tv {fmt(r05['tv']['radius_f_low'],1)}–{fmt(r05['tv']['radius_f_high'],1)} m.
- **P-only upper bounds** (F at its point curve): flat {fmt(r05['flat']['radius_p_high'],1)} m,
  mod {fmt(r05['mod']['radius_p_high'],1)} m, tv {fmt(r05['tv']['radius_p_high'],1)} m.
  **Joint F/P upper bounds:** flat {fmt(r05['flat']['radius_high'],1)} m,
  mod {fmt(r05['mod']['radius_high'],1)} m, tv {fmt(r05['tv']['radius_high'],1)} m.
  The audit's 66.4/123.9/174.0 m are reproduced **exactly** as the old 7-node
  PCHIP interpolation of `E = F_point × P_high` (66.36/123.89/173.95; the
  `radius_p_high_oldgrid` column of `q4_radius_v2.csv`). They are
  coarse-grid interpolation artifacts: the continuous P-only solve gives
  {fmt(r05['flat']['radius_p_high'],1)}/{fmt(r05['mod']['radius_p_high'],1)}/
  {fmt(r05['tv']['radius_p_high'],1)} m, and a 13-node PCHIP gives
  66.5/125.1/133.0. The tv value is the largest artifact (174.0 vs 130.5)
  because the old grid jumps from 128 m to 256 m while F drops sharply just
  after 131 m. The joint F/P upper envelope is 73.6/140.1/175.2 m. Both
  decompositions are in the CSV, so the range is not hidden.
- The P-only lower bound is below 0.5 at the support endpoints for flat and mod
  and only touches 0.5 in a non-monotone pocket for tv
  (largest crossing {fmt(r05['tv']['radius_p_low'],1)} m); the joint lower
  envelope never reaches 0.5. The honest statement is “lower bound not
  identified”, not “radius = 0”.

### 5.1 Supplementary E=0.6/0.7 rows (not recognition thresholds)

{md_table(["E threshold", "call_type", "radius", "F/P upper", "status", "E(5 m)"], rad_supp_rows)}

E=0.6 is unreachable for flat (E(5 m)=0.595 on 5–200 m; the old 4 m value was
0.597). E=0.7 is unreachable for all three call types at the point estimate
(max E = {fmt(float(index_df[(index_df.call_type=='flat')&(index_df.distance_m==5)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='mod')&(index_df.distance_m==5)].E.iloc[0]),3)} /
{fmt(float(index_df[(index_df.call_type=='tv')&(index_df.distance_m==5)].E.iloc[0]),3)}
at 5 m; the old 4 m values were 0.597/0.624/0.612). These rows are retained
only to make the unreachability explicit; they must not be described as
recognition thresholds.

## 6. Recognition radii: F=0.5/0.6/0.7

`q4_recognition_v2.csv` solves F(d)=0.5/0.6/0.7 on the **Q2 acoustic support
4–256 m** (recognition is an F quantity; the index and P remain restricted to
5–200 m). `radius_low`/`radius_high` are the min/max over the k-profile refits
and the distinct model forms; `ci_low`/`ci_high` are Q2 v2's same-estimator
bootstrap CI. These are the radii that answer the problem's “recognition
threshold” scenarios. Point radii are all inside 200 m; the tv F=0.5 upper
range reaches {fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='tv')].radius_high.iloc[0],1)} m,
which is an F-only uncertainty range, not a P-supported index distance.

{md_table(["F threshold", "call_type", "radius", "range low", "range high",
           "same-estimator 95% CI", "low driver", "high driver"], rec_rows_md)}

All nine recognition radii are finite; unlike E=0.6/0.7, the F thresholds are
reachable for every call type. The recognition ranges are wide where the
k-profile or model-form uncertainty is large (e.g. tv F=0.5 spans
{fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='tv')].radius_low.iloc[0],1)}–{fmt(recognition_df[(recognition_df.threshold==0.5)&(recognition_df.call_type=='tv')].radius_high.iloc[0],1)} m).

## 7. Expected responders: group-level upper bound and q scenarios

Primary definition and interpretation:

- `P(d)` is a **group-level any-response probability** from a trial-level
  `ResponseYesNo` model with `Npenguins=8`. Therefore `R = N × P` is an
  **all-or-none upper bound** (“all N respond whenever the group responds”),
  **not** the expected number of responding individuals.
- Expected individuals are reported as `R = N × q × P` with
  N∈{{3,8,15}} and q∈{{0.3,0.5,0.7,1.0}}. **q is a scenario for the
  responding proportion, not an estimated parameter**; Data02 does not provide
  clean individual counts.
- An independent-bird alternative uses `q = 1 − (1 − P)^(1/N)`, which is the
  per-bird probability implied by independent responses and a group-level
  any-response probability P; then the expected count is Nq. This is an
  assumption, not a measurement.

N=8 is the Data02 median group size (quartiles 3 and 15; mean 10.8; 139
experiments).

The CSV carries a `formula` column: scenario rows use `N*q*P`; the
independent-bird rows use `N*q` with `q=1-(1-P)^(1/N)` (so their `expected`
is not `N*q*P`). `at_d_star` marks the rows evaluated at the E=0.5 radius
(36 d* scenario rows plus 9 independent-bird rows). At d*:

{md_table(["call_type", "d* (m)", "P(d*)", "N×P (upper bound, N=8)", "N×q×P (q=0.3)",
           "independent q (N=8)", "independent Nq"], resp_d_rows)}

Across the N×q scenario grid at d*:

{md_table(["call_type", "min expected", "max expected", "min low", "max high"], resp_sens_rows)}

The old file reported only eight grid distances and only N×P; it did not answer
“alongside d*” and mislabelled the upper bound as an expected count.

## 8. Scenario A: recognition threshold × correlation decay (F thresholds)

`q4_scen_v2.csv`. Definition: `F'(d) = (1 − decay/100) × F(d)`; thresholds
0.5/0.6/0.7 are **F recognition thresholds**. Cell format: point radius
(recognition range low–high); `NC` = point curve never reaches the threshold
on the 4–256 m acoustic support. The `scaled_threshold` column is
`threshold/(1−decay)`; e.g. at
20% decay and threshold 0.5 it is 0.625, which is the correct F-threshold
equivalent of a 20% correlation loss (not 0.7). When the point curve is not
crossed but some profile/model-form curves are (e.g. tv F=0.7 at 10% decay),
`low`/`high` refer to those alternative curves' near-colony crossings; they do
not create a point radius.

{md_table(["F threshold", "decay %", "flat", "mod", "tv"], scen_rows_md)}

The old claim “a 20% loss of correlation is equivalent to raising the
recognition threshold from 0.5 to 0.7” is **deleted**. Under the stated
operational scaling the equivalent F threshold is exactly **0.625**; if the
underlying correlations are rescaled as r→0.8r before recomputing the Fisher
composite, F falls by about 21–21.5%, giving an equivalent threshold near
**0.63**. Either way it is not 0.7. The old equivalence also compared an
F threshold with an E quantity, which is a category error.

## 9. Scenario B: effectiveness E=0.5 under correlation decay

`q4_scen_e_v2.csv`. The effectiveness index is scaled as `E' = (1−decay) × E`
and solved at E=0.5. This is a separate question from the recognition
scenarios: it asks when the product of recognition and response crosses the
effectiveness criterion.

{md_table(["decay %", "flat", "mod", "tv"], scen_e_rows_md)}

At 20% decay **all point radii are not crossed**, but the margin for mod is
only {fmt(scen_e_20['mod']['margin_to_0p5'],4)} on 5–200 m (E(5 m)=
{fmt(scen_e_20['mod']['e_at_5m'],5)}; the old 4 m value was
{fmt(0.8*old_e4['mod'],5)}, a margin of {fmt(0.5-0.8*old_e4['mod'],4)}, which is
the audit's 0.0006). With the P upper CI the radii are
{fmt(scen_e_20['flat']['radius_p_high'],1)} / {fmt(scen_e_20['mod']['radius_p_high'],1)} /
{fmt(scen_e_20['tv']['radius_p_high'],1)} m; with the full F/P upper envelope they are
{fmt(scen_e_20['flat']['high'],1)} / {fmt(scen_e_20['mod']['high'],1)} /
{fmt(scen_e_20['tv']['high'],1)} m. The audit's 36.7/80.6/111.4 m are reproduced
**exactly** as the old 7-node PCHIP interpolation of
`0.8 × F_point × P_high` (36.67/80.59/111.37; the `radius_p_high_oldgrid`
column of `q4_scen_e_v2.csv`). They are coarse-grid artifacts; the continuous
solve gives
{fmt(scen_e_20['flat']['radius_p_high'],1)}/{fmt(scen_e_20['mod']['radius_p_high'],1)}/
{fmt(scen_e_20['tv']['radius_p_high'],1)} m. The tv difference (111.4 vs 126.8)
comes from the old grid's 128→256 m gap: F is still ~0.77 at 120 m and P_high
is ~0.88, so the continuous crossing is 126.8 m, while PCHIP through the 128
and 256 nodes bends the curve to 111.4 m. Both P-only and joint-upper values
are in the CSV, so the conclusion does not depend on which one is quoted:
**the blanket “all not_crossed” is not robust once P uncertainty is included.**

## 10. F-composite weighting sensitivity (canonical Q2 schemes)

The primary F is the **equal-weight Fisher-z** composite
(`tanh(mean_j arctanh r_j)`), exactly as Q2 v2 and the old Q4 code. The two
sensitivity schemes are Q2's own:

- **q1_information**: weighted Fisher-z with weights
  {W_Q1[0]:.3f}/{W_Q1[1]:.3f}/{W_Q1[2]:.3f} (spectrogram/amplitude/envelope).
- **entropy**: weighted **geometric** mean of the raw family correlations with
  weights {W_ENT[0]:.4f}/{W_ENT[1]:.4f}/{W_ENT[2]:.4f}. This is not a weighted
  Fisher-z mean; the distinction matters, because the geometric mean is much
  lower in the near field.

The equal-weight refit reproduces the shipped Q2 v2 parameters (max parameter
difference < 1e-6). Results with Q3 v2 P (full table in `q4_sensitivity.csv`):

{md_table(["scheme", "call_type", "w_spec", "w_amp", "w_env", "mode",
           "E=0.5 radius", "F=0.5", "F=0.6", "F=0.7"], w_rows)}

Old-versus-new (old = old Q2 sensitivity fit + old Q3 P on the 4–256 m grid;
new = Q2 v2 composite + Q3 v2 P; E radii solved continuously on 5–200 m, F
radii on 4–256 m):

{md_table(["scheme", "call_type", "new E=0.5", "old E=0.5", "new F=0.5", "old F=0.5"], w_old_rows)}

**The old paper's invariance claim is false.** At E=0.5 the ordering
tv > mod > flat happens to survive all three schemes, but the magnitudes do
not: flat moves from {fmt(sens_e[('equal','flat')]['radius'],1)} m (equal) to
{fmt(sens_e[('entropy','flat')]['radius'],1)} m (entropy), a 53% reduction;
tv moves from {fmt(sens_e[('equal','tv')]['radius'],1)} to
{fmt(sens_e[('entropy','tv')]['radius'],1)} m; Q1-information moves flat to
{fmt(sens_e[('q1_information','flat')]['radius'],1)} m and mod to
{fmt(sens_e[('q1_information','mod')]['radius'],1)} m. At high recognition
thresholds the **ranking flips**: at F=0.7, equal gives tv
{fmt(sens_f7[('equal','tv')]['radius'],1)} > mod {fmt(sens_f7[('equal','mod')]['radius'],1)}
> flat {fmt(sens_f7[('equal','flat')]['radius'],1)}; entropy gives mod
{fmt(sens_f7[('entropy','mod')]['radius'],1)} > tv
{fmt(sens_f7[('entropy','tv')]['radius'],1)} > flat
{fmt(sens_f7[('entropy','flat')]['radius'],1)}. At E=0.6, the entropy scheme
has E(5 m) = {fmt(sens_e6['flat']['e_at_5m'],3)} /
{fmt(sens_e6['mod']['e_at_5m'],3)} / {fmt(sens_e6['tv']['e_at_5m'],3)} and no
crossing for any call type, whereas equal gives crossings for mod and tv and
Q1-information gives crossings for all three (`e_0p6_status` in
`q4_sensitivity.csv`). The choice of weighting must therefore be stated and
the sensitivity reported; it cannot be dismissed as invariant.

One numerical correction to the audit's old sensitivity table: the old
q1-information tv E=0.5 radius of 141.1 m is a **coarse-grid PCHIP artifact**.
The q1-information tv logistic drops sharply just after 128 m; solving the
continuous curve gives {fmt(sens_e[('q1_information','tv')]['radius'],2)} m.
The old entropy and Q1-information flat/mod values are reproduced by our
implementation, so this is a grid effect, not a scheme difference.

## 11. Comparison with the old Q4 radii (equal weight)

The committed old radii were 39.7 / 89.1 / 128.8 m (flat/mod/tv) at E=0.5.
Reproducing the old method (PCHIP interpolation of E on the old 4–256 m,
7-node grid with the old `q2_fit` and `q3_presp`) gives
{old_radius_method['flat']:.3f} / {old_radius_method['mod']:.3f} / {old_radius_method['tv']:.3f} m.

{md_table(["call_type", "old published", "old method reproduced", "new E=0.5 point",
           "P-only upper", "F/P upper", "new lower status"], old_rows)}

New point radii differ from the old by
{r05['flat']['radius']-old_pub['flat']:+.2f} /
{r05['mod']['radius']-old_pub['mod']:+.2f} /
{r05['tv']['radius']-old_pub['tv']:+.2f} m (flat/mod/tv). Causes:

1. **Grid/interpolation.** The old radius interpolated E with PCHIP on seven
   nodes (4, 8, …, 256); the new radius evaluates the continuous F(d)·P(d) with
   P PCHIP on 13 nodes (5–200). The old grid's largest gap is 64→128 m, exactly
   where the mod crossing lies; PCHIP through that gap moves the mod crossing
   by about 2.9 m.
2. **P source.** Old and new context="all" P curves agree to <0.004 at shared
   distances (max |Δ| ≈ 0.0022 at 200 m), so P source is a minor contributor;
   the new grid adds 50/100/150 m and removes 4/256 m.
3. **F source.** The old `q2_fit` and Q2 v2 logistic4 parameters are
   numerically identical (delta ~1e-9), so F is not a source of the difference.

## 12. Estimability and caveats

1. **P(d) is identified only on 5–200 m.** No statement is made beyond 200 m,
   and no index or radius is reported at 4 m or 256 m. The 256 m Q2 fidelity
   means exist, but without Q3 response support there is no defensible E(256).
2. **“context=all” is a context-free model**, not an average over the observed
   context mix. It answers a marginal call-type/distance question.
3. **F and P envelopes are not CIs and cannot be combined into one.** `E_low`/
   `E_high` are pointwise outer bounds; no joint coverage is claimed. The F part
   mixes a 95% profile-likelihood range in k with a model-form range; the P part
   is a 95% bootstrap CI. `E_low` pairs the lowest F with the lowest P at every
   distance, which is why the joint lower bound is not identified.
4. **tv steepness is not identified.** The k profile touches the grid ceiling
   (k_high = 50; the curve transform clips k at exp(2) = 7.389). The near-field
   tv index is bounded by U, but the transition location is uncertain.
5. **The anchored logistic3 upper envelope is conservative for tv.** Its
   weighted SSE is 0.01983 versus 0.00719 for logistic4; it is included because
   Q2 v2 reports it as a distinct model form, not because it fits equally well.
6. **Threshold semantics.** 0.5/0.6/0.7 are recognition thresholds on F. Only
   E=0.5 is an effectiveness radius. Reporting E=0.6/0.7 as “recognition
   scenarios” is wrong; E=0.7 is unreachable at the point estimate for all
   call types, and E=0.6 is unreachable for flat.
7. **Responders.** `N×P` is an all-or-none upper bound, not an expected count.
   N=8 is the sample median group size; q is a scenario, not an estimate.
   Data02 does not provide clean individual responder counts (the VR columns
   do not match Npenguins in 27/139 call rows), so the independent-bird
   conversion is an assumption, not a measurement.
8. **Non-monotone CI bounds.** Some P CI endpoints are not monotone in
   distance, so an envelope can have more than one crossing. Radii are defined
   as the **largest** crossing. This affects only a few P-only crossings.
9. **Q3 bootstrap size.** P CIs use 200 bootstrap replicates; Monte Carlo error
   in the CI endpoints is not propagated separately.
10. **E is an index, not a probability.** Its scale is the product of two
    bounded factors; comparisons are meaningful, absolute probability
    statements are not.

## 13. File manifest

| File | Rows | Content |
|---|---|---|
| `q4_index_v2.csv` | 39 | call_type × 13 distances; F/F_low/F_high, P/P_low/P_high, E/E_low/E_high, support_status |
| `q4_radius_v2.csv` | 9 | E thresholds 0.5/0.6/0.7; point radius, joint lower/upper, statuses, P-only/F-only decomposition |
| `q4_recognition_v2.csv` | 9 | F=0.5/0.6/0.7 recognition radius, k-profile/model-form range, same-estimator CI |
| `q4_responders_v2.csv` | 513 | grid (468) + d* scenario rows (36) + d* independent-bird rows (9) |
| `q4_scen_v2.csv` | 36 | F-threshold × decay × call_type; point radius, range, statuses, scaled threshold |
| `q4_scen_e_v2.csv` | 12 | E=0.5 × decay × call_type; point, P-only and F/P upper radii |
| `q4_sensitivity.csv` | 36 | canonical equal/Q1-information/entropy schemes; E=0.5 and F=0.5/0.6/0.7 radii; old references |
| `q4_input_snapshot.csv` | 10 | input file, mtime, size, SHA-256 prefix, row count |
| `figures/F_index_v2.pdf` | — | F(d), E(d), envelopes, E=0.5 and unreachable 0.6/0.7 levels |
| `figures/F_radius_v2.pdf` | — | (a) E=0.5 effectiveness radius with ranges; (b) F recognition radii 0.5/0.6/0.7 |
| `figures/F_scen_v2.pdf` | — | recognition radius vs decay for 3 F thresholds × 3 call types |
| `figures/F_scen_e_v2.pdf` | — | E=0.5 effectiveness radius vs decay (point, P-upper, F/P upper) |
| `build_q4_v2.py` | — | deterministic, repo-relative build script |
| `notes.md` | — | this file |

All figures are vector PDFs with DejaVu Sans and `pdf.fonttype=42`.
"""

(HERE / "notes.md").write_text(notes, encoding="utf-8")

print("wrote q4_index_v2.csv rows=%d" % len(index_df))
print("wrote q4_radius_v2.csv rows=%d" % len(radius_df))
print("wrote q4_recognition_v2.csv rows=%d" % len(recognition_df))
print("wrote q4_responders_v2.csv rows=%d" % len(resp_df))
print("wrote q4_scen_v2.csv rows=%d" % len(scen_df))
print("wrote q4_scen_e_v2.csv rows=%d" % len(scen_e_df))
print("wrote q4_sensitivity.csv rows=%d" % len(sens_df))
print("max |equal composite - q2_composite_v2| = %.3e" % max_comp_diff)
for ct in CALLS:
    r = radius_df[(radius_df.threshold == 0.5) & (radius_df.call_type == ct)].iloc[0]
    print("E=0.5 %-4s point %.2f  P-upper %.1f  F/P-upper %.1f  (low %s)"
          % (ct, r["radius"], r["radius_p_high"], r["radius_high"],
             r["radius_low_status"]))
for ct in CALLS:
    vals = [recognition_df[(recognition_df.threshold == t)
                           & (recognition_df.call_type == ct)].radius.iloc[0]
            for t in THRESHOLDS]
    print("F thresholds %-4s %.1f / %.1f / %.1f" % (ct, *vals))
for scheme in ["equal", "q1_information", "entropy"]:
    print("weights %-15s E=0.5: %.2f / %.2f / %.2f"
          % (scheme, *(sens_e[(scheme, ct)]["radius"] for ct in CALLS)))
print("old radii reproduced:", {ct: round(old_radius_method[ct], 3) for ct in CALLS})
print("figures:", sorted(p.name for p in FIG.glob("*.pdf")))
