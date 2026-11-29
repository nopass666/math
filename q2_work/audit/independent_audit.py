"""Independent audit of the Q2 acoustic-fidelity analysis.

Does NOT import the authors' code. Recomputes:
  - raw-data integrity
  - missing-mask alignment across acoustic representations
  - composite Fisher-z fidelity
  - weighted least-squares 4-parameter logistic fit on distance means
  - effective distances at 0.5/0.6/0.7
  - bootstrap-free sanity checks
  - AICc arithmetic
  - bootstrap/refit table diagnostics
  - flag semantics in q2_distance_table.csv

Run:  python -I independent_audit.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\admin\Desktop\亚太杯\math")
DATA = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
COMMITTED = ROOT / "q2 yazeli" / "q2_analysis"
OUT = ROOT / "q2_work" / "audit"
LOG = OUT / "logs"
LOG.mkdir(parents=True, exist_ok=True)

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

results = {}


def section(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def load(family_key):
    return pd.read_csv(DATA / FILES[family_key])


def fit_logistic4(d, y, w, n_starts=400, seed=12345):
    """Plain bounded weighted least squares, independent of authors' optimiser."""
    from scipy.optimize import least_squares

    d = np.asarray(d, float)
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    w = w / w.mean()
    sw = np.sqrt(w)

    def model(t, dd):
        L, U, d50, k = t
        return L + (U - L) / (1.0 + np.exp(np.clip(k * (dd - d50), -50, 50)))

    def resid(t):
        if t[1] <= t[0]:
            return np.full(d.shape, 1e3)
        return sw * (model(t, d) - y)

    rng = np.random.default_rng(seed)
    best = None
    lb = np.array([0.0, 0.01, 5.0, 1e-4])
    ub = np.array([0.98, 1.0, 2000.0, 50.0])
    starts = [
        np.array([0.2, 0.9, 80.0, 0.03]),
        np.array([0.2, 1.0, 130.0, 0.03]),
        np.array([0.1, 0.8, 100.0, 0.05]),
    ]
    for _ in range(n_starts):
        starts.append(lb + rng.random(4) * (ub - lb))
    for s in starts:
        s = np.clip(s, lb + 1e-6, ub - 1e-6)
        if s[1] <= s[0] + 1e-3:
            continue
        try:
            r = least_squares(resid, s, bounds=(lb, ub), method="trf",
                              xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=4000)
        except Exception:
            continue
        sse = float(np.sum(w * (model(r.x, d) - y) ** 2))
        if best is None or sse < best[1]:
            best = (r.x.copy(), sse)
    t = best[0]
    return {"L": float(t[0]), "U": float(t[1]), "d50": float(t[2]), "k": float(t[3]),
            "sse": float(best[1])}


def fit_logistic3_upper1(d, y, w, n_starts=300, seed=999):
    """L + (1-L)/(1+exp(k(d-d50))) -- nested, U fixed to 1."""
    from scipy.optimize import least_squares

    d = np.asarray(d, float)
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    w = w / w.mean()
    sw = np.sqrt(w)

    def model(t, dd):
        L, d50, k = t
        return L + (1.0 - L) / (1.0 + np.exp(np.clip(k * (dd - d50), -50, 50)))

    def resid(t):
        return sw * (model(t, d) - y)

    rng = np.random.default_rng(seed)
    lb = np.array([0.0, 5.0, 1e-4])
    ub = np.array([0.98, 2000.0, 50.0])
    best = None
    starts = [np.array([0.2, 80.0, 0.03]), np.array([0.2, 130.0, 0.03])]
    for _ in range(n_starts):
        starts.append(lb + rng.random(3) * (ub - lb))
    for s in starts:
        s = np.clip(s, lb + 1e-6, ub - 1e-6)
        try:
            r = least_squares(resid, s, bounds=(lb, ub), method="trf",
                              xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=4000)
        except Exception:
            continue
        sse = float(np.sum(w * (model(r.x, d) - y) ** 2))
        if best is None or sse < best[1]:
            best = (r.x.copy(), sse)
    t = best[0]
    return {"L": float(t[0]), "U": 1.0, "d50": float(t[1]), "k": float(t[2]),
            "sse": float(best[1])}


def f_logistic4(p, d):
    return p["L"] + (p["U"] - p["L"]) / (
        1.0 + np.exp(np.clip(p["k"] * (np.asarray(d, float) - p["d50"]), -50, 50)))


