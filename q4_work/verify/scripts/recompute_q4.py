"""Independent Q4 verification recomputation.

Reads only inputs (Q2 v2 model files, Q3 v2 predictions, raw Data02/Data03-11)
and the Q4 CSVs under test. Rebuilds F, P, composites, radii, envelopes,
scenarios, responders and selected Data02 counts with this script's own code.

Run:  C:/ProgramData/Anaconda3/python.exe -I q4_work/verify/scripts/recompute_q4.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq, least_squares

ROOT = Path(r"c:/Users/admin/Desktop/亚太杯/math")
Q2 = ROOT / "q2_work" / "model_v2"
Q3 = ROOT / "q3_work" / "fix"
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
Q4 = ROOT / "q4_work" / "analysis"
OUT = ROOT / "q4_work" / "verify" / "recompute_out.txt"

CALLS = ["flat", "mod", "tv"]
DIST = np.array([5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200], float)
DIST7 = np.array([4, 8, 16, 32, 64, 128, 256], float)
GRID = np.linspace(5.0, 200.0, 20001)
GRID_F = np.linspace(4.0, 256.0, 25201)

LINES: list[str] = []
WARN: list[str] = []


def say(s: str = "") -> None:
    LINES.append(s)
    print(s)


def check(name: str, claimed, got, tol=5e-3, unit="") -> None:
    try:
        c = float(claimed)
        g = float(got)
        ok = abs(c - g) <= tol
        tag = "PASS" if ok else "FAIL"
        if not ok:
            WARN.append(f"{name}: claimed {c} got {g}")
        say(f"[{tag}] {name}: claimed={c:.6g}{unit} recomputed={g:.6g}{unit} diff={g-c:+.3g}")
    except Exception as exc:  # noqa: BLE001
        WARN.append(f"{name}: compare error {exc}")
        say(f"[ERR ] {name}: claimed={claimed!r} got={got!r} ({exc})")


def f4(p, d):
    d = np.asarray(d, float)
    return p["L"] + (p["U"] - p["L"]) / (1.0 + np.exp(np.clip(p["k"] * (d - p["d50"]), -50, 50)))


def root_largest(func, grid=GRID):
    v = np.asarray(func(grid), float)
    idx = np.where(np.sign(v[:-1]) * np.sign(v[1:]) < 0)[0]
    roots = []
    for i in idx:
        try:
            roots.append(float(brentq(lambda x: float(func(x)), grid[i], grid[i + 1],
                                      xtol=1e-12, rtol=1e-14, maxiter=300)))
        except Exception:  # noqa: BLE001
            pass
    return max(roots) if roots else np.nan


def f_hill4(p, d):
    d = np.asarray(d, float)
    ratio = np.clip((d - 4.0) / p["scale"], 0.0, 1e12)
    return p["L"] + (p["U"] - p["L"]) / (1.0 + np.power(ratio, p["b"]))


def f_weibull4(p, d):
    d = np.asarray(d, float)
    ratio = np.clip((d - 4.0) / p["scale"], 0.0, 1e12)
    return p["L"] + (p["U"] - p["L"]) * np.exp(-np.power(ratio, p["b"]))


def f_anchor(p, d):
    d = np.asarray(d, float)
    return p["L"] + (1.0 - p["L"]) / (1.0 + np.exp(np.clip(p["k"] * (d - p["d50"]), -50, 50)))


def f_curve(model, p, d):
    if model == "logistic4":
        return f4(p, d)
    if model == "hill4":
        return f_hill4(p, d)
    if model == "weibull4":
        return f_weibull4(p, d)
    if model in ("logistic3_anchor", "logistic3_upper1"):
        return f_anchor(p, d)
    raise ValueError(model)


# ---------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------
q2sel = pd.read_csv(Q2 / "q2_selected_parameters_v2.csv")
q2forms = pd.read_csv(Q2 / "q2_model_form_distances_v2.csv")
q2prof = pd.read_csv(Q2 / "q2_profile_k_detail.csv")
q3 = pd.read_csv(Q3 / "q3_presp_v2.csv")
q3all = q3[q3["context"] == "all"].copy()

idx = pd.read_csv(Q4 / "q4_index_v2.csv")
rad = pd.read_csv(Q4 / "q4_radius_v2.csv")
rec = pd.read_csv(Q4 / "q4_recognition_v2.csv")
scen = pd.read_csv(Q4 / "q4_scen_v2.csv")
scene = pd.read_csv(Q4 / "q4_scen_e_v2.csv")
sens = pd.read_csv(Q4 / "q4_sensitivity.csv")
resp = pd.read_csv(Q4 / "q4_responders_v2.csv")

PRIMARY = {}
P_FUN = {}
for ct in CALLS:
    r = q2sel[q2sel.call_type == ct].iloc[0]
    PRIMARY[ct] = {"L": float(r.L), "U": float(r.U), "d50": float(r.d50_m), "k": float(r.k_raw_numeric)}
    q = q3all[q3all.call_type == ct].sort_values("distance_m")
    P_FUN[ct] = {
        "pt": PchipInterpolator(q.distance_m.to_numpy(), q.p_resp.to_numpy()),
        "lo": PchipInterpolator(q.distance_m.to_numpy(), q.ci_low.to_numpy()),
        "hi": PchipInterpolator(q.distance_m.to_numpy(), q.ci_high.to_numpy()),
        "tab": q,
    }

# F candidate curves (primary + distinct model forms + profile refits)
CAND = {}
for ct in CALLS:
    out = [("primary", "logistic4", PRIMARY[ct])]
    fm = q2forms[(q2forms.call_type == ct) & (q2forms.distinct_curve_family.astype(bool))
                 & (q2forms.model != "logistic4")]
    for _, x in fm.iterrows():
        out.append((f"form {x.model}", x.model, json.loads(x.parameters_json)))
    pr = q2prof[(q2prof.call_type == ct) & (q2prof.inside_95_profile.astype(bool))]
    for _, x in pr.iterrows():
        out.append((f"profile k={x.k:.6g}", "logistic4", json.loads(x.parameters_json)))
    CAND[ct] = out
    say(f"[INFO] {ct}: {len(out)} F candidate curves "
        f"(1 primary + {len(fm)} model forms + {len(pr)} profile refits)")

say("=" * 100)
say("Q4 INDEPENDENT RECOMPUTATION (Q4-V)")
say("=" * 100)

# ---------------------------------------------------------------------------
# 1. index table
# ---------------------------------------------------------------------------
say("\n## 1. Index table q4_index_v2.csv (13 distances x 3 call types)")
maxd = {"F": 0.0, "P": 0.0, "E": 0.0, "F_low": 0.0, "F_high": 0.0, "E_low": 0.0, "E_high": 0.0}
for ct in CALLS:
    q = P_FUN[ct]["tab"]
    p = q.p_resp.to_numpy()
    plo = q.ci_low.to_numpy()
    phi = q.ci_high.to_numpy()
    fpt = f4(PRIMARY[ct], DIST)
    vals = np.array([f_curve(m, pp, DIST) for _, m, pp in CAND[ct]])
    flo, fhi = vals.min(0), vals.max(0)
    sub = idx[idx.call_type == ct].sort_values("distance_m")
    for key, mine in [("F", fpt), ("P", p), ("E", fpt * p), ("F_low", flo),
                      ("F_high", fhi), ("E_low", flo * plo), ("E_high", fhi * phi)]:
        maxd[key] = max(maxd[key], float(np.max(np.abs(sub[key].to_numpy() - mine))))
for k, v in maxd.items():
    say(f"[{'PASS' if v < 1e-9 else 'FAIL'}] index max|diff| {k}: {v:.3g}")
    if v >= 1e-9:
        WARN.append(f"index {k} max diff {v}")

# ---------------------------------------------------------------------------
# 2. E=0.5 effectiveness radii (PCHIP P, analytic F)
# ---------------------------------------------------------------------------
say("\n## 2. E=0.5 effectiveness radii on 5-200 m")
e_rad = {}
for ct in CALLS:
    g = lambda d, c=ct: f4(PRIMARY[c], d) * float(P_FUN[c]["pt"](np.clip(d, 5, 200)))
    r = root_largest(lambda d, c=ct: f4(PRIMARY[c], d) * P_FUN[c]["pt"](d) - 0.5)
    e_rad[ct] = r
    claim = float(rad[(rad.threshold == 0.5) & (rad.call_type == ct)].radius.iloc[0])
    check(f"E=0.5 radius {ct}", claim, r, unit=" m")
say("\nSensitivity of the point radius to P interpolation:")
for ct in CALLS:
    p = P_FUN[ct]["tab"]
    plin = lambda d, c=ct: np.interp(d, DIST, P_FUN[c]["tab"].p_resp.to_numpy())
    r_lin = root_largest(lambda d, c=ct: f4(PRIMARY[c], d) * plin(d) - 0.5)
    say(f"    {ct}: PCHIP {e_rad[ct]:.3f} m, linear-P {r_lin:.3f} m, delta {r_lin-e_rad[ct]:+.3f} m")

# ---------------------------------------------------------------------------
# 3. recognition radii and ranges from F candidates
# ---------------------------------------------------------------------------
say("\n## 3. F recognition radii on 4-256 m (analytic + candidate range)")
for t in (0.5, 0.6, 0.7):
    for ct in CALLS:
        p = PRIMARY[ct]
        got = p["d50"] + math.log((p["U"] - p["L"]) / (t - p["L"]) - 1.0) / p["k"]
        row = rec[(rec.threshold == t) & (rec.call_type == ct)].iloc[0]
        check(f"F={t} radius {ct}", row.radius, got, tol=1e-6, unit=" m")
        rr = [root_largest(lambda d, cc=(m, pp): f_curve(m, pp, d) - t, GRID_F)
              for _, m, pp in CAND[ct]]
        rr = [x for x in rr if np.isfinite(x)]
        check(f"F={t} range low {ct}", row.radius_low, min(rr), tol=0.05, unit=" m")
        check(f"F={t} range high {ct}", row.radius_high, max(rr), tol=0.05, unit=" m")

# ---------------------------------------------------------------------------
# 4. weight sensitivity: rebuild composites from raw correlations, refit WLS
# ---------------------------------------------------------------------------
say("\n## 4. Weight sensitivity (raw Data03-11 -> composite -> WLS fit)")
FAMS = ["spectrogram", "amplitude", "envelope"]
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
WS = {"equal": (np.array([1 / 3, 1 / 3, 1 / 3]), "fisher"),
      "q1_information": (np.array([0.416, 0.371, 0.213]), "fisher"),
      "entropy": (np.array([0.2948686227977216, 0.26704496107610437, 0.43808641612617405]), "geometric")}


def raw_arrays(ct):
    return [pd.read_csv(RAW / f).to_numpy(float) for f in FILES[ct]]


def composite(arrs, w, mode):
    stack = np.stack(arrs, axis=2)  # 300 x 7 x 3
    w = np.asarray(w, float)
    w = w / w.sum()
    finite = np.isfinite(stack)
    out = np.full(stack.shape[:2], np.nan)
    for i in range(stack.shape[0]):
        for j in range(stack.shape[1]):
            vals = stack[i, j, finite[i, j]]
            ww = w[finite[i, j]]
            if vals.size == 0:
                continue
            if mode == "fisher":
                z = np.arctanh(np.clip(vals, 1e-6, 1 - 1e-6))
                out[i, j] = np.tanh(np.average(z, weights=ww))
            else:
                out[i, j] = np.exp(np.average(np.log(np.clip(vals, 1e-9, None)), weights=ww))
    return out


def unpack(theta):
    low = 0.95 / (1 + np.exp(-theta[0]))
    frac = 1 / (1 + np.exp(-theta[1]))
    upper = low + (1 - low) * frac
    return low, upper, np.exp(theta[2]), 4 + np.exp(theta[3])


def predict(theta, d):
    L, U, k, d50 = unpack(np.asarray(theta, float))
    return L + (U - L) / (1 + np.exp(np.clip(k * (np.asarray(d, float) - d50), -50, 50)))


def pack(p):
    L = min(max(p["L"], 1e-9), 0.95 - 1e-9)
    U = min(p["U"], 1 - 1e-9)
    frac = min(max((U - L) / (1 - L), 1e-9), 1 - 1e-9)
    return np.array([math.log((L / 0.95) / (1 - L / 0.95)), math.log(frac / (1 - frac)),
                     math.log(p["k"]), math.log(p["d50"] - 4)])


def refit(d, y, w, start_params):
    starts = [pack(start_params)]
    rng = np.random.default_rng(20261130)
    base = pack(start_params)
    for _ in range(12):
        starts.append(base + rng.normal(scale=[0.5, 0.5, 0.4, 0.5], size=4))
    best = None
    wn = np.asarray(w, float)
    wn = wn / np.mean(wn)
    for st in starts:
        try:
            res = least_squares(lambda th: np.sqrt(wn) * (predict(th, d) - y), st,
                                bounds=([-30, -30, -20, -20], [30, 30, 20, 20]),
                                xtol=1e-14, ftol=1e-14, gtol=1e-14, max_nfev=20000)
        except Exception:  # noqa: BLE001
            continue
        sse = float(np.sum(wn * (predict(res.x, d) - y) ** 2))
        if best is None or sse < best[0]:
            best = (sse, res.x)
    return best


say("\n(4a) Equal-weight reconstruction vs shipped q2_composite_v2.csv")
comp_ref = pd.read_csv(Q2 / "q2_composite_v2.csv")
for ct in CALLS:
    arrs = raw_arrays(ct)
    mine = composite(arrs, *WS["equal"])
    ref = comp_ref[comp_ref.call_type == ct].pivot(index="rep_id", columns="distance_m",
                                                   values="fidelity").to_numpy()
    diff = float(np.nanmax(np.abs(mine - ref)))
    say(f"[{'PASS' if diff < 1e-12 else 'FAIL'}] equal composite {ct}: max|diff|={diff:.3g}")
    if diff >= 1e-12:
        WARN.append(f"equal composite {ct} diff {diff}")

say("\n(4b) Weighted-fit verification (SSE at reported params vs own multistart fit)")
fit_params = {}
for scheme, (w, mode) in WS.items():
    for ct in CALLS:
        arrs = raw_arrays(ct)
        comp = composite(arrs, w, mode)
        y = np.nanmean(comp, axis=0)
        cnt = np.sum(np.isfinite(comp), axis=0).astype(float)
        row = sens[(sens.weight_scheme == scheme) & (sens.radius_type == "E_effectiveness")
                   & (sens.call_type == ct)].iloc[0]
        rep = {"L": float(row.L), "U": float(row.U), "d50": float(row.d50_m), "k": float(row.k)}
        fit_params[(scheme, ct)] = rep
        wn = cnt / np.mean(cnt)
        sse_rep = float(np.sum(wn * (f4(rep, DIST7) - y) ** 2))
        sse_best, th = refit(DIST7, y, cnt, rep)
        say(f"    {scheme:14s} {ct:4s}: sse(reported)={sse_rep:.8f} sse(best own)={sse_best:.8f} "
            f"reported_filed={float(row.sse_weighted):.8f}")
        if abs(sse_rep - sse_best) > 2e-6:
            WARN.append(f"{scheme}/{ct}: reported params not at own-fit SSE ({sse_rep} vs {sse_best})")

say("\n(4c) Radii recomputed from reported scheme parameters")
for scheme in WS:
    for ct in CALLS:
        p = fit_params[(scheme, ct)]
        r_e = root_largest(lambda d: f4(p, d) * P_FUN[ct]["pt"](d) - 0.5)
        row = sens[(sens.weight_scheme == scheme) & (sens.radius_type == "E_effectiveness")
                   & (sens.call_type == ct)].iloc[0]
        check(f"{scheme} E=0.5 {ct}", row.radius, r_e, unit=" m")
        for t in (0.5, 0.6, 0.7):
            rr = root_largest(lambda d: f4(p, d) - t, GRID_F)
            rrow = sens[(sens.weight_scheme == scheme) & (sens.radius_type == "F_recognition")
                        & (sens.call_type == ct) & (np.isclose(sens.threshold, t))].iloc[0]
            check(f"{scheme} F={t} {ct}", rrow.radius, rr, unit=" m")
        e5 = float(f4(p, 5.0)) * float(P_FUN[ct]["pt"](5.0))
        e6 = root_largest(lambda d: f4(p, d) * P_FUN[ct]["pt"](d) - 0.6)
        say(f"    {scheme:14s} {ct:4s}: E(5)={e5:.6f} E=0.6 radius={e6 if np.isfinite(e6) else float('nan'):.4f} "
            f"(filed {row.e_0p6_radius})")

# ---------------------------------------------------------------------------
# 5. 20% decay
# ---------------------------------------------------------------------------
say("\n## 5. 20% correlation decay")
for ct in CALLS:
    e5 = 0.8 * float(f4(PRIMARY[ct], 5.0)) * float(P_FUN[ct]["pt"](5.0))
    row = scene[(scene.decay == 20) & (scene.call_type == ct)].iloc[0]
    check(f"20% E(5 m) {ct}", row.e_at_5m, e5, tol=1e-9)
    check(f"20% margin {ct}", row.margin_to_0p5, 0.5 - e5, tol=1e-9)
    pt = root_largest(lambda d: 0.8 * f4(PRIMARY[ct], d) * P_FUN[ct]["pt"](d) - 0.5)
    say(f"    {ct}: point 20%-decay radius = {pt} (expected NaN/not crossed); "
        f"max 0.8E on support = {0.8*float(np.max(f4(PRIMARY[ct], GRID)*P_FUN[ct]['pt'](GRID))):.6f}")
    p_hi = root_largest(lambda d: 0.8 * f4(PRIMARY[ct], d) * P_FUN[ct]["hi"](d) - 0.5)
    check(f"20% P-upper radius {ct}", row.radius_p_high, p_hi, unit=" m")
    fhi_grid = np.array([f_curve(m, pp, GRID) for _, m, pp in CAND[ct]]).max(0)
    fhi = lambda d: np.interp(d, GRID, fhi_grid)
    up = root_largest(lambda d: 0.8 * fhi(d) * P_FUN[ct]["hi"](d) - 0.5)
    check(f"20% joint F/P-upper radius {ct}", row.high, up, unit=" m")

say("\n## 5b. All decay levels for E=0.5 (point / P-upper / F-P-upper)")
for dec in (0, 5, 10, 20):
    k = 1 - dec / 100
    for ct in CALLS:
        p = root_largest(lambda d: k * f4(PRIMARY[ct], d) * P_FUN[ct]["pt"](d) - 0.5)
        row = scene[(scene.decay == dec) & (scene.call_type == ct)].iloc[0]
        # compare only if both finite/NaN consistently
        same = (np.isnan(p) and not np.isfinite(row.radius)) or (np.isfinite(p) and abs(p - row.radius) < 5e-3)
        if not same:
            WARN.append(f"scen_e {dec}% {ct}: {p} vs {row.radius}")
        say(f"    {dec:2d}% {ct:4s}: point={p if np.isfinite(p) else 'NC'} filed={row.radius}")

# E=0.6/0.7 point reachability
say("\n## 5c. E=0.6/0.7 supplementary reachability (5-200 m point)")
for t in (0.6, 0.7):
    for ct in CALLS:
        e_max = float(np.max(f4(PRIMARY[ct], GRID) * P_FUN[ct]["pt"](GRID)))
        e5 = float(f4(PRIMARY[ct], 5.0) * P_FUN[ct]["pt"](5.0))
        r = root_largest(lambda d: f4(PRIMARY[ct], d) * P_FUN[ct]["pt"](d) - t)
        row = rad[(rad.threshold == t) & (rad.call_type == ct)].iloc[0]
        say(f"    E={t} {ct:4s}: max={e_max:.6f} E(5)={e5:.6f} radius={r if np.isfinite(r) else 'NC'} "
            f"filed={row.radius} status={row.status}")

# ---------------------------------------------------------------------------
# 6. responders at d*
# ---------------------------------------------------------------------------
say("\n## 6. Responders at d* (N=8)")
for ct in CALLS:
    d = e_rad[ct]
    p = float(P_FUN[ct]["pt"](d))
    sub = resp[(resp.at_d_star) & (resp.call_type == ct) & (resp.N == 8)]
    r1 = sub[(sub.q_basis == "scenario") & (np.isclose(sub.q, 1.0))].iloc[0]
    r03 = sub[(sub.q_basis == "scenario") & (np.isclose(sub.q, 0.3))].iloc[0]
    ri = sub[sub.q_basis == "independent_bird"].iloc[0]
    check(f"P(d*) {ct}", r1.P, p, tol=1e-8)
    check(f"N*P {ct}", r1.expected, 8 * p, tol=1e-6)
    check(f"N*0.3*P {ct}", r03.expected, 8 * 0.3 * p, tol=1e-6)
    qi = 1 - (1 - p) ** (1 / 8)
    check(f"q_ind {ct}", ri.q, qi, tol=1e-9)
    check(f"N*q_ind {ct}", ri.expected, 8 * qi, tol=1e-6)

# ---------------------------------------------------------------------------
# 7. F threshold x decay scenarios (point + candidate range)
# ---------------------------------------------------------------------------
say("\n## 7. F threshold x decay scenarios (q4_scen_v2.csv)")
bad = 0
for _, row in scen.iterrows():
    t, dec, ct = float(row.threshold), int(row.decay), row.call_type
    k = 1 - dec / 100
    r = root_largest(lambda d: k * f4(PRIMARY[ct], d) - t, GRID_F)
    rr = [root_largest(lambda d, cc=(m, pp): k * f_curve(m, pp, d) - t, GRID_F)
          for _, m, pp in CAND[ct]]
    rr = [x for x in rr if np.isfinite(x)]
    okr = (np.isnan(r) and not np.isfinite(row.radius)) or (np.isfinite(r) and abs(r - row.radius) < 5e-3)
    oklo = (not rr and np.isnan(row.low)) or (rr and abs(min(rr) - row.low) < 0.05)
    okhi = (not rr and np.isnan(row.high)) or (rr and abs(max(rr) - row.high) < 0.05)
    if not (okr and oklo and okhi):
        bad += 1
        WARN.append(f"scen {ct} t={t} dec={dec}: point {r} vs {row.radius}; range "
                    f"{min(rr) if rr else None}-{max(rr) if rr else None} vs {row.low}-{row.high}")
    say(f"    {ct:4s} F={t} dec={dec:2d}%: point={r if np.isfinite(r) else 'NC'} "
        f"range={min(rr) if rr else float('nan'):.1f}-{max(rr) if rr else float('nan'):.1f} "
        f"filed={row.radius if np.isfinite(row.radius) else 'NC'} "
        f"({row.low}-{row.high}) {'OK' if okr and oklo and okhi else 'MISMATCH'}")
say(f"    scenario cells with mismatch: {bad}/36")

# ---------------------------------------------------------------------------
# 8. Data02 claims
# ---------------------------------------------------------------------------
say("\n## 8. Data02 raw-count checks")
d02 = pd.read_csv(RAW / "Data02_AfricanPenguins_playbacks_data.csv")
calls = d02[d02.Type.astype(str).str.lower() == "call"]
say(f"    rows={len(d02)}, call rows={len(calls)}, controls={len(d02)-len(calls)}")
say(f"    call trials by type: {calls.CallType.value_counts().to_dict()}")
say(f"    Npenguins median={d02.Npenguins.median()} q1={d02.Npenguins.quantile(.25)} "
    f"q3={d02.Npenguins.quantile(.75)} min={d02.Npenguins.min()} max={d02.Npenguins.max()}")
for dd in (150, 200):
    s = calls[calls.Distance == dd]
    say(f"    {dd} m: n={len(s)}, any={int(s.ResponseYesNo.sum())}, heads={int(s.HeadsUpYesNo.sum())}, "
        f"by type any={s.groupby('CallType').ResponseYesNo.agg(['sum','count']).to_dict('index')}, "
        f"heads={s.groupby('CallType').HeadsUpYesNo.agg(['sum','count']).to_dict('index')}")
say("    any-response by context among call rows: "
    + str(calls.groupby("Context").ResponseYesNo.agg(["sum", "count"]).to_dict("index")))
vr_cols = [c for c in d02.columns if c.startswith("VR")]
nvr = d02[vr_cols].notna().sum(axis=1)
excess = calls[nvr.loc[calls.index] > calls.Npenguins]
say(f"    call rows with #VR entries > Npenguins: {len(excess)}/{len(calls)}")
say(f"    unique dates: {d02.Date.nunique()} ({d02.Date.min()}..{d02.Date.max()})")

# exact binomial upper bound for 0/139
from scipy.stats import beta
ub = float(beta.ppf(0.975, 1, 139))
say(f"    exact 95% upper bound for 0/139 = {ub:.6f} (2.62% claimed)")

# Q3 rate table cross-check
rate = pd.read_csv(Q3 / "q3_rate_v2.csv")
say("\n## 8b. q3_rate_v2.csv rows used by Q4")
for _, r in rate.iterrows():
    say(f"    {r.behavior:9s}: call {int(r.n_call_yes)}/{int(r.n_call)}={r.call_rate:.4f}, "
        f"control {int(r.n_control_yes)}/{int(r.n_control)}={r.control_rate:.4f}, "
        f"diff={r['diff']:.4f}, p={r.p_mcnemar:.3g}")

# ---------------------------------------------------------------------------
# 9. secondary: r -> 0.8r recomputation claim (21.0-21.5%)
# ---------------------------------------------------------------------------
say("\n## 9. F decline under r -> 0.8 r (Fisher composite)")
for ct in CALLS:
    arrs = raw_arrays(ct)
    comp0 = composite(arrs, WS["equal"][0], "fisher")
    arrs8 = [0.8 * a for a in arrs]
    comp8 = composite(arrs8, WS["equal"][0], "fisher")
    ratio = comp8 / comp0
    rowwise = float(np.nanmean(ratio))
    y0 = np.nanmean(comp0, axis=0)
    y8 = np.nanmean(comp8, axis=0)
    dec = (1 - y8 / y0) * 100
    say(f"    {ct:4s}: rowwise mean decline={100*(1-rowwise):.2f}% ; "
        f"ratio-of-means decline by distance = " + ", ".join(f"{x:.2f}%" for x in dec))

# ---------------------------------------------------------------------------
# 10. context-specific E=0.5 radii (P4.1 "context" check; Q4 uses context="all")
# ---------------------------------------------------------------------------
say("\n## 10. Context-specific E=0.5 radii from Q3 v2 context rows (P4.1 context check)")
for ct in CALLS:
    say(f"    {ct}:")
    for ctx in ("after", "commuting", "searching", "all"):
        s = q3[(q3.call_type == ct) & (q3.context == ctx)].sort_values("distance_m")
        pc = PchipInterpolator(s.distance_m.to_numpy(), s.p_resp.to_numpy())
        r = root_largest(lambda d: f4(PRIMARY[ct], d) * pc(d) - 0.5)
        e5 = float(f4(PRIMARY[ct], 5.0) * pc(5.0))
        say(f"      context={ctx:9s}: P(5)={float(pc(5.0)):.4f} E(5)={e5:.4f} "
            f"E=0.5 radius={r:.2f} m" if np.isfinite(r) else
            f"      context={ctx:9s}: P(5)={float(pc(5.0)):.4f} E(5)={e5:.4f} E=0.5 radius=NC")

# ---------------------------------------------------------------------------
# 11. old 7-node PCHIP audit reproduction (old Q2 fit + old Q3 P)
# ---------------------------------------------------------------------------
say("\n## 11. Old 7-node PCHIP artifacts (audit values)")
OLD = ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
q2old = pd.read_csv(OLD / "q2_fit.csv")
q3old = pd.read_csv(OLD / "q3_presp.csv")
q3old = q3old[q3old.context == "all"]
for ct in CALLS:
    r = q2old[q2old.call_type == ct].iloc[0]
    s = q3old[q3old.call_type == ct].sort_values("distance_m")
    p_old = {"L": float(r.L), "U": float(r.U), "d50": float(r.d50), "k": float(r.k)}
    for fac, label in ((1.0, "P-upper E=0.5"), (0.8, "0.8*P-upper E=0.5")):
        e = fac * f4(p_old, s.distance_m.to_numpy()) * s.ci_high.to_numpy()
        pch = PchipInterpolator(s.distance_m.to_numpy(), e)
        r_old = root_largest(lambda d, pp=pch: pp(d) - 0.5, GRID_F)
        say(f"    {ct:4s} {label:18s}: {r_old:.4f} m")

# ---------------------------------------------------------------------------
# 12. files
# ---------------------------------------------------------------------------
say("\n## 12. Deliverable file presence")
for f in ["q4_work/q4_final/tex/main_q4.pdf", "q4_work/q4_final/figures/F_index_v2.pdf",
          "q4_work/q4_final/figures/F_radius_v2.pdf", "q4_work/q4_final/figures/F_scen_v2.pdf",
          "q4_work/q4_final/figures/F_scen_e_v2.pdf"]:
    p = ROOT / f
    say(f"    [{'PASS' if p.exists() else 'FAIL'}] {f}: {p.stat().st_size if p.exists() else 'MISSING'} bytes")

say("\n" + "=" * 100)
say(f"WARNINGS ({len(WARN)})")
for w in WARN:
    say("  - " + w)
say("=" * 100)

OUT.write_text("\n".join(LINES), encoding="utf-8")
print(f"\nwrote {OUT}")
