"""Independent acoustic recomputation for Q2-V verification.

Does not import any code from q2_work/model_v2. Reads Data03-11 directly,
rebuilds the composite Fisher-z fidelity, fits the weighted four-parameter
logistic, profiles k, computes crossings, checks 256 m support, and runs a
1,000-draw same-estimator bootstrap of the weighted distance-mean fit.
"""
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
RAW = REPO / "2026APMCM_C_Q1Q3" / "data" / "raw"
OUT = REPO / "q2_work" / "verify" / "q2v"
OUT.mkdir(parents=True, exist_ok=True)

DIST = np.array([4.0, 8.0, 16.0, 32.0, 64.0, 128.0, 256.0])
CALLS = ["flat", "mod", "tv"]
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
COMMITTED = {
    "flat": dict(L=0.16385, U=1.00000, k=0.02243, d50=74.759),
    "mod": dict(L=0.23002, U=0.84503, k=0.02783, d50=135.835),
    "tv": dict(L=0.27923, U=0.76720, k=0.44028, d50=131.336),
}


def build_composite():
    frames = {}
    for ct, names in FILES.items():
        fam = [pd.read_csv(RAW / n) for n in names]
        assert all(f.shape == (300, 7) for f in fam), (ct, [f.shape for f in fam])
        stack = np.stack([f.to_numpy(float) for f in fam], axis=0)  # 3 x 300 x 7
        z = np.arctanh(np.clip(stack, 1e-6, 1 - 1e-6))
        with np.errstate(invalid="ignore"):
            mean_z = np.nanmean(z, axis=0)
            fid = np.tanh(mean_z)
        nfam = np.sum(np.isfinite(stack), axis=0)
        fid = np.where(nfam > 0, fid, np.nan)
        frames[ct] = {"fid": fid, "nfam": nfam}
    return frames


def summary_arrays(fid):
    n = np.sum(np.isfinite(fid), axis=0).astype(float)
    y = np.array([np.nanmean(fid[:, j]) if n[j] else np.nan for j in range(7)])
    return y, n


def theta_from_params(L, U, k, d50):
    low = min(max(L, 1e-9), 0.95 - 1e-9)
    upper = min(U, 1 - 1e-9)
    z_l = math.log((low / 0.95) / (1 - low / 0.95))
    frac = (upper - low) / (1 - low)
    frac = min(max(frac, 1e-9), 1 - 1e-9)
    z_u = math.log(frac / (1 - frac))
    return np.array([z_l, z_u, math.log(k), math.log(max(d50 - 4.0, 1e-6))])


def params_from_theta(th):
    low = 0.95 / (1 + math.exp(-th[0]))
    upper = low + (1 - low) / (1 + math.exp(-th[1]))
    return dict(L=low, U=upper, k=float(math.exp(th[2])), d50=float(4 + math.exp(th[3])))


def predict(th, d):
    p = params_from_theta(th)
    return p["L"] + (p["U"] - p["L"]) / (1 + np.exp(np.clip(p["k"] * (d - p["d50"]), -60, 60)))


def fit_wls(d, y, w, starts, fixed_k=None, max_nfev=4000):
    w = np.asarray(w, float)
    w = w / w.mean()
    sw = np.sqrt(w)
    best = None
    for s in starts:
        if fixed_k is not None:
            # optimize L,U,d50 with log k held fixed
            def fun(t3):
                th = np.array([t3[0], t3[1], s[2], t3[2]])
                return sw * (predict(th, d) - y)
            t0 = np.array([s[0], s[1], s[3]])
            try:
                r = least_squares(fun, t0, method="trf",
                                  bounds=([-12, -12, -1.0], [40, 40, 10.0]),
                                  x_scale="jac", max_nfev=max_nfev,
                                  ftol=1e-14, xtol=1e-14, gtol=1e-14)
            except Exception:
                continue
            th = np.array([r.x[0], r.x[1], s[2], r.x[2]])
            sse = float(np.sum(fun(r.x) ** 2))
        else:
            def fun(t):
                return sw * (predict(t, d) - y)
            try:
                r = least_squares(fun, s, method="trf",
                                  bounds=([-12, -12, -10, -1.0], [40, 40, 6, 10.0]),
                                  x_scale="jac", max_nfev=max_nfev,
                                  ftol=1e-14, xtol=1e-14, gtol=1e-14)
            except Exception:
                continue
            th = r.x
            sse = float(np.sum(fun(th) ** 2))
        if np.isfinite(sse):
            if best is None or sse < best[0]:
                best = (sse, th, [])
            if best is not None and sse <= best[0] + 1e-8 * (1 + best[0]):
                pass
    return best


