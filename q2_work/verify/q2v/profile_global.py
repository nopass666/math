"""Global fixed-k weighted least-squares profile.

For fixed k and d50 the logistic4 is linear in (L, U):
    F(d) = L*(1-s) + U*s,  s = 1/(1+exp(k*(d-d50)))
so we can scan d50 on a grid, solve the 2-parameter weighted LS analytically,
and take the global best. This avoids the local-minimum branch failure that
affects the v2 profile at high k.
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


def fixed_k_global(ct, k, nd=4000):
    y, n = A.summary_arrays(comp[ct]["fid"])
    w = n / n.mean()
    d = A.DIST
    # d50 grid: log-spaced from 4.01 to 3000
    d50 = np.geomspace(4.01, 3000.0, nd)
    S = 1.0 / (1.0 + np.exp(np.clip(k * (d[:, None] - d50[None, :]), -60, 60)))  # 7 x nd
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
    yy = np.sum(w * y * y)
    sse = yy - L * b1 - U * b2
    ok = (det > 1e-14) & np.isfinite(sse) & (L >= -1e-9) & (U <= 1 + 1e-9) & (U >= L - 1e-9)
    sse = np.where(ok, sse, np.inf)
    j = int(np.argmin(sse))
    best = (float(sse[j]), float(d50[j]), float(L[j]), float(U[j]))

    # local refinement on d50
    def obj(logd):
        d50v = math.exp(logd)
        s = 1.0 / (1.0 + np.exp(np.clip(k * (d - d50v), -60, 60)))
        x1 = 1 - s
        x2 = s
        a11 = np.sum(w * x1 * x1)
        a12 = np.sum(w * x1 * x2)
        a22 = np.sum(w * x2 * x2)
        q1 = np.sum(w * x1 * y)
        q2 = np.sum(w * x2 * y)
        dt = a11 * a22 - a12 * a12
        l = (q1 * a22 - q2 * a12) / dt
        u = (a11 * q2 - a12 * q1) / dt
        if not (l >= -1e-9 and u <= 1 + 1e-9 and u >= l - 1e-9):
            return 1e6
        return float(yy - l * q1 - u * q2)

    lo = math.log(max(4.005, best[1] / 2.2))
    hi = math.log(best[1] * 2.2)
    r = minimize_scalar(obj, bounds=(lo, hi), method="bounded",
                        options={"xatol": 1e-10})
    cand = (float(r.fun), float(math.exp(r.x)))
    if cand[0] < best[0]:
        # recover L,U at refined d50
        d50v = cand[1]
        s = 1.0 / (1.0 + np.exp(np.clip(k * (d - d50v), -60, 60)))
        x1, x2 = 1 - s, s
        a11 = np.sum(w * x1 * x1); a12 = np.sum(w * x1 * x2); a22 = np.sum(w * x2 * x2)
        q1 = np.sum(w * x1 * y); q2 = np.sum(w * x2 * y)
        dt = a11 * a22 - a12 * a12
        best = (cand[0], d50v, float((q1 * a22 - q2 * a12) / dt), float((a11 * q2 - a12 * q1) / dt))
    return {"k": float(k), "sse": best[0], "d50": best[1], "L": best[2], "U": best[3]}


def crossing_from(L, U, k, d50, t):
    if t >= U:
        return float("nan"), "above_acoustic_ceiling"
    if t <= L:
        return float("nan"), "below_acoustic_floor"
    return d50 + math.log((U - t) / (t - L)) / k, "interior"


res = {}
crit = {"flat": 0.011304655866871809, "mod": 0.023766007043359967, "tv": 0.031444228410896356}
smin = {"flat": 0.002568087921619573, "mod": 0.0054289838388207915, "tv": 0.007185609783113376}

# Check the reported boundaries and the discontinuity point
tests = {
    "flat": [0.0153296, 0.0162218878322063, 0.0224323124297305, 0.0449109606429925, 0.047525],
    "mod": [0.00734731, 0.0082274912111942, 0.0278297695212171, 2.0, 3.70487, 4.148700895706621,
            4.39017, 4.6457, 8.0, 20.0, 50.0],
    "tv": [0.00585936, 0.00620040332901, 0.4402793371867229, 4.1487, 8.0, 20.0, 50.0],
}
for ct, ks in tests.items():
    res[ct] = []
    for k in ks:
        r = fixed_k_global(ct, k)
        r["inside_criterion_recomputed"] = bool(r["sse"] <= crit[ct])
        c = crossing_from(r["L"], r["U"], r["k"], r["d50"], 0.5)
        r["t50"] = c[0] if c[1] == "interior" else None
        res[ct].append(r)
        print(ct, {kk: (round(v, 8) if isinstance(v, float) else v) for kk, v in r.items()})

# Full profile scan for mod and tv: find max k with global SSE <= criterion
scan = {}
kgrid = np.geomspace(0.002, 50.0, 90)
for ct in ("mod", "tv"):
    rows = []
    for k in kgrid:
        r = fixed_k_global(ct, float(k), nd=1500)
        rows.append(r)
    df = pd.DataFrame(rows)
    df["inside"] = df["sse"] <= crit[ct]
    inside = df[df["inside"]]
    outside_above = df[(~df["inside"]) & (df["k"] > inside["k"].max())] if len(inside) else df
    scan[ct] = {
        "k_min_inside": float(inside["k"].min()) if len(inside) else None,
        "k_max_inside": float(inside["k"].max()) if len(inside) else None,
        "first_k_outside_above": float(outside_above["k"].min()) if len(outside_above) else None,
        "max_sse_at_high_k": float(df["sse"].iloc[-1]),
        "sse_at_k50": float(df["sse"].iloc[-1]),
        "grid": df[["k", "sse", "d50", "L", "U", "inside"]].to_dict("records"),
    }
    print("\nSCAN", ct, "inside k range", scan[ct]["k_min_inside"], scan[ct]["k_max_inside"],
          "first outside above", scan[ct]["first_k_outside_above"],
          "sse at k=50", scan[ct]["sse_at_k50"])

with open(OUT / "profile_global.json", "w", encoding="utf-8") as f:
    json.dump({"tests": res, "scan": scan, "criterion": crit}, f, indent=2, default=float)