def crossing(p, tau):
    """Analytic distance where F=tau, or None if unreachable within [4,256]."""
    L, U, d50, k = p["L"], p["U"], p["d50"], p["k"]
    if not (L < tau < U):
        return None
    return float(d50 + np.log((U - L) / (tau - L) - 1.0) / k)


def effective_distance(p, tau, lo=4.0, hi=256.0):
    """Furthest d in [lo,hi] with F(d)>=tau, using brentq on a monotone curve."""
    from scipy.optimize import brentq
    if f_logistic4(p, lo) < tau:
        return None
    if f_logistic4(p, hi) >= tau:
        return hi  # right-censored
    return float(brentq(lambda d: f_logistic4(p, d) - tau, lo, hi, xtol=1e-10))


# ---------------------------------------------------------------- A. inventory
section("A. RAW DATA INVENTORY")
inv = []
raw = {}
for key in FILES:
    df = load(key)
    raw[key] = df
    a = df.to_numpy(float)
    inv.append({
        "call": key[0], "family": key[1], "file": FILES[key],
        "rows": int(df.shape[0]), "cols": int(df.shape[1]),
        "columns": ",".join(df.columns),
        "dtype": str(df.dtypes.unique().tolist()),
        "min": float(np.nanmin(a)), "max": float(np.nanmax(a)),
        "n_nan": int(np.isnan(a).sum()),
        "nan_per_distance": df.isna().sum().tolist(),
        "n_lt0": int((a < 0).sum()), "n_gt1": int((a > 1).sum()),
        "n_eq1": int((a == 1.0).sum()), "n_eqm1": int((a == -1.0).sum()),
        "n_dup_rows": int(df.duplicated().sum()),
    })
    print(f"{key[0]:4s} {key[1]:12s} rows={df.shape[0]} cols={df.shape[1]} "
          f"min={np.nanmin(a):.3f} max={np.nanmax(a):.3f} nan={np.isnan(a).sum():3d} "
          f"nan/d={df.isna().sum().tolist()} <0={(a<0).sum()} >1={(a>1).sum()} "
          f"==1={(a==1.0).sum()} dup={df.duplicated().sum()}")
results["inventory"] = inv
print("\nAll column sets identical:", len({tuple(r) for r in raw.values()}) == 1)
print("dtypes:", sorted({d for r in inv for d in [r['dtype']]}))

# -------------------------------------------------- B. missing-mask alignment
section("B. MISSING-MASK ALIGNMENT ACROSS FAMILIES")
align_rows = []
for call in CALLS:
    frames = {f: raw[(call, f)] for f in FAMILIES}
    for j, d in enumerate(DISTANCES):
        masks = {f: frames[f].iloc[:, j].isna().to_numpy() for f in FAMILIES}
        m_spec, m_amp, m_env = masks["spectrogram"], masks["amplitude"], masks["envelope"]
        all_equal = bool(np.array_equal(m_spec, m_amp) and np.array_equal(m_spec, m_env))
        any_missing = m_spec | m_amp | m_env
        all_missing = m_spec & m_amp & m_env
        align_rows.append({
            "call": call, "distance": d,
            "miss_spectrogram": int(m_spec.sum()),
            "miss_amplitude": int(m_amp.sum()),
            "miss_envelope": int(m_env.sum()),
            "miss_any": int(any_missing.sum()),
            "miss_all": int(all_missing.sum()),
            "n_complete": int((~any_missing).sum()),
            "masks_identical": all_equal,
            "rows_differing": int((m_spec != m_amp).sum() + (m_spec != m_env).sum()),
        })
align = pd.DataFrame(align_rows)
print(align.to_string(index=False))
results["missing_alignment"] = align.to_dict(orient="records")

# compare against README missing table (sum across families)
section("B2. README MISSING TABLE CHECK (sum across the three representations)")
readme_missing = {
    "flat": {"4m": 0, "8m": 0, "16m": 0, "32m": 30, "64m": 150, "128m": 210, "256m": 30},
    "mod": {"4m": 0, "8m": 0, "16m": 0, "32m": 0, "64m": 0, "128m": 210, "256m": 0},
    "tv": {"4m": 0, "8m": 0, "16m": 0, "32m": 90, "64m": 30, "128m": 330, "256m": 270},
}
readme_rows = []
for call in CALLS:
    row = {"call": call}
    for d in DISTANCES:
        sub = align[(align["call"] == call) & (align["distance"] == d)].iloc[0]
        summed = int(sub["miss_spectrogram"] + sub["miss_amplitude"] + sub["miss_envelope"])
        row[f"{d}m"] = summed
        row[f"{d}m_readme"] = readme_missing[call][f"{d}m"]
        row[f"{d}m_ok"] = summed == readme_missing[call][f"{d}m"]
    readme_rows.append(row)
