"""Supplementary latency sensitivity requested by the Q3-A audit.

Heads-up latency among call responders (HeadsUpYesNo==1, n=55) has 8 exact
zeros.  A Weibull AFT (no censoring, conditional on responding) is fitted under
four handling rules for those zeros: clip at 0.5 s (primary), clip at 0.1 s,
clip at 1.0 s, and exclude the zeros.  The table reports predicted medians at
50/100/150 m for flat/mod/tv calls (Npenguins=8) and the difference from the
0.5 s clip.  This is a sensitivity table, not a new primary model.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from q3_common import load_data, OUT, ensure_dirs

ensure_dirs()


def design(df):
    return np.column_stack([
        np.ones(len(df)),
        (df["CallType"] == "mod").astype(float),
        (df["CallType"] == "tv").astype(float),
        df["Distance"].astype(float),
        df["Npenguins"].astype(float),
    ])


def negll(theta, X, T):
    b = theta[:X.shape[1]]
    ls = theta[-1]
    sig = np.exp(np.clip(ls, -10, 10))
    mu = X @ b
    z = (np.log(T) - mu) / sig
    return -np.sum(-np.log(sig) + z - np.exp(z))


def fit_aft(df, latcol="lat"):
    X = design(df)
    T = df[latcol].to_numpy(float)
    b0 = np.linalg.lstsq(X, np.log(T), rcond=None)[0]
    r = np.log(T) - X @ b0
    ls0 = np.log(max(r.std(ddof=1), 0.1))
    res = minimize(negll, np.r_[b0, ls0], args=(X, T), method="L-BFGS-B",
                   options={"maxiter": 5000, "ftol": 1e-14, "gtol": 1e-10})
    return res.x[:X.shape[1]], float(np.exp(res.x[-1])), bool(res.success)


def medians(b, sig):
    grid = pd.DataFrame([
        {"CallType": ct, "Distance": float(dist), "Npenguins": 8.0}
        for ct in ["flat", "mod", "tv"] for dist in [50, 100, 150]
    ])
    X = design(grid)
    grid["median"] = np.exp(X @ b) * (np.log(2) ** sig)
    return grid


def main():
    d = load_data()
    call = d[(d["Type"] == "call") & (d["HeadsUpYesNo"] == 1)].copy()
    n_zero = int((call["HeadsUpLatency"] == 0).sum())
    print(f"[L0] call heads-up responders n={len(call)} zeros={n_zero}")
    defs = {
        "clip_0.5s (primary)": call.assign(lat=call["HeadsUpLatency"].clip(lower=0.5)),
        "clip_0.1s": call.assign(lat=call["HeadsUpLatency"].clip(lower=0.1)),
        "clip_1.0s": call.assign(lat=call["HeadsUpLatency"].clip(lower=1.0)),
        "exclude_zeros": call[call["HeadsUpLatency"] > 0].assign(
            lat=lambda x: x["HeadsUpLatency"].astype(float)),
    }
    rows = []
    for name, df in defs.items():
        b, sig, ok = fit_aft(df)
        grid = medians(b, sig)
        for _, r in grid.iterrows():
            rows.append({
                "definition": name, "n": int(len(df)),
                "n_zero_values": n_zero if "exclude" not in name else 0,
                "n_excluded_zero": 0 if "exclude" not in name else n_zero,
                "sigma": sig, "converged": ok,
                "call_type": r["CallType"], "distance_m": float(r["Distance"]),
                "latency_median_s": float(r["median"]),
            })
    out = pd.DataFrame(rows)
    base = out[out["definition"] == "clip_0.5s (primary)"].set_index(
        ["call_type", "distance_m"])["latency_median_s"]
    out["diff_vs_clip0.5_s"] = out.apply(
        lambda r: r["latency_median_s"] -
        base.loc[(r["call_type"], r["distance_m"])], axis=1)
    out.to_csv(OUT / "q3_latency_clip_sensitivity.csv", index=False)
    mx = out.loc[out["diff_vs_clip0.5_s"].abs().idxmax()]
    print(f"[L1] q3_latency_clip_sensitivity.csv {len(out)} rows; "
          f"max |diff|={abs(mx['diff_vs_clip0.5_s']):.4f} s at "
          f"{mx['definition']} {mx['call_type']} {mx['distance_m']:.0f} m")


if __name__ == "__main__":
    main()
