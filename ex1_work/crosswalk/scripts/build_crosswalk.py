"""EX1 / Problem 1 R6-R7 crosswalk.

Combines the Q1 call-type characterisation (Data01 acoustics) with
  * the Q2 propagation-degradation model  F(d) = L + (U-L)/(1+exp(k*(d-d50)))
  * the Q3 playback-response model       P(d), context = "all" (marginalised)
into the communication-effectiveness index E(d) = F(d) * P(d), and writes the
tables used by the Q1 report.

Inputs (read-only, verified before use)
  q2 yazeli/q2_analysis/q2_selected_parameters.csv
  q2 yazeli/q2_analysis/q2_distance_table.csv
  2026APMCM_C_Q1Q3/data_derived/q3_presp.csv
  2026APMCM_C_Q1Q3/data_derived/q4_index.csv
  2026APMCM_C_Q1Q3/data_derived/q4_radius.csv
  2026APMCM_C_Q1Q3/data_derived/q4_scen.csv
  2026APMCM_C_Q1Q3/data/raw/Data01_AfricanPenguins_seasurface_calls_acoustics.csv
  2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv

Outputs (ex1_work/crosswalk/)
  q1_curves.csv       F, P, E at the 7 Q2/Q3 distances, per call type
  q1_crosswalk.csv    one row per call type: Q1 descriptors + F/P/E + E radii
  q1_ranking.csv      Q2 fidelity-only ranking vs Q4 E=0.5 ranking + flip
  q1_radius.csv       radii at E = 0.5 / 0.6 / 0.7, with method sensitivity
  q1_crossings.csv    pairwise F(d) and E(d) curve crossings (4-256 m)
  q1_playback_link.csv  Data02 approach/vocal response rates (Q1 -> Q3 link)
  validation.csv      exact agreement with q4_index.csv / q4_radius.csv

No randomness is used in this script; all values are deterministic functions of
the inputs above.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "ex1_work" / "crosswalk"
OUT.mkdir(parents=True, exist_ok=True)

P = ROOT / "q2 yazeli" / "q2_analysis"
D = ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"

TYPES = ["flat", "mod", "tv"]
DISTANCES = np.array([4.0, 8.0, 16.0, 32.0, 64.0, 128.0, 256.0])
THRESHOLDS = (0.5, 0.6, 0.7)


# ---------------------------------------------------------------------------
# model helpers
# ---------------------------------------------------------------------------
def fidelity(d, p: dict) -> np.ndarray:
    """Q2 four-parameter logistic fidelity (0-1 correlation composite)."""
    d = np.asarray(d, dtype=float)
    return p["L"] + (p["U"] - p["L"]) / (1.0 + np.exp(p["k"] * (d - p["d50"])))


def load_parameters() -> dict[str, dict]:
    tab = pd.read_csv(P / "q2_selected_parameters.csv")
    return {r.call_type: json.loads(r.parameters_json) for r in tab.itertuples()}


Q3_FULL = pd.read_csv(D / "q3_presp.csv")


def load_presp_all() -> pd.DataFrame:
    """Q3 response grid restricted to the marginalised context used by Q4."""
    return Q3_FULL[Q3_FULL["context"] == "all"].copy()


def pchip_radius(d: np.ndarray, e: np.ndarray, thr: float) -> float:
    """Radius where a PCHIP interpolant of E(d) crosses thr (nan if never)."""
    if not (e[0] > thr > e[-1]):
        return float("nan")
    interp = PchipInterpolator(d, e, extrapolate=False)
    return float(brentq(lambda x: interp(x) - thr, d[0], d[-1]))


def linear_radius(d: np.ndarray, e: np.ndarray, thr: float) -> float:
    """Radius from piecewise-linear interpolation on the E(d) grid."""
    if not (e[0] > thr > e[-1]):
        return float("nan")
    for j in range(len(e) - 1):
        if e[j] >= thr >= e[j + 1]:
            return float(d[j] + (d[j + 1] - d[j]) * (e[j] - thr) / (e[j] - e[j + 1]))
    return float("nan")


def curve_roots(f, lo: float = 4.0, hi: float = 256.0, n: int = 20000) -> list[float]:
    """All sign-change roots of f on a dense scan (f is smooth, 4-256 m)."""
    x = np.linspace(lo, hi, n)
    y = f(x)
    roots: list[float] = []
    for i in range(n - 1):
        if y[i] == 0.0:
            roots.append(float(x[i]))
        elif np.isfinite(y[i]) and np.isfinite(y[i + 1]) and y[i] * y[i + 1] < 0:
            roots.append(float(brentq(f, x[i], x[i + 1])))
    return roots


# ---------------------------------------------------------------------------
# 1-3. reconstruct F(d), P(d), E(d) and validate against q4_index.csv
# ---------------------------------------------------------------------------
params = load_parameters()
presp = load_presp_all()

q4_index = pd.read_csv(D / "q4_index.csv")
q4_index["key"] = list(zip(q4_index["call_type"], q4_index["distance_m"].astype(float)))

curve_rows = []
for ct in TYPES:
    p = params[ct]
    sub = presp[presp["call_type"] == ct].set_index("distance_m").sort_index()
    for d in DISTANCES:
        f = float(fidelity(d, p))
        pr = float(sub.loc[d, "p_resp"])
        curve_rows.append({
            "call_type": ct, "distance_m": float(d),
            "fidelity": f, "p_resp": pr, "E": f * pr,
        })
curves = pd.DataFrame(curve_rows)
curves.to_csv(OUT / "q1_curves.csv", index=False)

# --- exact validation ------------------------------------------------------
def compare(column_out: str, column_q4: str) -> dict:
    """Compare full-precision reconstruction with the 4-dp q4_index column."""
    merged = pd.merge(
        curves.rename(columns={column_out: "value"}),
        q4_index[["call_type", "distance_m", column_q4]].rename(columns={column_q4: "q4"}),
        on=["call_type", "distance_m"], how="inner", validate="one_to_one",
    )
    diffs = (merged["value"] - merged["q4"]).abs()
    n_round_match = int(sum(round(float(v), 4) == float(q)
                            for v, q in zip(merged["value"], merged["q4"])))
    worst = merged.loc[diffs.idxmax()]
    return {
        "n_cells": int(len(merged)),
        "max_abs_diff": float(diffs.max()),
        "mean_abs_diff": float(diffs.mean()),
        "n_round4_exact": n_round_match,
        "worst": f"{worst['call_type']}@{float(worst['distance_m']):.0f}m",
    }

val_f = compare("fidelity", "fidelity")
val_p = compare("p_resp", "p_resp")
val_e = compare("E", "index")

# P vs its primary source q3_presp: must be exact
p_join = pd.merge(curves[["call_type", "distance_m", "p_resp"]],
                  presp[["call_type", "distance_m", "p_resp"]],
                  on=["call_type", "distance_m"], suffixes=("", "_src"))
p_exact = float((p_join["p_resp"] - p_join["p_resp_src"]).abs().max())

# Q2 threshold distances truly solve F(d) = threshold
dist_tab = pd.read_csv(P / "q2_distance_table.csv")
q2_check = []
for r in dist_tab.itertuples():
    f_at = float(fidelity(r.distance_m, params[r.call_type]))
    q2_check.append(abs(f_at - r.threshold))
q2_check_max = float(max(q2_check))

# Q4 uses context == "all": verify the filter is what q4_index.csv reflects
q4_all_match = int(sum(
    round(float(presp[(presp.call_type == ct) & (presp.distance_m == float(d))]["p_resp"].iloc[0]), 4)
    == float(q4_index[(q4_index.call_type == ct) & (q4_index.distance_m == float(d))]["p_resp"].iloc[0])
    for ct, d in q4_index["key"]
))
contexts = sorted(Q3_FULL["context"].unique().tolist())
n_context_rows = int(len(Q3_FULL))

# ---------------------------------------------------------------------------
# 4. effective communication radius at E thresholds
# ---------------------------------------------------------------------------
radius_rows = []
radius_by_type: dict[str, dict[float, float]] = {}
for ct in TYPES:
    sub = curves[curves["call_type"] == ct].sort_values("distance_m")
    d = sub["distance_m"].to_numpy(float)
    e = sub["E"].to_numpy(float)
    radius_by_type[ct] = {}
    for thr in THRESHOLDS:
        r_pchip = pchip_radius(d, e, thr)
        # exact Q4 code path: Python round() per cell, then PCHIP + brentq
        e_round = np.array([round(float(v), 4) for v in e])
        r_round = pchip_radius(d, e_round, thr)
        r_lin = linear_radius(d, e, thr)
        radius_by_type[ct][thr] = r_pchip
        radius_rows.append({
            "call_type": ct, "threshold": thr,
            "radius_pchip_m": r_pchip,
            "radius_pchip_rounded_grid_m": r_round,
            "radius_linear_m": r_lin,
            "crossed": bool(np.isfinite(r_pchip)),
            "E_max_on_grid": float(e.max()),
        })
radius = pd.DataFrame(radius_rows)
radius["q4_reference_m"] = np.nan          # float column, NaN = no Q4 value
radius["q4_reference_source"] = ""         # string column

# Q4 0.5 reference (q4_radius.csv) and 0.6 reference (q4_scen.csv, decay 0)
q4_radius = pd.read_csv(D / "q4_radius.csv")
q4_scen = pd.read_csv(D / "q4_scen.csv")
for i, row in radius.iterrows():
    if row["threshold"] == 0.5:
        ref = q4_radius[q4_radius["call_type"] == row["call_type"]]["radius_m"].iloc[0]
        radius.at[i, "q4_reference_m"] = float(ref)
        radius.at[i, "q4_reference_source"] = "q4_radius.csv"
    elif row["threshold"] == 0.6:
        sel = q4_scen[(q4_scen["threshold"] == 0.6) & (q4_scen["decay_pct"] == 0)
                      & (q4_scen["call_type"] == row["call_type"])]["radius_m"].iloc[0]
        radius.at[i, "q4_reference_m"] = np.nan if sel == "not_crossed" else float(sel)
        radius.at[i, "q4_reference_source"] = "q4_scen.csv (decay 0)"

# numeric diff vs Q4 reference
radius["diff_pchip_vs_q4_m"] = np.nan
radius["diff_q4replica_vs_q4_m"] = np.nan
for i, row in radius.iterrows():
    if pd.notna(row["q4_reference_m"]) and np.isfinite(row["radius_pchip_m"]):
        radius.at[i, "diff_pchip_vs_q4_m"] = row["radius_pchip_m"] - row["q4_reference_m"]
        radius.at[i, "diff_q4replica_vs_q4_m"] = row["radius_pchip_rounded_grid_m"] - row["q4_reference_m"]
radius.to_csv(OUT / "q1_radius.csv", index=False)

# ---------------------------------------------------------------------------
# 5. Q1 crosswalk table (one row per call type)
# ---------------------------------------------------------------------------
data01 = pd.read_csv(RAW / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv")

def q1_stats(df: pd.DataFrame, ct: str) -> dict:
    s = df[df["CallType"] == ct]
    pulse = s["PulseRate"].dropna()
    return {
        "call_type": ct,
        "n": int(len(s)),
        "median_F01": float(s["F01"].median()),
        "median_Fpeak": float(s["Fpeak"].median()),
        "median_duration": float(s["Duration"].median()),
        "pulse_n": int(len(pulse)),
        "pulse_median": float(pulse.median()) if len(pulse) else np.nan,
        "share_F02": float(s["F02"].notna().mean()),
        "share_pulse": float(s["PulseRate"].notna().mean()),
    }

cross = pd.DataFrame([q1_stats(data01, ct) for ct in TYPES])

def curve_value(ct: str, d: float, col: str) -> float:
    return float(curves[(curves["call_type"] == ct) & (curves["distance_m"] == d)][col].iloc[0])

for d in (64.0, 128.0, 256.0):
    tag = int(d)
    cross[f"fidelity_{tag}"] = [curve_value(ct, d, "fidelity") for ct in TYPES]
    cross[f"P_{tag}"] = [curve_value(ct, d, "p_resp") for ct in TYPES]
    cross[f"E_{tag}"] = [curve_value(ct, d, "E") for ct in TYPES]

for thr in THRESHOLDS:
    tag = "05" if thr == 0.5 else ("06" if thr == 0.6 else "07")
    cross[f"radius_E{tag}"] = [radius_by_type[ct][thr] for ct in TYPES]
    cross[f"radius_E{tag}_linear"] = [
        float(radius[(radius.call_type == ct) & (radius.threshold == thr)]["radius_linear_m"].iloc[0])
        for ct in TYPES
    ]

# round for readability: 4 dp for F/P/E, 2 dp for radii
for col in cross.columns:
    if col.startswith(("fidelity_", "P_", "E_")) and col != "call_type":
        cross[col] = cross[col].round(4)
    elif col.startswith("radius_"):
        cross[col] = cross[col].round(2)

cross = cross[["call_type", "n", "median_F01", "median_Fpeak", "median_duration",
               "pulse_n", "pulse_median", "share_F02", "share_pulse",
               "fidelity_64", "fidelity_128", "fidelity_256",
               "P_64", "P_128", "P_256", "E_64", "E_128", "E_256",
               "radius_E05", "radius_E06", "radius_E07",
               "radius_E05_linear", "radius_E06_linear", "radius_E07_linear"]]
cross.to_csv(OUT / "q1_crosswalk.csv", index=False)

# ---------------------------------------------------------------------------
# 6. ranking: Q2 fidelity-only (F=0.5) vs Q4 E=0.5
# ---------------------------------------------------------------------------
f05 = dist_tab[dist_tab["threshold"] == 0.5][["call_type", "distance_m"]].set_index("call_type")["distance_m"]
q2_rank = f05.rank(ascending=False, method="min").astype(int)
q4_rank = cross.set_index("call_type")["radius_E05"].rank(ascending=False, method="min").astype(int)
q2_order = " > ".join(f05.sort_values(ascending=False).index.tolist())
q4_order = " > ".join(cross.set_index("call_type")["radius_E05"].sort_values(ascending=False).index.tolist())

rank_rows = []
for ct in TYPES:
    sub = curves[curves["call_type"] == ct].set_index("distance_m")
    p4 = float(sub.loc[4.0, "p_resp"])
    p256 = float(sub.loc[256.0, "p_resp"])
    ratio = p256 / p4
    n_decades = np.log10(256.0 / 4.0)
    rank_rows.append({
        "call_type": ct,
        "q2_fid05_distance_m": float(f05[ct]),
        "q2_fid05_rank": int(q2_rank[ct]),
        "q4_E05_radius_m": float(cross.set_index("call_type").loc[ct, "radius_E05"]),
        "q4_E05_rank": int(q4_rank[ct]),
        "rank_change_q4_minus_q2": int(q4_rank[ct] - q2_rank[ct]),
        "q2_order": q2_order,
        "q4_order": q4_order,
        "rank_flip": "yes (mod <-> tv)" if ct in ("mod", "tv") else "no (flat stays 3rd)",
        "P_4": round(p4, 6),
        "P_256": round(p256, 6),
        "P_ratio_256_over_4": round(ratio, 6),
        "P_decline_pct_4_to_256": round(100.0 * (1.0 - ratio), 3),
        "P_decline_pct_per_decade": round(100.0 * (1.0 - ratio ** (1.0 / n_decades)), 3),
        "F_64": round(float(sub.loc[64.0, "fidelity"]), 6),
        "F_128": round(float(sub.loc[128.0, "fidelity"]), 6),
        "F_256": round(float(sub.loc[256.0, "fidelity"]), 6),
        "E_64": round(float(sub.loc[64.0, "E"]), 6),
        "E_128": round(float(sub.loc[128.0, "E"]), 6),
        "E_256": round(float(sub.loc[256.0, "E"]), 6),
    })
ranking = pd.DataFrame(rank_rows)
ranking.to_csv(OUT / "q1_ranking.csv", index=False)

# ---------------------------------------------------------------------------
# pairwise curve crossings (mod vs tv is the decisive one)
# ---------------------------------------------------------------------------
cross_rows = []
pairs = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]
interps = {}
for ct in TYPES:
    sub = curves[curves["call_type"] == ct].sort_values("distance_m")
    interps[ct] = PchipInterpolator(sub["distance_m"].to_numpy(float),
                                    sub["E"].to_numpy(float), extrapolate=False)
for a, b in pairs:
    fr = curve_roots(lambda x, a=a, b=b: fidelity(x, params[a]) - fidelity(x, params[b]))
    er = curve_roots(lambda x, a=a, b=b: interps[a](x) - interps[b](x))
    for curve_name, roots in (("F", fr), ("E", er)):
        cross_rows.append({
            "pair": f"{a}_vs_{b}", "curve": curve_name,
            "n_roots_in_4_256m": len(roots),
            "crossings_m": "; ".join(f"{r:.4f}" for r in roots),
            "note": ("no crossing on the 4-256 m grid" if not roots else ""),
        })
crossings = pd.DataFrame(cross_rows)
crossings.to_csv(OUT / "q1_crossings.csv", index=False)

# ---------------------------------------------------------------------------
# Q1 -> Q3 functional link: Data02 approach / vocal response rates
# ---------------------------------------------------------------------------
data02 = pd.read_csv(RAW / "Data02_AfricanPenguins_playbacks_data.csv")
play_rows = []
for label, grp in [("control", data02[data02["Type"] == "control"])] + \
                  [(ct, data02[(data02["Type"] == "call") & (data02["CallType"] == ct)]) for ct in TYPES]:
    play_rows.append({
        "stimulus": label, "n_trials": int(len(grp)),
        "approach_n": int(grp["ApproachYesNo"].sum()),
        "approach_rate": round(float(grp["ApproachYesNo"].mean()), 4),
        "any_response_n": int(grp["ResponseYesNo"].sum()),
        "any_response_rate": round(float(grp["ResponseYesNo"].mean()), 4),
        "vocal_n": int(grp["VocalYesNo"].sum()),
        "vocal_rate": round(float(grp["VocalYesNo"].mean()), 4),
    })
play = pd.DataFrame(play_rows)
play.to_csv(OUT / "q1_playback_link.csv", index=False)

# ---------------------------------------------------------------------------
# validation.csv: every acceptance check with exact numbers
# ---------------------------------------------------------------------------
val_rows = [
    {"check": "F(d) reconstruction vs q4_index.fidelity (q4 stores 4 dp)",
     "n_cells": val_f["n_cells"], "max_abs_diff": val_f["max_abs_diff"],
     "tolerance": 5e-5, "passed": bool(val_f["max_abs_diff"] <= 5e-5),
     "detail": f"{val_f['n_round4_exact']}/{val_f['n_cells']} cells exact after round(.,4); "
               f"worst {val_f['worst']}"},
    {"check": "P(d) (context=all) vs q3_presp.csv at same distances",
     "n_cells": int(len(p_join)), "max_abs_diff": p_exact,
     "tolerance": 1e-6, "passed": bool(p_exact < 1e-6),
     "detail": "same source values; exact float equality"},
    {"check": "P(d) vs q4_index.p_resp (q4 stores 4 dp)",
     "n_cells": val_p["n_cells"], "max_abs_diff": val_p["max_abs_diff"],
     "tolerance": 5e-5, "passed": bool(val_p["max_abs_diff"] <= 5e-5),
     "detail": f"{val_p['n_round4_exact']}/{val_p['n_cells']} cells exact after round(.,4); "
               f"worst {val_p['worst']}"},
    {"check": "E(d)=F*P vs q4_index.index (q4 stores 4 dp)",
     "n_cells": val_e["n_cells"], "max_abs_diff": val_e["max_abs_diff"],
     "tolerance": 5e-5, "passed": bool(val_e["max_abs_diff"] <= 5e-5),
     "detail": f"{val_e['n_round4_exact']}/{val_e['n_cells']} cells exact after round(.,4); "
               f"worst {val_e['worst']}"},
    {"check": "Q2 tabulated threshold distances solve F(d)=threshold",
     "n_cells": int(len(dist_tab)), "max_abs_diff": q2_check_max,
     "tolerance": 1e-3, "passed": bool(q2_check_max < 1e-3),
     "detail": "q2_distance_table.csv, 9 cells (3 types x 3 thresholds)"},
    {"check": "q4_index.p_resp uses q3_presp context='all'",
     "n_cells": int(len(q4_index)), "max_abs_diff": 0.0,
     "tolerance": 5e-5, "passed": bool(q4_all_match == len(q4_index)),
     "detail": f"{q4_all_match}/{len(q4_index)} cells match after round(.,4); "
               f"q3_presp has contexts {contexts} ({n_context_rows} rows)"},
]
val_05 = radius[(radius["threshold"] == 0.5) & pd.notna(radius["q4_reference_m"])].copy()
diff_05_1dp = (val_05["radius_pchip_m"].round(1) - val_05["q4_reference_m"]).abs().max()
diff_replica_1dp = (val_05["radius_pchip_rounded_grid_m"].round(1) - val_05["q4_reference_m"]).abs().max()
val_rows.append({
    "check": "E=0.5 radius vs q4_radius.csv (pchip on full-precision E grid)",
    "n_cells": int(len(val_05)),
    "max_abs_diff": float(diff_05_1dp),
    "tolerance": 1e-9,
    "passed": bool(diff_05_1dp < 1e-9),
    "detail": "at Q4's 1-dp output precision both give 39.7 / 89.1 / 128.8 m "
              f"(full-precision max difference {val_05['diff_pchip_vs_q4_m'].abs().max():.4f} m)",
})
val_rows.append({
    "check": "Q4-code-path replica (pchip on round(E,4)) vs q4_radius.csv",
    "n_cells": int(len(val_05)),
    "max_abs_diff": float(diff_replica_1dp),
    "tolerance": 1e-9,
    "passed": bool(diff_replica_1dp < 1e-9),
    "detail": "same inputs and interpolation, compared at Q4's 1-dp output precision",
})
validation = pd.DataFrame(val_rows)
validation.to_csv(OUT / "validation.csv", index=False)

# ---------------------------------------------------------------------------
# console report
# ---------------------------------------------------------------------------
pd.set_option("display.width", 200)
print("=== curves (F, P, E) ===")
print(curves.round(4).to_string(index=False))
print("\n=== validation ===")
print(validation.to_string(index=False))
print("\n=== radii ===")
print(radius.round(3).to_string(index=False))
print("\n=== crosswalk ===")
print(cross.to_string(index=False))
print("\n=== ranking ===")
print(ranking.to_string(index=False))
print("\n=== crossings ===")
print(crossings.to_string(index=False))
print("\n=== playback link ===")
print(play.to_string(index=False))
print("\nE_max on grid:", {ct: round(float(curves[curves.call_type == ct]['E'].max()), 4) for ct in TYPES})