readme_df = pd.DataFrame(readme_rows)
print(readme_df.to_string(index=False))
all_ok = all(v for k, v in readme_df.items() if k.endswith("_ok") for v in readme_df[k])
print("README missing table matches 3-family sum:", all_ok)
print("Rows where summed missing exceeds 300 (impossible per-representation):",
      int((align["miss_spectrogram"] + align["miss_amplitude"] + align["miss_envelope"] > 300).sum()))
results["readme_missing_matches_3family_sum"] = bool(all_ok)
results["readme_missing_table"] = readme_df.to_dict(orient="records")

# ---------------------------------------------- C. row alignment / independence
section("C. ROW ALIGNMENT AND INDEPENDENCE DIAGNOSTICS")
print("Cross-family Pearson correlation at the SAME row index (evidence that the")
print("three files are row-aligned).  If rows were independently shuffled this ~ 0.")
cross_rows = []
for call in CALLS:
    for j, d in enumerate(DISTANCES):
        s = raw[(call, "spectrogram")].iloc[:, j].to_numpy(float)
        a = raw[(call, "amplitude")].iloc[:, j].to_numpy(float)
        e = raw[(call, "envelope")].iloc[:, j].to_numpy(float)
        m = ~(np.isnan(s) | np.isnan(a) | np.isnan(e))
        if m.sum() < 10:
            continue
        cross_rows.append({
            "call": call, "distance": d, "n": int(m.sum()),
            "r_spec_amp": float(np.corrcoef(s[m], a[m])[0, 1]),
            "r_spec_env": float(np.corrcoef(s[m], e[m])[0, 1]),
            "r_amp_env": float(np.corrcoef(a[m], e[m])[0, 1]),
        })
cross = pd.DataFrame(cross_rows)
print(cross.to_string(index=False))
results["cross_family_row_corr"] = cross.to_dict(orient="records")

print("\nLag-1 autocorrelation across rep_id order (each column), pooled summary:")
lags = []
for key, df in raw.items():
    for j, d in enumerate(DISTANCES):
        v = df.iloc[:, j].to_numpy(float)
        v = v[~np.isnan(v)]
        if len(v) > 20:
            lags.append(float(np.corrcoef(v[:-1], v[1:])[0, 1]))
lags = np.array(lags)
print(f"n={len(lags)} mean={lags.mean():+.3f} median={np.median(lags):+.3f} "
      f"min={lags.min():+.3f} max={lags.max():+.3f} |lag|>0.2: {(np.abs(lags)>0.2).sum()}")
results["lag1_autocorr"] = {"n": int(len(lags)), "mean": float(lags.mean()),
                             "median": float(np.median(lags)),
                             "min": float(lags.min()), "max": float(lags.max())}

print("\nDuplicate-row check (identical across all 7 distances), per file:")
print("  max duplicate count =", max(r["n_dup_rows"] for r in inv))
print("No explicit replicate / recording identifier column exists in any file;")
print("the 300-row unit is therefore not identifiable from the supplied CSVs.")

# ------------------------------------------------------ D. composite recompute
section("D. INDEPENDENT COMPOSITE FISHER-Z RECOMPUTE")
comp_rows = []
src = {call: {} for call in CALLS}
for call in CALLS:
    for f in FAMILIES:
        src[call][f] = raw[(call, f)].to_numpy(float)
for call in CALLS:
    n = src[call]["spectrogram"].shape[0]
    for rep in range(n):
        for j, d in enumerate(DISTANCES):
            vals = []
            for f in FAMILIES:
                v = src[call][f][rep, j]
                if not np.isnan(v):
                    vals.append(np.arctanh(min(max(v, 1e-6), 1 - 1e-6)))
            comp_rows.append({
                "call_type": call, "rep_id": rep, "distance_m": float(d),
                "n_family": len(vals),
                "fidelity": float(np.tanh(np.mean(vals))) if vals else np.nan,
            })