def multistart_fits(d, y, w, base, n_random=40, seed=7):
    rng = np.random.default_rng(seed)
    starts = [theta_from_params(**base)]
    for k in (0.01, 0.03, 0.1, 0.44, 1.5, 5.0):
        starts.append(theta_from_params(base["L"], base["U"], k, base["d50"]))
    for _ in range(n_random):
        L = rng.uniform(0.03, 0.5)
        U = rng.uniform(max(L + 0.05, 0.55), 0.999)
        k = float(10 ** rng.uniform(-2.5, 1.2))
        d50 = float(rng.uniform(10, 260))
        starts.append(theta_from_params(L, U, k, d50))
    results = []
    for s in starts:
        try:
            r = least_squares(lambda t: np.sqrt(w / w.mean()) * (predict(t, d) - y),
                              s, method="trf",
                              bounds=([-12, -12, -10, -1.0], [40, 40, 6, 10.0]),
                              x_scale="jac", max_nfev=4000,
                              ftol=1e-14, xtol=1e-14, gtol=1e-14)
            sse = float(np.sum((np.sqrt(w / w.mean()) * (predict(r.x, d) - y)) ** 2))
            results.append((sse, r.x))
        except Exception:
            pass
    best_sse = min(q[0] for q in results)
    tied = [q for q in results if q[0] <= best_sse + 1e-8 * (1 + best_sse)]
    return results, best_sse, tied


def crossing(p, threshold):
    L, U, k, d50 = p["L"], p["U"], p["k"], p["d50"]
    if threshold >= U:
        return float("nan"), "above_acoustic_ceiling"
    if threshold <= L:
        return float("nan"), "below_acoustic_floor"
    d = d50 + math.log((U - threshold) / (threshold - L)) / k
    if d < 4 - 1e-9:
        return d, "distance_below_4m"
    if d > 256 + 1e-9:
        return d, "distance_above_256m"
    return d, "interior"


def focused_fit(d, y, w, theta0, fixed_k=False):
    """Mirror the v2 focused estimator: starts from theta0 (+ k multipliers),
    keep near-tied solution closest to theta0."""
    if fixed_k:
        starts = [theta0]
        best = fit_wls(d, y, w, starts, fixed_k=theta0[2])
        return best[1], best[0]
    starts = [theta0]
    for f in (0.5, 2.0, 4.0):
        s = theta0.copy()
        s[2] = math.log(max(math.exp(theta0[2]) * f, 1e-4))
        starts.append(s)
    w = np.asarray(w, float)
    w = w / w.mean()
    sw = np.sqrt(w)
    results = []
    for s in starts:
        try:
            r = least_squares(lambda t: sw * (predict(t, d) - y), s, method="trf",
                              bounds=([-12, -12, -10, -1.0], [40, 40, 6, 10.0]),
                              x_scale="jac", max_nfev=4000,
                              ftol=1e-14, xtol=1e-14, gtol=1e-14)
            sse = float(np.sum((sw * (predict(r.x, d) - y)) ** 2))
            results.append((sse, r.x))
        except Exception:
            pass
    best_sse = min(q[0] for q in results)
    tied = [q for q in results if q[0] <= best_sse + 1e-8 * (1 + best_sse)]
    tied.sort(key=lambda q: float(np.sum((q[1] - theta0) ** 2)))
    return tied[0][1], tied[0][0]


