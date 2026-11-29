"""Global fixed-k weighted LS profile with constraint handling.

Model: F(d) = L + (U-L)*s, s = 1/(1+exp(k*(d-d50))), 0 <= L <= U <= 1.
For fixed k and d50 the model is linear in L and U. We scan d50 finely and
solve weighted LS analytically; if the unconstrained solution violates the
box/ordering constraints we evaluate the boundary faces U=1 and L=0, which
are the only active constraints possible here (U>=L follows if U=1 or L=0 and
the other coefficient is in [0,1]; interior solutions are checked directly).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import acoustic_independent as A

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
OUT = REPO / "q2_work" / "verify" / "q2v"
comp = A.build_composite()


def fixed_k_global(ct, k):
    y, n = A.summary_arrays(comp[ct]["fid"])
    w = n / n.mean()
    d = A.DIST
    # two-part d50 grid: broad log grid + very fine grid around 4-300 m
    d50 = np.concatenate([
        np.geomspace(4.005, 1000.0, 2500),
        np.linspace(4.005, 320.0, 16000),
    ])
    d50 = np.unique(d50)
    S = 1.0 / (1.0 + np.exp(np.clip(k * (d[:, None] - d50[None, :]), -60, 60)))
    X1 = 1.0 - S
    X2 = S
    wc = w[:, None]
    A11 = np.sum(wc * X1 * X1, axis=0)
    A12 = np.sum(wc * X1 * X2, axis=0)
    A22 = np.sum(wc * X2 * X2, axis=0)
    b1 = np.sum(wc * X1 * y[:, None], axis=0)
    b2 = np.sum(wc * X2 * y[:, None], axis=0)
    det = A11 * A22 - A12 * A12
    L = (b1 * A22 - b2 * A12) / det
    U = (A11 * b2 - A12 * b1) / det
    yy = float(np.sum(w * y * y))
    sse_u = yy - L * b1 - U * b2
    valid_u = np.isfinite(sse_u) & (L >= -1e-10) & (U <= 1 + 1e-10) & (U >= L - 1e-10) & (det > 1e-14)
    sse_u = np.where(valid_u, sse_u, np.inf)

    # face U=1: y - s = L*(1-s), L in [0,1]
    numL = np.sum(wc * X1 * (y[:, None] - X2), axis=0)
    denL = np.sum(wc * X1 * X1, axis=0)
    Lface = np.clip(numL / np.maximum(denL, 1e-14), 0, 1)
    sse_U1 = np.sum(wc * (y[:, None] - (Lface[None, :] * X1 + X2)) ** 2, axis=0)
    # face L=0: y = U*s, U in [0,1]
    numU = np.sum(wc * X2 * y[:, None], axis=0)
    denU = np.sum(wc * X2 * X2, axis=0)
    Uface = np.clip(numU / np.maximum(denU, 1e-14), 0, 1)
    sse_L0 = np.sum(wc * (y[:, None] - Uface[None, :] * X2) ** 2, axis=0)

    best = None
    for sse_arr, kind in ((sse_u, "interior"), (sse_U1, "U1"), (sse_L0, "L0")):
        j = int(np.argmin(sse_arr))
        if not np.isfinite(sse_arr[j]):
            continue
        if best is None or sse_arr[j] < best[0]:
            if kind == "interior":
                cand = (float(sse_arr[j]), float(d50[j]), float(L[j]), float(U[j]), kind)
            elif kind == "U1":
                cand = (float(sse_arr[j]), float(d50[j]), float(Lface[j]), 1.0, kind)
            else:
                cand = (float(sse_arr[j]), float(d50[j]), 0.0, float(Uface[j]), kind)
            best = cand

    # local refinement over d50 on the best face, using the same closed form
    kind = best[4]

    def obj(logd):
        d50v = math.exp(logd)
        s = 1.0 / (1.0 + np.exp(np.clip(k * (d - d50v), -60, 60)))
        x1, x2 = 1 - s, s
        if kind == "interior":
            a11 = np.sum(w * x1 * x1); a12 = np.sum(w * x1 * x2); a22 = np.sum(w * x2 * x2)
            q1 = np.sum(w * x1 * y); q2 = np.sum(w * x2 * y)
            dt = a11 * a22 - a12 * a12
            l = (q1 * a22 - q2 * a12) / dt
            u = (a11 * q2 - a12 * q1) / dt
            if not (l >= -1e-10 and u <= 1 + 1e-10 and u >= l - 1e-10):
                return 1e6
            return float(yy - l * q1 - u * q2)
        if kind == "U1":
            num = np.sum(w * x1 * (y - x2)); den = np.sum(w * x1 * x1)
            l = float(np.clip(num / den, 0, 1))
            return float(np.sum(w * (y - (l * x1 + x2)) ** 2))
        num = np.sum(w * x2 * y); den = np.sum(w * x2 * x2)
        u = float(np.clip(num / den, 0, 1))
        return float(np.sum(w * (y - u * x2) ** 2))

    lo = math.log(max(4.006, best[1] / 1.6))
    hi = math.log(min(1000.0, best[1] * 1.6))
    r = minimize_scalar(obj, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12})
    if r.fun < best[0]:
        d50v = math.exp(r.x)
        s = 1.0 / (1.0 + np.exp(np.clip(k * (d - d50v), -60, 60)))
        x1, x2 = 1 - s, s
        if kind == "interior":
            a11 = np.sum(w * x1 * x1); a12 = np.sum(w * x1 * x2); a22 = np.sum(w * x2 * x2)
            q1 = np.sum(w * x1 * y); q2 = np.sum(w * x2 * y)
            dt = a11 * a22 - a12 * a12
            l = (q1 * a22 - q2 * a12) / dt
            u = (a11 * q2 - a12 * q1) / dt
        elif kind == "U1":
            num = np.sum(w * x1 * (y - x2)); den = np.sum(w * x1 * x1)
            l = float(np.clip(num / den, 0, 1)); u = 1.0
        else:
            num = np.sum(w * x2 * y); den = np.sum(w * x2 * x2)
            l = 0.0; u = float(np.clip(num / den, 0, 1))
        best = (float(r.fun), d50v, float(l), float(u), kind)
    return {"k": float(k), "sse": best[0], "d50": best[1], "L": best[2], "U": best[3], "face": best[4]}


def crossing_from(r, t):
    L, U, k, d50 = r["L"], r["U"], r["k"], r["d50"]
    if t >= U:
        return None
    if t <= L:
        return None
    return d50 + math.log((U - t) / (t - L)) / k


crit = {"flat": 0.011304655866871809, "mod": 0.023766007043359967, "tv": 0.031444228410896356}
res = {}

# Reported boundary tests + the v2 discontinuity
tests = {
    "flat": [0.0144865, 0.0153296, 0.0162218878322063, 0.0224323124297305, 0.0449109606429925, 0.047525, 0.0502911],
    "mod": [0.00734731, 0.0082274912111942, 0.0278297695212171, 2.0, 4.148700895706621,
            4.39017, 5.1365, 8.0, 12.0, 20.0, 30.0, 40.0, 50.0],
    "tv": [0.00553708, 0.00620040332901, 0.4402793371867229, 4.1487, 8.0, 20.0, 50.0],
}
for ct, ks in tests.items():
    res[ct] = []
    for k in ks:
        r = fixed_k_global(ct, k)
        r["inside_criterion_recomputed"] = bool(r["sse"] <= crit[ct])
        r["t50"] = crossing_from(r, 0.5)
        res[ct].append(r)
        print(ct, "k=%.6g sse=%.7g inside=%s face=%s d50=%.4f L=%.4f U=%.4f t50=%s"
              % (r["k"], r["sse"], r["inside_criterion_recomputed"], r["face"],
                 r["d50"], r["L"], r["U"], None if r["t50"] is None else round(r["t50"], 3)))

# boundary crossing search
bound = {}
for ct, klo, khi in (("flat", 0.005, 0.07), ("mod", 0.003, 50.0), ("tv", 0.003, 50.0)):
    kg = np.geomspace(klo, khi, 260)
    rows = []
    for k in kg:
        r = fixed_k_global(ct, float(k))
        rows.append(r)
    df = pd.DataFrame(rows)
    df["inside"] = df["sse"] <= crit[ct]
    inside = df[df["inside"]]
    # contiguous inside region around the point estimate
    point_k = {"flat": 0.0224323124297305, "mod": 0.0278297695212171, "tv": 0.4402793371867229}[ct]
    idx_point = int(np.argmin(np.abs(df["k"] - point_k)))
    lo = idx_point
    while lo - 1 >= 0 and df["inside"].iloc[lo - 1]:
        lo -= 1
    hi = idx_point
    while hi + 1 < len(df) and df["inside"].iloc[hi + 1]:
        hi += 1
    bound[ct] = {
        "k_low_scan": float(df["k"].iloc[lo]),
        "k_high_scan": float(df["k"].iloc[hi]),
        "k_high_unbounded": bool(hi == len(df) - 1),
        "next_outside_low": float(df["k"].iloc[lo - 1]) if lo > 0 else None,
        "next_outside_high": float(df["k"].iloc[hi + 1]) if hi < len(df) - 1 else None,
        "sse_low_edge": float(df["sse"].iloc[lo]),
        "sse_high_edge": float(df["sse"].iloc[hi]),
        "n_grid": len(df),
    }
    print("\nBOUNDARY", ct, bound[ct])

# t50 range across the true inside k range for each call
ranges = {}
for ct, ks in (("flat", [bound["flat"]["k_low_scan"], bound["flat"]["k_high_scan"]]),
               ("mod", [bound["mod"]["k_low_scan"], bound["mod"]["k_high_scan"]]),
               ("tv", [bound["tv"]["k_low_scan"], bound["tv"]["k_high_scan"]])):
    vals = []
    for k in ks:
        r = fixed_k_global(ct, k)
        vals.append({"k": k, "sse": r["sse"], "t50": crossing_from(r, 0.5),
                     "t60": crossing_from(r, 0.6), "t70": crossing_from(r, 0.7)})
    ranges[ct] = vals
    print("RANGE", ct, vals)

with open(OUT / "profile_global2.json", "w", encoding="utf-8") as f:
    json.dump({"tests": res, "boundary": bound, "range": ranges, "criterion": crit}, f, indent=2, default=float)