mine = pd.DataFrame(comp_rows)
com = pd.read_csv(COMMITTED / "q2_composite.csv")
merged = mine.merge(com, on=["call_type", "rep_id", "distance_m"],
                    suffixes=("_mine", "_auth"), validate="one_to_one")
diff = (merged["fidelity_mine"] - merged["fidelity_auth"]).abs()
print(f"rows mine={len(mine)} authored={len(com)} merged={len(merged)}")
print(f"n_family mismatch rows: {(merged['n_family_mine']!=merged['n_family_auth']).sum()}")
print(f"NaN pattern mismatch: {(merged['fidelity_mine'].isna()!=merged['fidelity_auth'].isna()).sum()}")
print(f"max |F_mine - F_auth| = {diff.max():.3e}  mean = {diff.mean():.3e}")
results["composite_recompute"] = {
    "rows_mine": int(len(mine)), "rows_auth": int(len(com)),
    "merged": int(len(merged)),
    "n_family_mismatch": int((merged['n_family_mine'] != merged['n_family_auth']).sum()),
    "max_abs_diff": float(diff.max()), "mean_abs_diff": float(diff.mean()),
}

# distance summary recompute
section("D2. DISTANCE-MEAN RECOMPUTE vs q2_distance_summary.csv")
summ_rows = []
for call in CALLS:
    sub = mine[mine["call_type"] == call]
    for d in DISTANCES:
        v = sub[sub["distance_m"] == d]["fidelity"].dropna()
        summ_rows.append({"call_type": call, "distance_m": float(d), "n": int(v.size),
                          "mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                          "median": float(v.median())})
mysum = pd.DataFrame(summ_rows)
authsum = pd.read_csv(COMMITTED / "q2_distance_summary.csv")
chk = mysum.merge(authsum, on=["call_type", "distance_m"], suffixes=("_mine", "_auth"))
print("max |mean diff| =", float((chk["mean"] - chk["mean_fidelity"]).abs().max()))
print("max |sd diff|   =", float((chk["sd"] - chk["sd_fidelity"]).abs().max()))
print("n mismatch rows:", int((chk["n"] != chk["n_valid"]).sum()))
results["distance_summary_recompute"] = {
    "max_mean_diff": float((chk["mean"] - chk["mean_fidelity"]).abs().max()),
    "max_sd_diff": float((chk["sd"] - chk["sd_fidelity"]).abs().max()),
    "n_mismatch_rows": int((chk["n"] != chk["n_valid"]).sum()),
}

# ----------------------------------------------- E. independent logistic fits
section("E. INDEPENDENT WEIGHTED LEAST-SQUARES LOGISTIC4 FIT ON DISTANCE MEANS")
auth = pd.read_csv(COMMITTED / "q2_selected_parameters.csv")
auth_par = {r["call_type"]: json.loads(r["parameters_json"]) for _, r in auth.iterrows()}

fit_rows = []
my_params = {}
for call in CALLS:
    sub = mysum[mysum["call_type"] == call]
    d = sub["distance_m"].to_numpy(float)
    y = sub["mean"].to_numpy(float)
    w = sub["n"].to_numpy(float)
    p = fit_logistic4(d, y, w)
    p3 = fit_logistic3_upper1(d, y, w)
    my_params[call] = p
    ap = auth_par[call]
    fit_rows.append({
        "call": call,
        "L_mine": p["L"], "L_auth": ap["L"], "dL": p["L"] - ap["L"],
        "U_mine": p["U"], "U_auth": ap["U"], "dU": p["U"] - ap["U"],
        "d50_mine": p["d50"], "d50_auth": ap["d50"], "dd50": p["d50"] - ap["d50"],
        "k_mine": p["k"], "k_auth": ap["k"], "dk": p["k"] - ap["k"],
        "sse_mine": p["sse"],
        "sse_minus_auth": p["sse"] - (fit_logistic4(d, y, w)["sse"]),
    })
fits = pd.DataFrame(fit_rows)
print(fits[["call", "L_mine", "L_auth", "U_mine", "U_auth",
            "d50_mine", "d50_auth", "k_mine", "k_auth", "sse_mine"]].to_string(index=False))
print("\nmax |delta| by parameter:")
for c in ["L", "U", "d50", "k"]:
    print(f"  {c:4s} {float(fits['d' + c].abs().max()):.3e}")
results["fit_independent"] = fits.to_dict(orient="records")

print("\nNested 3-parameter model with U=1 (flat), same weights:")
sub = mysum[mysum["call_type"] == "flat"]
p3f = fit_logistic3_upper1(sub["distance_m"].to_numpy(float), sub["mean"].to_numpy(float),
                           sub["n"].to_numpy(float))
print(f"  logistic3_upper1 flat: L={p3f['L']:.8f} d50={p3f['d50']:.6f} k={p3f['k']:.8f} "
      f"SSE={p3f['sse']:.12e}")
print(f"  logistic4        flat: L={my_params['flat']['L']:.8f} "
      f"d50={my_params['flat']['d50']:.6f} k={my_params['flat']['k']:.8f} "
      f"SSE={my_params['flat']['sse']:.12e}")
print(f"  SSE difference = {my_params['flat']['sse'] - p3f['sse']:.3e} "
      "(4-param adds an unidentifiable U)")
results["nested_flat"] = {"logistic4": my_params["flat"], "logistic3_upper1": p3f}

# ---------------------------------------------- F. effective distances
section("F. EFFECTIVE DISTANCES AT 0.5 / 0.6 / 0.7 (brentq, no grid)")
auth_dist = pd.read_csv(COMMITTED / "q2_distance_table.csv")
dist_rows = []
for call in CALLS:
    for tau in (0.5, 0.6, 0.7):
        dm = effective_distance(my_params[call], tau)
        da = effective_distance(auth_par[call], tau)
        row = auth_dist[(auth_dist["call_type"] == call) & (auth_dist["threshold"] == tau)].iloc[0]
        analytic = crossing(my_params[call], tau)
        dist_rows.append({
            "call": call, "threshold": tau,
            "dist_mine": dm, "dist_from_auth_params": da,
            "dist_auth_table": float(row["distance_m"]),
            "delta_mine_auth": (dm - float(row["distance_m"])) if dm is not None else None,
            "analytic_crossing_mine": analytic,
            "diff_analytic_vs_brentq": (analytic - dm) if (analytic is not None and dm not in (None, 256.0)) else None,
            "auth_ci_low": float(row["ci_low"]), "auth_ci_high": float(row["ci_high"]),
            "auth_flag_right_censored": bool(row["right_censored"]),
            "auth_flag_ci_high_censored": bool(row["ci_high_censored"]),
        })
dd = pd.DataFrame(dist_rows)
print(dd.to_string(index=False))
print("\nmax |distance_mine - distance_auth| over 9 cells:",
      float(dd["delta_mine_auth"].abs().max()))
results["distances_independent"] = dd.to_dict(orient="records")

# ---------------------------------------------- G. bootstrap-free sanity checks
section("G. BOOTSTRAP-FREE SANITY CHECKS")
sanity = []
sel_curve = pd.read_csv(COMMITTED / "q2_selected_curve.csv")
for call in CALLS:
    p = my_params[call]
    for d in DISTANCES:
        f = float(f_logistic4(p, d))
        obs = float(mysum[(mysum["call_type"] == call) & (mysum["distance_m"] == d)]["mean"].iloc[0])
        auth_f = float(sel_curve[(sel_curve["call_type"] == call) &
                                 (sel_curve["distance_m"] == d)]["fitted_fidelity"].iloc[0])
        sanity.append({"call": call, "distance": d, "F_mine": f, "F_auth_curve": auth_f,
                       "obs_mean": obs, "resid_mine": f - obs, "resid_auth": auth_f - obs})
sdf = pd.DataFrame(sanity)
print(sdf.to_string(index=False))
print("\nRMSE (unweighted over 7 distance means):")
for call in CALLS:
    s = sdf[sdf["call"] == call]
    print(f"  {call:4s} rmse_mine={np.sqrt((s['resid_mine']**2).mean()):.6f} "
          f"rmse_auth={np.sqrt((s['resid_auth']**2).mean()):.6f} "
          f"max|resid|_mine={s['resid_mine'].abs().max():.6f}")
print("\nKey sanity values F(64), F(128), F(256):")
key = sdf[sdf["distance"].isin([64, 128, 256])]
print(key[["call", "distance", "F_mine", "obs_mean", "F_auth_curve"]].to_string(index=False))
results["sanity"] = sdf.to_dict(orient="records")

# analytical edge behaviour
print("\nF(1 m) implied by the selected logistic (should be 1.0 by construction of a")
print("correlation-with-1 m reference):")
for call in CALLS:
    print(f"  {call}: F(1)={float(f_logistic4(my_params[call], 1.0)):.6f}  "
          f"U={my_params[call]['U']:.6f}")
results["F_at_1m"] = {c: float(f_logistic4(my_params[c], 1.0)) for c in CALLS}

# ---------------------------------------------- H. AICc arithmetic
section("H. AICc ARITHMETIC AND EFFECTIVE n")
mc = pd.read_csv(COMMITTED / "q2_model_comparison.csv")
n_obs_map = {}
for call in CALLS:
    n_obs_map[call] = int(mine[(mine["call_type"] == call)]["fidelity"].notna().sum())
print("observation-level n (valid composite rows):", n_obs_map)
aicc_rows = []
for call in CALLS:
    n = 7
    for model in ["logistic4", "logistic3_upper1", "weibull4", "exp2", "hill4"]:
        r = mc[(mc["call_type"] == call) & (mc["model"] == model)].iloc[0]
        k = int(r["n_parameters"])
        rec = n * np.log(max(r["sse"] / n, 1e-15)) + 2 * k + 2 * k * (k + 1) / (n - k - 1)
        n_obs = n_obs_map[call]
        # reconstruct observation-level SSE from observation_rmse
        obs_sse = r["observation_rmse"] ** 2 * n_obs
        rec_obs = (n_obs * np.log(max(obs_sse / n_obs, 1e-15)) + 2 * k
                   + 2 * k * (k + 1) / (n_obs - k - 1))
        aicc_rows.append({
            "call": call, "model": model, "k": k, "sse": r["sse"],
            "aicc_csv": r["aicc"], "aicc_recomputed": rec,
            "delta": r["aicc"] - rec,
            "aicc_rank": r["aicc_rank_within_type"],
            "obs_aicc_csv": r["observation_aicc"],
            "obs_aicc_recomputed": rec_obs,
            "obs_delta": r["observation_aicc"] - rec_obs,
            "n_obs": n_obs,
        })
aic = pd.DataFrame(aicc_rows)
print(aic.to_string(index=False))
print("\nlogistic4 vs logistic3_upper1 distance-mean AICc delta (4-param minus 3-param):")
for call in CALLS:
    a = aic[(aic["call"] == call) & (aic["model"] == "logistic4")]["aicc_recomputed"].iloc[0]
    b = aic[(aic["call"] == call) & (aic["model"] == "logistic3_upper1")]["aicc_recomputed"].iloc[0]
    print(f"  {call}: {a - b:+.4f}  (positive => 3-param preferred)")
print("\nAICc small-sample penalty terms at n=7:")
for k in range(1, 5):
    print(f"  k={k}: 2k={2*k}, 2k(k+1)/(n-k-1)={2*k*(k+1)/(7-k-1):.1f}, total={2*k+2*k*(k+1)/(7-k-1):.1f}")
results["aicc"] = aic.to_dict(orient="records")

# ---------------------------------------------- I. bootstrap/refit diagnostics
section("I. 'BOOTSTRAP' TABLE DIAGNOSTICS (refit, not resampling)")
bs = pd.read_csv(COMMITTED / "q2_bootstrap_distances.csv")
print("rows:", len(bs), " unique (call,rep,threshold):",
      bs.groupby(["call_type", "rep_id", "threshold"]).ngroups)
print("\nper call/threshold:")
brows = []
for call in CALLS:
    for tau in (0.5, 0.6, 0.7):
        s = bs[(bs["call_type"] == call) & (bs["threshold"] == tau)]
        v = s["distance_m"].dropna()
        row = auth_dist[(auth_dist["call_type"] == call) & (auth_dist["threshold"] == tau)].iloc[0]
        brows.append({
            "call": call, "threshold": tau, "n": len(v),
            "n_censored": int(s["right_censored"].sum()),
            "median_refit": float(v.median()),
            "mean_refit": float(v.mean()),
            "q025": float(v.quantile(0.025)), "q975": float(v.quantile(0.975)),
            "point_estimate": float(row["distance_m"]),
            "point_minus_median": float(row["distance_m"] - v.median()),
            "frac_refits_below_point": float((v < row["distance_m"]).mean()),
            "min": float(v.min()), "max": float(v.max()),
        })
bt = pd.DataFrame(brows)
print(bt.to_string(index=False))
print("\nOverall accepted refits per call type (fit_rmse<0.20 & >=5 distances):")
for call in CALLS:
    s = bs[bs["call_type"] == call]
    print(f"  {call}: {s['rep_id'].nunique()} of 300 refits produced any threshold row")
print("\nNOTE: there is no resampling anywhere in bootstrap_selected(); it refits each of")
print("the 300 existing rows. The interval is a between-row spread of a different")
print("estimator (unweighted 4-param fit to <=7 points), not a bootstrap of the")
print("distance-mean estimator.")
results["bootstrap_diag"] = bt.to_dict(orient="records")

# ---------------------------------------------- J. flag semantics
section("J. FLAG SEMANTICS IN q2_distance_table.csv")
print(auth_dist.to_string(index=False))
print("\nRows with right_censored=True:", int(auth_dist["right_censored"].sum()),
      " rows with ci_high_censored=True:", int(auth_dist["ci_high_censored"].sum()))
print("Rows where ci_high_censored=True but right_censored=False:",
      int(((auth_dist["ci_high_censored"]) & (~auth_dist["right_censored"])).sum()))
print("Rows where n_upper_censored>0 but ci_high_censored=False:",
      int(((auth_dist["n_upper_censored"] > 0) & (~auth_dist["ci_high_censored"])).sum()))
print("\nBehavior table flag semantics:")
beh = pd.read_csv(COMMITTED / "q2_behavior_threshold_distances.csv")
print(beh[["call_type", "behavior", "threshold", "distance_m", "status",
           "relative_height_above_floor", "right_censored"]].to_string(index=False))
print("tv/vocal: distance=NaN, status=", beh[(beh.call_type == "tv") &
      (beh.behavior == "vocal")]["status"].iloc[0],
      ", right_censored=", bool(beh[(beh.call_type == "tv") &
      (beh.behavior == "vocal")]["right_censored"].iloc[0]))
print("Analytic tv crossing at tau=0.30 with the reported parameters:",
      crossing(auth_par["tv"], 0.30))
results["flags"] = {
    "right_censored_rows": int(auth_dist["right_censored"].sum()),
    "ci_high_censored_rows": int(auth_dist["ci_high_censored"].sum()),
    "ci_high_but_not_right": int((auth_dist["ci_high_censored"] & ~auth_dist["right_censored"]).sum()),
    "upper_censored_but_flag_false": int(((auth_dist["n_upper_censored"] > 0) &
                                          ~auth_dist["ci_high_censored"]).sum()),
    "tv_tau030_analytic": crossing(auth_par["tv"], 0.30),
}

# ---------------------------------------------- K. weights
section("K. WEIGHT SCHEMES")
w = pd.read_csv(COMMITTED / "q2_weight_schemes.csv")
print(w.to_string(index=False))
print("column sums (excluding equal):",
      {c: float(w[c].sum()) for c in ["q1_information", "critic", "entropy"]})
cw = pd.read_csv(COMMITTED / "q2_composite_weighted.csv")
print("composite_weighted rows:", len(cw), "columns:", list(cw.columns))
print("equal_fisher == fidelity:",
      bool(np.allclose(cw["equal_fisher"], cw["fidelity"], equal_nan=True)))
print("complete_fisher NaN count:", int(cw["complete_fisher"].isna().sum()),
      " equal_fisher NaN count:", int(cw["equal_fisher"].isna().sum()))
print("extra complete-case NaNs (rows dropped):",
      int(cw["complete_fisher"].isna().sum() - cw["equal_fisher"].isna().sum()))
# complete-case n per distance vs primary n
cc = []
for call in CALLS:
    s = cw[cw["call_type"] == call]
    for d in DISTANCES:
        ss = s[s["distance_m"] == d]
        cc.append({"call": call, "distance": d,
                   "n_equal": int(ss["equal_fisher"].notna().sum()),
                   "n_complete": int(ss["complete_fisher"].notna().sum()),
                   "mean_equal": float(ss["equal_fisher"].mean()),
                   "mean_complete": float(ss["complete_fisher"].mean())})
ccd = pd.DataFrame(cc)
print("\ncomplete-case vs equal-weight n and means per distance:")
print(ccd.to_string(index=False))
print("\nmax |mean_equal - mean_complete| =",
      float((ccd["mean_equal"] - ccd["mean_complete"]).abs().max()))
results["weights"] = {"sums": {c: float(w[c].sum()) for c in ["q1_information", "critic", "entropy"]}}
results["complete_case"] = ccd.to_dict(orient="records")

# ---------------------------------------------- L. extreme values / clip impact
section("L. CLIPPING / FISHER-Z EDGE CASES")
a = np.concatenate([raw[k].to_numpy(float).ravel() for k in raw])
a = a[~np.isnan(a)]
print(f"values={a.size} min={a.min():.4f} max={a.max():.4f} "
      f"n>=0.999={int((a>=0.999).sum())} n<=0.001={int((a<=0.001).sum())} "
      f"n_negative={int((a<0).sum())} n_exact_1={int((a==1).sum())}")
print("Authors' clip is [1e-6, 1-1e-6]: negative r would map to z~=0; max z=%.4f"
      % np.arctanh(1 - 1e-6))
print("No negative correlations exist, so the negative-clipping branch is inert")
print("for this dataset (but would silently zero any r<0 if present).")
results["clip"] = {"min": float(a.min()), "max": float(a.max()),
                    "n_negative": int((a < 0).sum()), "n_exact1": int((a == 1).sum()),
                    "max_z": float(np.arctanh(1 - 1e-6))}

# ---------------------------------------------- M. key README numbers vs CSV
section("M. KEY README NUMBERS vs COMMITTED CSVs")
print("selected parameters in README vs CSV:")
for call in CALLS:
    ap = auth_par[call]
    print(f"  {call}: L={ap['L']:.4f} U={ap['U']:.4f} d50={ap['d50']:.2f} k={ap['k']:.5f}")
print("\ndistance table (row order as CSV):")
for _, r in auth_dist.iterrows():
    print(f"  {r['call_type']:4s} tau={r['threshold']:.1f} d={r['distance_m']:.1f} "
          f"CI=[{r['ci_low']:.1f},{r['ci_high']:.1f}] n={r['n_bootstrap_fits']} "
          f"censored={r['n_upper_censored']}")
print("\nREADME says tv 0.5 interval '130.1 to >=256' -> CSV ci_low",
      float(auth_dist[(auth_dist.call_type == 'tv') & (auth_dist.threshold == 0.5)]['ci_low'].iloc[0]))
print("README says mod 0.5 '105.1 to 233.4' -> CSV",
      float(auth_dist[(auth_dist.call_type == 'mod') & (auth_dist.threshold == 0.5)]['ci_low'].iloc[0]),
      float(auth_dist[(auth_dist.call_type == 'mod') & (auth_dist.threshold == 0.5)]['ci_high'].iloc[0]))

# ---------------------------------------------- N. sums / sanity on ranking
section("N. RANK TABLE CROSS-PRODUCT CHECK")
rk = pd.read_csv(COMMITTED / "q2_ranking.csv")
print(rk.to_string(index=False))
print("\nmax n_left*n_right =", int((rk['n_left'] * rk['n_right']).max()),
      " -> the 'difference' vector is an outer product, not a paired difference.")
print("No rep_id pairing is used between call types.")

# ---------------------------------------------- O. sensitivity reproducibility
section("O. SENSITIVITY: equal_fisher refit vs primary table")
sens = pd.read_csv(COMMITTED / "q2_sensitivity_distances.csv")
eq = sens[sens["scheme"] == "equal_fisher"]
m = eq.merge(auth_dist[["call_type", "threshold", "distance_m"]],
             on=["call_type", "threshold"], suffixes=("_sens", "_main"))
print("max |equal_fisher refit distance - main distance| =",
      float((m["distance_m_sens"] - m["distance_m_main"]).abs().max()))
comp = sens[sens["scheme"] == "complete_fisher"]
mc2 = comp.merge(auth_dist[["call_type", "threshold", "distance_m"]],
                 on=["call_type", "threshold"], suffixes=("_cc", "_main"))
print("complete_fisher vs main: max diff =",
      float((mc2["distance_m_cc"] - mc2["distance_m_main"]).abs().max()),
      " (0 for flat/mod if masks align; tv differs slightly)")
print(mc2[["call_type", "threshold", "distance_m_cc", "distance_m_main"]].to_string(index=False))
results["sensitivity_check"] = {
    "equal_vs_main_max_diff": float((m["distance_m_sens"] - m["distance_m_main"]).abs().max()),
    "complete_vs_main_max_diff": float((mc2["distance_m_cc"] - mc2["distance_m_main"]).abs().max()),
}

# write JSON summary
with open(LOG / "independent_audit.json", "w", encoding="utf-8") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1, default=str)
print("\nJSON summary written to", LOG / "independent_audit.json")