def main():
    out = {}
    comp = build_composite()

    # Compare composite with v2 CSV
    v2comp = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_composite_v2.csv")
    mine = []
    for ct in CALLS:
        fid = comp[ct]["fid"]
        for rep in range(300):
            for j, d in enumerate(DIST):
                mine.append((ct, rep, d, fid[rep, j]))
    mine_df = pd.DataFrame(mine, columns=["call_type", "rep_id", "distance_m", "fidelity_mine"])
    merged = v2comp.merge(mine_df, on=["call_type", "rep_id", "distance_m"], how="outer")
    diff = np.abs(merged["fidelity"] - merged["fidelity_mine"])
    out["composite_max_abs_diff"] = float(np.nanmax(diff))
    out["composite_nan_mismatch"] = int((merged["fidelity"].isna() != merged["fidelity_mine"].isna()).sum())

    # Distance means and counts
    means = {}
    for ct in CALLS:
        y, n = summary_arrays(comp[ct]["fid"])
        means[ct] = {"y": y.tolist(), "n": n.tolist()}
    out["distance_means"] = means

    # Point fits
    point = {}
    for ct in CALLS:
        y = np.array(means[ct]["y"])
        n = np.array(means[ct]["n"])
        results, best_sse, tied = multistart_fits(y=y, d=DIST, w=n, base=COMMITTED[ct], n_random=60, seed=101 + len(ct))
        # choose the tied solution closest to committed theta (same convention as v2)
        base_th = theta_from_params(**COMMITTED[ct])
        tied.sort(key=lambda q: float(np.sum((q[1] - base_th) ** 2)))
        th = tied[0][1]
        p = params_from_theta(th)
        p["sse"] = float(np.sum((np.sqrt(n / n.mean()) * (predict(th, DIST) - y)) ** 2))
        p["n_tied"] = len(tied)
        ks = sorted({round(params_from_theta(q[1])["k"], 6) for q in tied})
        p["tied_k_values"] = ks
        p["best_sse"] = best_sse
        dcross = {}
        for t in (0.5, 0.6, 0.7):
            dist, status = crossing(p, t)
            dcross[str(t)] = {"distance": dist, "status": status}
        p["crossings"] = dcross
        point[ct] = p
    out["point_fits"] = point

    # Compare to selected parameters / distance table
    sel = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_selected_parameters_v2.csv").set_index("call_type")
    dtab = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_distance_table_v2.csv")
    comp_rows = []
    for ct in CALLS:
        p = point[ct]
        sr = sel.loc[ct]
        comp_rows.append({
            "call_type": ct,
            "L_mine": p["L"], "L_v2": float(sr["L"]), "dL": p["L"] - float(sr["L"]),
            "U_mine": p["U"], "U_v2": float(sr["U"]), "dU": p["U"] - float(sr["U"]),
            "k_mine": p["k"], "k_v2": float(sr["k_raw_numeric"]), "dk": p["k"] - float(sr["k_raw_numeric"]),
            "d50_mine": p["d50"], "d50_v2": float(sr["d50_m"]), "dd50": p["d50"] - float(sr["d50_m"]),
            "sse_mine": p["sse"], "sse_v2": float(sr["sse_weighted"]),
        })
        for t in (0.5, 0.6, 0.7):
            v2row = dtab[(dtab.call_type == ct) & np.isclose(dtab.threshold, t)].iloc[0]
            comp_rows[-1][f"dist{t}_mine"] = p["crossings"][str(t)]["distance"]
            comp_rows[-1][f"dist{t}_v2"] = float(v2row["point_distance_m"])
            comp_rows[-1][f"d_dist{t}"] = p["crossings"][str(t)]["distance"] - float(v2row["point_distance_m"])
    out["point_comparison"] = comp_rows

    # k profile: SSE at reported bounds, and independent scan
    profile = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_profile_k_v2.csv").set_index("call_type")
    prof = {}
    for ct in CALLS:
        y = np.array(means[ct]["y"]); n = np.array(means[ct]["n"])
        th0 = theta_from_params(point[ct]["L"], point[ct]["U"], point[ct]["k"], point[ct]["d50"])
        prow = profile.loc[ct]
        sse_min = float(prow["sse_min"])
        crit = sse_min * (1 + 10.128 / 3)
        rec = {"sse_min_v2": sse_min, "criterion_recomputed": crit,
               "criterion_v2": float(prow["interval_criterion"])}
        for label, k in (("k_low", float(prow["k_low"])), ("k_high", float(prow["k_high"])),
                         ("k_mle", float(prow["k_mle"]))):
            starts = []
            for L in (0.05, 0.15, 0.23, 0.279):
                for U in (0.6, 0.77, 0.85, 1.0):
                    if U > L:
                        starts.append(theta_from_params(L, U, k, point[ct]["d50"]))
            best = fit_wls(DIST, y, n, starts, fixed_k=math.log(k))
            bp = params_from_theta(best[1]) if best[1] is not None else {}
            rec[label] = {"k": k, "sse": best[0], "dL": bp.get("L", np.nan),
                          "dU": bp.get("U", np.nan),
                          "d50": bp.get("d50", np.nan),
                          "inside": bool(best[0] <= crit)}
        prof[ct] = rec
    out["k_profile_check"] = prof

    # Scan k grid to check flatness (tv/mod) and profile membership
    scans = {}
    for ct in ("mod", "tv"):
        y = np.array(means[ct]["y"]); n = np.array(means[ct]["n"])
        grid = np.array([0.002, 0.004, 0.0062, 0.008227, 0.02, 0.05, 0.1, 0.2, 0.440279,
                         0.8, 1.5, 2.0, 4.1487, 8.0, 20.0, 50.0])
        vals = []
        for k in grid:
            starts = [theta_from_params(L, U, k, point[ct]["d50"])
                      for L in (0.05, 0.15, 0.279) for U in (0.6, 0.767, 0.85, 1.0) if U > L]
            best = fit_wls(DIST, y, n, starts, fixed_k=math.log(k))
            vals.append({"k": float(k), "sse": float(best[0]),
                         "d50": float(params_from_theta(best[1])["d50"]) if best[1] is not None else None})
        scans[ct] = vals
    out["k_scan"] = scans

    # 256 m observed support
    obs = {}
    for ct in CALLS:
        fid = comp[ct]["fid"][:, 6]
        vals = fid[np.isfinite(fid)]
        obs[ct] = {"n": int(vals.size), "mean": float(vals.mean()), "sd": float(vals.std(ddof=1)),
                   "min": float(vals.min()), "max": float(vals.max()),
                   "n_above_0.5": int((vals > 0.5).sum())}
    out["observed_256"] = obs

    # Bootstrap: same-estimator percentile, 1000 draws
    boot_draws = 1000
    boot = {}
    for ct in CALLS:
        fid = comp[ct]["fid"]
        nrep = fid.shape[0]
        y0 = np.array(means[ct]["y"]); n0 = np.array(means[ct]["n"])
        th0 = theta_from_params(point[ct]["L"], point[ct]["U"], point[ct]["k"], point[ct]["d50"])
        rng = np.random.default_rng(9000 + CALLS.index(ct))
        cross = {0.5: [], 0.6: [], 0.7: []}
        ks = []
        fails = 0
        for _ in range(boot_draws):
            idx = rng.integers(0, nrep, nrep)
            vals = fid[idx, :]
            counts = np.sum(np.isfinite(vals), axis=0).astype(float)
            yy = np.array([np.nanmean(vals[:, j]) if counts[j] else np.nan for j in range(7)])
            valid = counts > 0
            if valid.sum() < 5:
                fails += 1
                continue
            try:
                th, sse = focused_fit(DIST[valid], yy[valid], counts[valid], th0)
            except Exception:
                fails += 1
                continue
            if not np.all(np.isfinite(th)):
                fails += 1
                continue
            p = params_from_theta(th)
            ks.append(p["k"])
            for t in (0.5, 0.6, 0.7):
                dist, status = crossing(p, t)
                cross[t].append(dist if status == "interior" else np.nan)
        rec = {"n": boot_draws, "fails": fails, "k_quantiles": np.nanquantile(ks, [0.025, 0.5, 0.975]).tolist(),
               "k_min": float(np.min(ks)), "k_max": float(np.max(ks))}
        for t in (0.5, 0.6, 0.7):
            arr = np.array(cross[t], float)
            rec[str(t)] = {"n_finite": int(np.isfinite(arr).sum()),
                           "q025": float(np.nanquantile(arr, 0.025)),
                           "q500": float(np.nanquantile(arr, 0.5)),
                           "q975": float(np.nanquantile(arr, 0.975))}
        boot[ct] = rec
    out["bootstrap"] = boot

    # fast fixed-k bootstrap for tv, to confirm branch equivalence
    ct = "tv"
    fid = comp[ct]["fid"]; nrep = fid.shape[0]
    th0 = theta_from_params(point[ct]["L"], point[ct]["U"], point[ct]["k"], point[ct]["d50"])
    rng = np.random.default_rng(4242)
    arr50 = []
    for _ in range(boot_draws):
        idx = rng.integers(0, nrep, nrep)
        vals = fid[idx, :]
        counts = np.sum(np.isfinite(vals), axis=0).astype(float)
        yy = np.array([np.nanmean(vals[:, j]) if counts[j] else np.nan for j in range(7)])
        valid = counts > 0
        best = fit_wls(DIST[valid], yy[valid], counts[valid], [th0], fixed_k=th0[2])
        p = params_from_theta(best[1])
        d, st = crossing(p, 0.5)
        arr50.append(d if st == "interior" else np.nan)
    arr50 = np.array(arr50, float)
    out["tv_fixedk_bootstrap_t50"] = {"n_finite": int(np.isfinite(arr50).sum()),
                                       "q025": float(np.nanquantile(arr50, 0.025)),
                                       "q500": float(np.nanquantile(arr50, 0.5)),
                                       "q975": float(np.nanquantile(arr50, 0.975))}

    # Distance table point support state checks
    checks = {}
    checks["point_rows"] = int(len(dtab))
    checks["point_status_values"] = dtab["point_status"].value_counts().to_dict()
    checks["point_support_values"] = dtab["point_support_state"].value_counts().to_dict()
    checks["ci_high_censored_true"] = int(dtab["ci_high_censored"].sum())
    checks["any_point_ge_256"] = bool((dtab["point_distance_m"] >= 256).any())
    checks["any_point_censored_256"] = bool(((dtab["point_distance_m"] >= 256) | dtab["ci_high_censored"]).any())
    checks["max_point_distance"] = float(dtab["point_distance_m"].max())
    out["distance_table_checks"] = checks

    with open(OUT / "acoustic_independent.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=float)

    # Console summary
    print("composite max diff vs v2:", out["composite_max_abs_diff"], "nan mismatch:", out["composite_nan_mismatch"])
    print("\nPoint comparison:")
    print(pd.DataFrame(comp_rows).to_string(index=False))
    print("\nObserved 256:")
    print(pd.DataFrame(obs).T.to_string())
    print("\nk profile:")
    for ct in CALLS:
        print(ct, json.dumps(prof[ct], default=float))
    print("\ntv k scan:")
    print(pd.DataFrame(scans["tv"]).to_string(index=False))
    print("\nmod k scan:")
    print(pd.DataFrame(scans["mod"]).to_string(index=False))
    print("\nBootstrap:")
    for ct in CALLS:
        print(ct, json.dumps(boot[ct], default=float))
    print("\ntv fixed-k t50:", out["tv_fixedk_bootstrap_t50"])
    print("\nDistance table checks:", checks)


if __name__ == "__main__":
    main()
