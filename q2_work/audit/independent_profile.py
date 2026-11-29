"""Independent verification of the tv k identifiability claim and of the
behavior-calibrated distances / weights / uncertainty tables.

Run: python -I independent_profile.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\admin\Desktop\亚太杯\math")
DATA = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
COMMITTED = ROOT / "q2 yazeli" / "q2_analysis"
LOGS = ROOT / "q2_work" / "audit" / "logs"

DISTANCES = [4, 8, 16, 32, 64, 128, 256]
CALLS = ["flat", "mod", "tv"]
FAMILIES = ["spectrogram", "amplitude", "envelope"]
FILES = {
    ("flat", "spectrogram"): "Data03_correlation1m_flat_call_spectrogram.csv",
    ("mod", "spectrogram"): "Data04_correlation1m_modulated_call_spectrogram.csv",
    ("tv", "spectrogram"): "Data05_correlation1m_twovoice_call_spectrogram.csv",
    ("flat", "amplitude"): "Data06_correlation1m_flat_call_amplitude_spectrum.csv",
    ("mod", "amplitude"): "Data07_correlation1m_modulated_call_amplitude_spectrum.csv",
    ("tv", "amplitude"): "Data08_correlation1m_twovoice_call_amplitude_spectrum.csv",
    ("flat", "envelope"): "Data09_correlation1m_flat_call_envelope.csv",
    ("mod", "envelope"): "Data10_correlation1m_modulated_call_envelope.csv",
    ("tv", "envelope"): "Data11_correlation1m_twovoice_call_envelope.csv",
}

from scipy.optimize import least_squares, brentq


def model(t, d):
    L, U, d50, k = t
    return L + (U - L) / (1.0 + np.exp(np.clip(k * (np.asarray(d, float) - d50), -50, 50)))


def fit_k_fixed(d, y, w, logk, n_starts=12, seed=1):
    """Optimise L,U,d50 with k held at exp(logk), weighted LS."""
    k = np.exp(logk)
    sw = np.sqrt(np.asarray(w, float) / np.mean(w))
    d = np.asarray(d, float)
    y = np.asarray(y, float)

    def resid(t3):
        L, U, d50 = t3
        if U <= L:
            return np.full(d.shape, 1e3)
        return sw * (model([L, U, d50, k], d) - y)

    rng = np.random.default_rng(seed)
    lb = np.array([0.0, 0.01, 5.0])
    ub = np.array([0.98, 1.0, 2000.0])
    best = np.inf
    for _ in range(n_starts):
        s = lb + rng.random(3) * (ub - lb)
        if s[1] <= s[0]:
            continue
        try:
            r = least_squares(resid, s, bounds=(lb, ub), method="trf",
                              xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=3000)
        except Exception:
            continue
        sse = float(np.sum((w / np.mean(w)) * (model([r.x[0], r.x[1], r.x[2], k], d) - y) ** 2))
        best = min(best, sse)
    return best


def main():
    comp = pd.read_csv(COMMITTED / "q2_composite.csv")
    summary = {}
    for call in CALLS:
        s = comp[comp["call_type"] == call]
        d = np.array(DISTANCES, float)
        y = np.array([s[s["distance_m"] == dd]["fidelity"].mean() for dd in DISTANCES])
        w = np.array([s[s["distance_m"] == dd]["fidelity"].notna().sum() for dd in DISTANCES], float)
        log_grid = np.linspace(np.log(0.005), np.log(2.0), 60)
        sse = np.array([fit_k_fixed(d, y, w, lk, n_starts=8, seed=100 + i)
                        for i, lk in enumerate(log_grid)])
        i_min = int(np.argmin(sse))
        min_sse = float(sse[i_min])
        crit = min_sse * (1.0 + 10.128 / (len(d) - 4))
        ok = log_grid[sse <= crit]
        summary[call] = {
            "k_mle": float(np.exp(log_grid[i_min])),
            "min_sse": min_sse,
            "criterion": crit,
            "k_low": float(np.exp(ok.min())),
            "k_high": float(np.exp(ok.max())),
            "touches_upper": bool(ok.max() >= log_grid[-1] - 1e-12),
            "touches_lower": bool(ok.min() <= log_grid[0] + 1e-12),
            "n_grid": int(len(log_grid)),
        }
        print(f"{call:4s} k_mle={summary[call]['k_mle']:.5f} "
              f"profile=[{summary[call]['k_low']:.5f},{summary[call]['k_high']:.5f}] "
              f"touches_upper={summary[call]['touches_upper']} "
              f"min_sse={min_sse:.6e} crit={crit:.6e}")
    (LOGS / "independent_profile.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")

    print("\nCommitted q2_profile_k.csv:")
    print(pd.read_csv(COMMITTED / "q2_profile_k.csv")[
        ["call_type", "k_mle", "k_low", "k_high", "touches_grid_boundary"]].to_string(index=False))

    # ---- behavior distances from both parameter sets -----------------------
    auth = pd.read_csv(COMMITTED / "q2_selected_parameters.csv")
    auth_par = {r["call_type"]: json.loads(r["parameters_json"]) for _, r in auth.iterrows()}
    my_par = json.loads((LOGS / "independent_audit.json").read_text(encoding="utf-8"))["fit_independent"]
    my_par = {r["call"]: {"L": r["L_mine"], "U": r["U_mine"],
                          "d50": r["d50_mine"], "k": r["k_mine"]} for r in my_par}

    def f(p, d):
        return p["L"] + (p["U"] - p["L"]) / (1 + np.exp(np.clip(p["k"] * (d - p["d50"]), -50, 50)))

    def eff(p, tau):
        if f(p, 4.0) < tau:
            return None
        if f(p, 256.0) >= tau:
            return 256.0
        return float(brentq(lambda dd: f(p, dd) - tau, 4.0, 256.0, xtol=1e-10))

    print("\nBehavior-threshold distances (tau, analytic, from committed params and my params):")
    rows = []
    for call in CALLS:
        for name, tau in (("vocal", 0.30), ("head_up", 0.44), ("approach", 0.69)):
            pa, pm = auth_par[call], my_par[call]
            rel = (tau - pa["L"]) / (pa["U"] - pa["L"])
            da = None if rel < 0.05 else eff(pa, tau)
            dm = eff(pm, tau)
            rows.append({"call": call, "behavior": name, "tau": tau,
                         "rel_height_auth": rel,
                         "dist_auth_params": da, "dist_my_params": dm})
            print(f"  {call:4s} {name:8s} tau={tau:.2f} rel={rel:.4f} "
                  f"auth={da if da is None else round(da, 3)} my={dm if dm is None else round(dm, 3)}")
    print("\nCommitted q2_behavior_threshold_distances.csv:")
    print(pd.read_csv(COMMITTED / "q2_behavior_threshold_distances.csv")[
        ["call_type", "behavior", "threshold", "distance_m", "status",
         "relative_height_above_floor"]].to_string(index=False))

    # ---- weights recompute -------------------------------------------------
    print("\nRecomputing CRITIC and entropy weights from the long table:")
    long = pd.read_csv(COMMITTED / "q2_long.csv")
    pivot = long.pivot_table(index=["call_type", "rep_id", "distance_m"],
                             columns="corr_family", values="correlation",
                             aggfunc="first").reset_index()
    pivot = pivot.dropna(subset=FAMILIES)
    cmat = pivot[FAMILIES].corr()
    sd = pivot[FAMILIES].std(ddof=1)
    raw = sd * (1.0 - cmat).sum()
    critic = raw / raw.sum()
    print("  CRITIC:", {k: round(float(critic[k]), 6) for k in FAMILIES})
    ent = {}
    for fam in FAMILIES:
        v = np.clip(long[long["corr_family"] == fam]["correlation"].dropna().to_numpy(float), 1e-9, None)
        p = v / v.sum()
        H = -np.sum(p * np.log(p)) / np.log(len(p))
        ent[fam] = 1.0 - H
    tot = sum(ent.values())
    print("  entropy:", {k: round(float(ent[k] / tot), 6) for k in FAMILIES})
    print("  committed:")
    print(pd.read_csv(COMMITTED / "q2_weight_schemes.csv").to_string(index=False))

    # ---- transition evidence ----------------------------------------------
    print("\nTransition evidence recompute (pooled over three families):")
    tr = []
    for call in CALLS:
        for dd in (64, 128, 256):
            v = long[(long.call_type == call) & (long.distance_m == dd)]["correlation"].dropna()
            tr.append({"call": call, "dist": dd, "mean": v.mean(), "sd": v.std(ddof=1), "n": len(v)})
    trd = pd.DataFrame(tr)
    print(trd.to_string(index=False))
    print("committed:")
    print(pd.read_csv(COMMITTED / "q2_transition_evidence.csv").to_string(index=False))

    # ---- model uncertainty -------------------------------------------------
    print("\nModel-form uncertainty recompute:")
    amd = pd.read_csv(COMMITTED / "q2_all_model_distances.csv")
    rows = []
    for call in CALLS:
        for tau in (0.5, 0.6, 0.7):
            g = amd[(amd.call_type == call) & (amd.threshold == tau) &
                    (amd.model.isin(["logistic4", "hill4", "weibull4"]))]
            rows.append({"call": call, "tau": tau,
                         "logistic": float(g[g.model == "logistic4"].distance_m.iloc[0]),
                         "low": float(g.distance_m.min()),
                         "high": float(g.distance_m.max())})
    print(pd.DataFrame(rows).to_string(index=False))
    print("committed:")
    print(pd.read_csv(COMMITTED / "q2_model_uncertainty.csv")[
        ["call_type", "threshold", "logistic_distance_m", "range_low_m", "range_high_m"]].to_string(index=False))


if __name__ == "__main__":
    main()
