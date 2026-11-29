"""Focused re-check of acoustic-layer blockers B1-B3 on the current package."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares, minimize

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
OUT = ROOT / "q2 yazeli" / "q2_analysis"
AUD = ROOT / "q2_work" / "audit2"

FILES = {
    "flat": ["Data03_correlation1m_flat_call_spectrogram.csv",
             "Data06_correlation1m_flat_call_amplitude_spectrum.csv",
             "Data09_correlation1m_flat_call_envelope.csv"],
    "mod": ["Data04_correlation1m_modulated_call_spectrogram.csv",
            "Data07_correlation1m_modulated_call_amplitude_spectrum.csv",
            "Data10_correlation1m_modulated_call_envelope.csv"],
    "tv": ["Data05_correlation1m_twovoice_call_spectrogram.csv",
           "Data08_correlation1m_twovoice_call_amplitude_spectrum.csv",
           "Data11_correlation1m_twovoice_call_envelope.csv"],
}
DIST = [4, 8, 16, 32, 64, 128, 256]


def build(call_type):
    frames = [pd.read_csv(RAW / f) for f in FILES[call_type]]
    out = []
    for rep in range(len(frames[0])):
        for j, d in enumerate(DIST):
            vals = [fr.iloc[rep, j] for fr in frames]
            z = [np.arctanh(min(max(float(v), 1e-6), 1 - 1e-6)) for v in vals if pd.notna(v)]
            fid = float(np.tanh(np.mean(z))) if z else np.nan
            out.append(dict(call_type=call_type, rep_id=rep, distance_m=d,
                            n_family=len(z), fidelity=fid,
                            r_spec=vals[0], r_amp=vals[1], r_env=vals[2]))
    return pd.DataFrame(out)


comp = pd.concat([build(ct) for ct in FILES], ignore_index=True)

# ---------------------------------------------------------------- B1
tvb = pd.read_csv(OUT / "q2_bootstrap_distances.csv")
dist_tab = pd.read_csv(OUT / "q2_distance_table.csv")
tv256 = comp[(comp.call_type == "tv") & (comp.distance_m == 256)]
tv256_obs = tv256.dropna(subset=["fidelity"])
b1 = {
    "tv_256_rows": int(len(tv256)),
    "tv_256_with_any_family": int(len(tv256_obs)),
    "tv_256_all_three_missing": int((tv256["n_family"] == 0).sum()),
    "tv_256_observed_min": float(tv256_obs.fidelity.min()),
    "tv_256_observed_max": float(tv256_obs.fidelity.max()),
    "tv_256_observed_mean": float(tv256_obs.fidelity.mean()),
    "tv_256_n_above_0p5": int((tv256_obs.fidelity > 0.5).sum()),
    "table_tv_rows": dist_tab[dist_tab.call_type == "tv"][["threshold", "distance_m", "ci_high", "n_bootstrap_fits", "n_upper_censored", "ci_high_censored"]].to_dict("records"),
}
# map censored refits
rep_fid = comp[comp.call_type == "tv"].pivot(index="rep_id", columns="distance_m", values="fidelity")
cens_map = []
for thr in (0.5, 0.6, 0.7):
    sub = tvb[(tvb.call_type == "tv") & (tvb.threshold == thr)]
    cens = sub[sub.distance_m >= 256 - 1e-8]
    obs = sub[sub.distance_m.notna() & (sub.distance_m < 256 - 1e-8)]
    cens_nan256 = int(rep_fid.loc[cens.rep_id, 256.0].isna().sum())
    obs_nan256 = int(rep_fid.loc[obs.rep_id, 256.0].isna().sum())
    obs_with256 = int(rep_fid.loc[obs.rep_id, 256.0].notna().sum())
    cens_with256 = int(rep_fid.loc[cens.rep_id, 256.0].notna().sum())
    cens_map.append(dict(threshold=thr, n_censored=len(cens), n_censored_missing_256=cens_nan256,
                         n_censored_with_256=cens_with256, n_finite=len(obs),
                         n_finite_missing_256=obs_nan256, n_finite_with_256=obs_with256,
                         max_finite_distance=float(sub.distance_m.max())))
b1["censored_mapping"] = cens_map

# ---------------------------------------------------------------- B2
b2 = []
for ct in ("flat", "mod", "tv"):
    for thr in (0.5, 0.6, 0.7):
        row = dist_tab[(dist_tab.call_type == ct) & np.isclose(dist_tab.threshold, thr)].iloc[0]
        sub = tvb[(tvb.call_type == ct) & np.isclose(tvb.threshold, thr)]["distance_m"].dropna()
        b2.append(dict(call_type=ct, threshold=thr, point=float(row.distance_m),
                       n_fits=int(len(sub)), refit_mean=float(sub.mean()), refit_median=float(sub.median()),
                       refit_q025=float(sub.quantile(0.025)), refit_q975=float(sub.quantile(0.975)),
                       frac_below_point=float((sub < row.distance_m).mean()),
                       point_pct_rank=float((sub < row.distance_m).mean()),
                       reported_ci_low=float(row.ci_low), reported_ci_high=float(row.ci_high),
                       table_n_bootstrap_fits=int(row.n_bootstrap_fits)))
b2df = pd.DataFrame(b2)

# ---------------------------------------------------------------- B3
summ = pd.read_csv(OUT / "q2_distance_summary.csv")
tvsum = summ[summ.call_type == "tv"].sort_values("distance_m")
d = tvsum.distance_m.to_numpy(float)
y = tvsum.mean_fidelity.to_numpy(float)
w = tvsum.n_valid.to_numpy(float)
w = w / w.mean()


def pred(p, dd):
    L, U, d50, k = p
    return L + (U - L) / (1 + np.exp(np.clip(k * (dd - d50), -50, 50)))


def fit4(weights, kfix=None):
    if kfix is None:
        def res(p):
            return np.sqrt(weights) * (pred(p, d) - y)
        lb, ub = [0, 0.001, 1, 1e-4], [0.95, 1.0, 400, 3.0]
        best = None
        rng = np.random.default_rng(7)
        starts = [[0.16, 1.0, 75, 0.02], [0.28, 0.77, 131, 0.44], [0.23, 0.84, 136, 0.028]]
        starts += [list(np.array([rng.uniform(0, 0.4), rng.uniform(0.5, 1), rng.uniform(30, 250), rng.uniform(0.005, 2)])) for _ in range(150)]
        for s in starts:
            r = least_squares(res, s, bounds=(lb, ub), xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=20000)
            if best is None or r.cost < best.cost:
                best = r
        L, U, d50, k = best.x
        sse = float(np.sum(weights * (pred(best.x, d) - y) ** 2))
        return dict(L=L, U=U, d50=d50, k=k, sse=sse, success=bool(best.success))
    else:
        def res(p):
            L, U, d50 = p
            return np.sqrt(weights) * (pred([L, U, d50, kfix], d) - y)
        best = None
        for s in [[0.16, 1.0, 75], [0.28, 0.77, 131], [0.23, 0.84, 136], [0.1, 0.9, 100], [0.3, 0.8, 200]]:
            r = least_squares(res, s, bounds=([0, 0.001, 1], [0.95, 1.0, 400]), xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=20000)
            if best is None or r.cost < best.cost:
                best = r
        L, U, d50 = best.x
        return dict(L=L, U=U, d50=d50, k=kfix, sse=float(np.sum(weights * (pred([L, U, d50, kfix], d) - y) ** 2)), success=bool(best.success))


unw = np.ones_like(w)
fit_main = fit4(w)
fit_unw = fit4(unw)
probe = {"weighted_main": fit_main, "unweighted": fit_unw}
klist = (0.25, 0.30, 0.32936263, 0.36, 0.40, 0.44027607729166646, 0.50, 0.60, 0.80, 1.0, 1.5, 2.0)
for kk in klist:
    probe[f"k={kk}"] = fit4(w, kfix=kk)
b3 = dict(
    profile_k=pd.read_csv(OUT / "q2_profile_k.csv").to_dict("records"),
    weighted_fit=fit_main,
    fixed_k_fits=probe,
)
# k interval with delta SSE inside the committed profile criterion for tv
crit = float(pd.read_csv(OUT / "q2_profile_k.csv").query("call_type=='tv'")["interval_criterion"].iloc[0])
inside = [kk for kk in klist if probe[f"k={kk}"]["sse"] <= crit]
b3["tv_interval_criterion"] = crit
b3["k_values_inside_95pct_profile"] = inside
b3["sse_range_inside"] = [min(probe[f"k={kk}"]["sse"] for kk in inside), max(probe[f"k={kk}"]["sse"] for kk in inside)]

# ---------------------------------------------------------------- missing / complete-case
longw = pd.read_csv(OUT / "q2_composite_weighted.csv")
miss = {}
for fam in ("spectrogram", "amplitude", "envelope"):
    for (ct, dist), g in longw.groupby(["call_type", "distance_m"]):
        miss[f"{ct}|{int(dist)}|{fam}"] = int(g[fam].isna().sum())
b_extra = {
    "composite_rows": int(len(longw)),
    "complete_vs_equal_max_abs_diff": float(np.nanmax(np.abs(longw["complete_fisher"] - longw["equal_fisher"]))),
    "n_complete_nan": int(longw["complete_fisher"].isna().sum()),
    "n_equal_nan": int(longw["equal_fisher"].isna().sum()),
    "missing_counts_by_family_distance": miss,
}
# model comparison duplicates
mc = pd.read_csv(OUT / "q2_model_comparison.csv")
dups = {}
for ct, g in mc.groupby("call_type"):
    vc = g["aicc"].round(9).value_counts()
    dups[ct] = {float(k): int(v) for k, v in vc[vc > 1].items()}
b_extra["n_models_per_type"] = int(mc.groupby("call_type").size().iloc[0])
b_extra["aicc_duplicate_groups"] = dups

res = dict(B1=b1, B2=b2df.round(6).to_dict("records"), B3=b3, extras=b_extra)
with open(AUD / "acoustic_recheck_results.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=2, default=str)
print(json.dumps(res, indent=2, default=str)[:20000])
