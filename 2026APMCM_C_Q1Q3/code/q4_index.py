"""Q4.1 communication-effectiveness index: E(d) = F(d) * P(d).

F(d) comes from the four-parameter logistic reconstructed from the Q2 report
(q2_fit.csv). P(d) comes from q3_presp.csv (channel C). The index is the product
because a signal must be both recognisable and acted upon.

Outputs
-------
out/tables/q4_index.csv       call_type, distance_m, fidelity, p_resp, index
out/tables/q4_radius.csv      call_type, threshold, radius_m, method
out/tables/q4_responders.csv  call_type, distance_m, expected_responders
out/tables/q4_scen.csv        threshold, decay_pct, call_type, radius_m
out/figures/F8.pdf            E(d) curves with the 0.5 threshold
"""

from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "out", "tables")
F = os.path.join(ROOT, "out", "figures")

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42

COLORS = {"flat": "#1f77b4", "mod": "#ff7f0e", "tv": "#2ca02c"}
LABEL = {"flat": "flat", "mod": "modulated", "tv": "two-voice"}
RADIUS_THRESHOLD = 0.5
GROUP_SIZE = 8.0


def fidelity(d, L, U, d50, k):
    """Four-parameter logistic: near-field plateau U, far-field floor L."""
    return L + (U - L) / (1.0 + np.exp(k * (d - d50)))


fit = pd.read_csv(os.path.join(T, "q2_fit.csv"))
presp = pd.read_csv(os.path.join(T, "q3_presp.csv"))
presp = presp[presp["context"] == "all"].copy()

rows = []
for _, r in fit.iterrows():
    sub = presp[presp["call_type"] == r.call_type].sort_values("distance_m")
    for _, s in sub.iterrows():
        fid = float(fidelity(s["distance_m"], r.L, r.U, r.d50, r.k))
        p = float(s["p_resp"])
        rows.append({"call_type": r.call_type, "distance_m": float(s["distance_m"]),
                     "fidelity": round(fid, 4), "p_resp": round(p, 4),
                     "index": round(fid * p, 4)})

idx = pd.DataFrame(rows)
idx.to_csv(os.path.join(T, "q4_index.csv"), index=False)

# --- effective radius: solve E(d) = 0.5 on a monotone interpolation ---------
radius_rows = []
for _, r in fit.iterrows():
    sub = idx[idx["call_type"] == r.call_type].sort_values("distance_m")
    d = sub["distance_m"].to_numpy(float)
    e = sub["index"].to_numpy(float)
    interp = PchipInterpolator(d, e, extrapolate=False)
    root = float("nan")
    if e[0] > RADIUS_THRESHOLD > e[-1]:
        root = brentq(lambda x: interp(x) - RADIUS_THRESHOLD, d[0], d[-1])
    radius_rows.append({"call_type": r.call_type, "threshold": RADIUS_THRESHOLD,
                        "radius_m": round(root, 1) if root == root else "not_crossed",
                        "method": "pchip_interp_brentq"})
radius = pd.DataFrame(radius_rows)
radius.to_csv(os.path.join(T, "q4_radius.csv"), index=False)

# --- expected responders at the median group size ---------------------------
resp_rows = []
for _, r in idx.iterrows():
    resp_rows.append({"call_type": r.call_type, "distance_m": r.distance_m,
                      "expected_responders": round(GROUP_SIZE * r.p_resp, 2),
                      "group_size_assumed": GROUP_SIZE})
pd.DataFrame(resp_rows).to_csv(os.path.join(T, "q4_responders.csv"), index=False)

# --- scenarios: threshold x correlation decay -------------------------------
scen_rows = []
for decay in (0, 5, 10, 20):
    scale = 1.0 - decay / 100.0
    for _, r in fit.iterrows():
        for thr in (0.5, 0.6, 0.7):
            sub = idx[idx["call_type"] == r.call_type].sort_values("distance_m")
            d = sub["distance_m"].to_numpy(float)
            e = sub["fidelity"].to_numpy(float) * scale * sub["p_resp"].to_numpy(float)
            interp = PchipInterpolator(d, e, extrapolate=False)
            root = float("nan")
            if e[0] > thr > e[-1]:
                root = brentq(lambda x: interp(x) - thr, d[0], d[-1])
            scen_rows.append({"threshold": thr, "decay_pct": decay,
                              "call_type": r.call_type,
                              "radius_m": round(root, 1) if root == root else "not_crossed"})
pd.DataFrame(scen_rows).to_csv(os.path.join(T, "q4_scen.csv"), index=False)

# --- figure -----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 5))
for ct in ("flat", "mod", "tv"):
    sub = idx[idx["call_type"] == ct].sort_values("distance_m")
    ax.plot(sub["distance_m"], sub["index"], marker="o", ms=4,
            color=COLORS[ct], label=LABEL[ct])
ax.axhline(RADIUS_THRESHOLD, ls="--", lw=1, color="0.35")
ax.text(4, RADIUS_THRESHOLD + 0.02, "threshold = 0.5", fontsize=9, color="0.35")
ax.set_xscale("log")
ax.set_xticks([4, 8, 16, 32, 64, 128, 256])
ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
ax.set_xlabel("Distance (m)")
ax.set_ylabel("Communication-effectiveness index  E = F x P")
ax.set_ylim(0, 1.0)
ax.grid(alpha=0.25)
ax.legend(frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(F, "F8.pdf"))
plt.close(fig)

print(idx.pivot(index="distance_m", columns="call_type", values="index").round(3))
print("\nradius:")
print(radius.to_string(index=False))
print("\nscenarios (threshold 0.5):")
print(pd.DataFrame(scen_rows).query("threshold == 0.5").pivot(
    index="decay_pct", columns="call_type", values="radius_m").to_string())
