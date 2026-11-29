"""Diagnostic: reproduce the v2 tv acoustic bootstrap draws and compare
my independent focused estimator on the same resampled means."""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
sys.path.insert(0, str(REPO / "q2_work" / "model_v2"))
sys.path.insert(0, str(REPO / "q2_work" / "verify" / "q2v"))
import q2_v2_common as common
import acoustic_independent as A

comp = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_composite_v2.csv")
ct = "tv"
subset = comp[comp.call_type == ct]
pivot = subset.pivot(index="rep_id", columns="distance_m", values="fidelity").reindex(columns=common.DISTANCES)
values_all = pivot.to_numpy(float)
theta0 = common.logistic4_theta(common.COMMITTED_PARAMETERS[ct])
# use the actual v2 point theta (same as my fit)
p = A.params_from_theta(A.theta_from_params(0.2792297201057484, 0.7672041675191246, 0.4402793371867229, 131.3359949780732))
theta0 = common.logistic4_theta(p)

boot = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_bootstrap_weighted_fit.csv")
v2rows = boot[(boot.call_type == ct)].sort_values(["threshold", "draw_id"])

rng = np.random.default_rng(73000 + 2)
rows = []
for draw_id in range(2000):
    sampled = rng.integers(0, 300, 300)
    values = values_all[sampled]
    counts = np.sum(np.isfinite(values), axis=0).astype(float)
    means = np.full(values.shape[1], np.nan)
    for j in range(values.shape[1]):
        col = values[:, j]
        col = col[np.isfinite(col)]
        if col.size:
            means[j] = float(col.mean())
    valid = counts > 0
    th, sse = common.fit_logistic4_focused(common.DISTANCES[valid], means[valid], counts[valid], theta0)
    pp = common.logistic4_params(th)
    # my estimator
    th_m, sse_m = A.focused_fit(common.DISTANCES[valid], means[valid], counts[valid], theta0)
    pm = A.params_from_theta(th_m)
    rec = {"draw_id": draw_id, "mean128": means[5],
           "v2_k": pp["k"], "v2_d50": pp["d50"], "v2_L": pp["L"], "v2_U": pp["U"], "v2_sse": sse,
           "my_k": pm["k"], "my_d50": pm["d50"], "my_L": pm["L"], "my_U": pm["U"], "my_sse": sse_m}
    for t in (0.5, 0.6, 0.7):
        dv, sv = common.logistic4_crossing(pp, t)
        dm, sm = A.crossing(pm, t)
        rec[f"v2_d{t}"] = dv if sv == "interior" else np.nan
        rec[f"my_d{t}"] = dm if sm == "interior" else np.nan
    rows.append(rec)
diag = pd.DataFrame(rows)
diag.to_csv(REPO / "q2_work" / "verify" / "q2v" / "bootstrap_diag.csv", index=False)

# compare to v2 CSV draw-level distances
for t in (0.5, 0.6, 0.7):
    v2csv = boot[(boot.call_type == ct) & np.isclose(boot.threshold, t)].sort_values("draw_id")["distance_raw_m"].to_numpy(float)
    dv = diag[f"v2_d{t}"].to_numpy(float)
    print(f"threshold {t}: v2 code vs v2 CSV max|d| = {np.nanmax(np.abs(dv - v2csv)):.3e}; "
          f"v2 sd={np.nanstd(dv, ddof=1):.6f}; my sd={np.nanstd(diag[f'my_d{t}'].to_numpy(float), ddof=1):.6f}")
    print("   v2 q", np.nanquantile(dv, [0.025, 0.5, 0.975]).round(4),
          " my q", np.nanquantile(diag[f"my_d{t}"].to_numpy(float), [0.025, 0.5, 0.975]).round(4))

for c in ["k", "d50", "L", "U", "sse"]:
    a = diag[f"v2_{c}"]; b = diag[f"my_{c}"]
    print(c, "v2 sd", f"{a.std(ddof=1):.6g}", "my sd", f"{b.std(ddof=1):.6g}",
          "corr", f"{np.corrcoef(a, b)[0,1]:.4f}",
          "v2 range", f"[{a.min():.6g},{a.max():.6g}]", "my range", f"[{b.min():.6g},{b.max():.6g}]")
print("\nfirst 5 draws:")
print(diag.head().to_string(index=False))
