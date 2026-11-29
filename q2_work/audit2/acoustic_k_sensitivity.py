"""Quantify acoustic-curve uncertainty omitted from the joint bootstrap CIs.

Refits the mod and tv logistic curves with k fixed on a grid (all inside the
committed 95% profile), then maps the committed behavior thresholds to
distances. Compares the acoustic-induced distance range with the reported
cluster-bootstrap CI width.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "q2 yazeli" / "q2_analysis"
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data02_AfricanPenguins_playbacks_data.csv"
AUD = ROOT / "q2_work" / "audit2"

summ = pd.read_csv(OUT / "q2_distance_summary.csv")
thr = pd.read_csv(OUT / "q2_behavior_joint_thresholds.csv")
pars = pd.read_csv(OUT / "q2_behavior_parameters.csv")
summry = pd.read_csv(OUT / "q2_behavior_joint_summary.csv")
raw = pd.read_csv(RAW)
lg = np.log1p(raw["Npenguins"].astype(float))
gmean, gsd = lg.mean(), lg.std(ddof=0)
z8 = (np.log1p(8) - gmean) / gsd

beta = {}
for beh in ("vocal", "head_up", "approach"):
    sub = pars[pars.behavior == beh].set_index("term")["estimate"]
    beta[beh] = dict(b0=float(sub["intercept"]), bF=float(sub["fidelity"]), bG=float(sub["group_log_z"]))

profile = pd.read_csv(OUT / "q2_profile_k.csv").set_index("call_type")


def fit_fixed_k(ct, kk):
    s = summ[summ.call_type == ct].sort_values("distance_m")
    d = s.distance_m.to_numpy(float)
    y = s.mean_fidelity.to_numpy(float)
    w = s.n_valid.to_numpy(float)
    w = w / w.mean()

    def res(p):
        L, U, d50 = p
        pred = L + (U - L) / (1 + np.exp(np.clip(kk * (d - d50), -50, 50)))
        return np.sqrt(w) * (pred - y)

    best = None
    for s0 in ([0.16, 1.0, 75], [0.28, 0.77, 131], [0.23, 0.84, 136], [0.1, 0.9, 100], [0.3, 0.8, 200]):
        r = least_squares(res, s0, bounds=([0, 0.001, 1], [0.95, 1.0, 400]),
                          xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=20000)
        if best is None or r.cost < best.cost:
            best = r
    L, U, d50 = best.x
    sse = float(np.sum(w * (L + (U - L) / (1 + np.exp(np.clip(kk * (d - d50), -50, 50))) - y) ** 2))
    return dict(L=float(L), U=float(U), d50=float(d50), k=float(kk), sse=sse)


def d_of_f(p, f):
    L, U, d50, k = p["L"], p["U"], p["d50"], p["k"]
    if not (L < f < U):
        return float("nan")
    return d50 + np.log((U - f) / (f - L)) / k


grid = {
    "mod": [0.02782956810118792, 0.04, 0.06, 0.10, 0.20, 0.50, 1.0, 2.0],
    "tv": [0.44027607729166646, 0.25, 0.32936263, 0.60, 1.0, 2.0],
}
rows = []
for ct, ks in grid.items():
    crit = float(profile.loc[ct, "interval_criterion"])
    fits = [fit_fixed_k(ct, k) for k in ks]
    for f in fits:
        f["inside_profile"] = bool(f["sse"] <= crit)
    # main rows
    for beh in ("vocal", "head_up", "approach"):
        sub = thr[(thr.behavior == beh) & (thr.call_type == ct) &
                  (thr.group_scenario == "median") &
                  np.isclose(thr.relative_response_criterion, 0.5)]
        if not len(sub):
            continue
        fthr = float(sub.iloc[0]["fidelity_threshold"])
        dists = {f["k"]: d_of_f(f, fthr) for f in fits if f["inside_profile"]}
        inside_vals = [v for v in dists.values() if np.isfinite(v)]
        point = float(sub.iloc[0]["distance_m"])
        reported = summry[(summry.behavior == beh) & (summry.call_type == ct) &
                          (summry.group_scenario == "median") &
                          np.isclose(summry.relative_response_criterion, 0.5)].iloc[0]
        rows.append(dict(
            behavior=beh, call_type=ct, fidelity_threshold=fthr,
            reported_distance=point, reported_ci_width=float(reported.ci_high - reported.ci_low),
            acoustic_min=float(min(inside_vals)), acoustic_max=float(max(inside_vals)),
            acoustic_range=float(max(inside_vals) - min(inside_vals)),
            k_inside_profile=sorted(dists),
            distance_by_k={str(k): v for k, v in dists.items()},
            fixed_k_fits=[{k: f[k] for k in ("k", "L", "U", "d50", "sse", "inside_profile")} for f in fits],
        ))
res = pd.DataFrame(rows)
print(res[["behavior", "call_type", "reported_distance", "reported_ci_width", "acoustic_min", "acoustic_max", "acoustic_range"]].round(3).to_string(index=False))
print("\nDISTANCE BY K")
for r in rows:
    print(r["behavior"], r["call_type"], {k: round(v, 2) for k, v in r["distance_by_k"].items()})
print("\nFIXED K FITS (mod, tv)")
for ct in ("mod", "tv"):
    r0 = next(r for r in rows if r["call_type"] == ct)
    print(ct, r0["fixed_k_fits"])
with open(AUD / "acoustic_k_sensitivity.json", "w", encoding="utf-8") as fh:
    json.dump(rows, fh, indent=2, default=str)
print("\nWROTE", AUD / "acoustic_k_sensitivity.json")
