"""Round-2 targeted checks for the revised EX1 package.

Independently recomputes the new values (pairwise effects, structural ORs,
information table, date-cluster bootstrap) from Data01 and the q1_tests.csv
reference; writes verify/round2/round2_checks.csv.

Run: C:/ProgramData/Anaconda3/python.exe -I ex1_work/verify/round2/scripts/round2_checks.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import mutual_info_score

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
A = REPO / "ex1_work/analysis"
OUT = REPO / "ex1_work/verify/round2/round2_checks.csv"

df = pd.read_csv(REPO / "2026APMCM_C_Q1Q3/data/raw/Data01_AfricanPenguins_seasurface_calls_acoustics.csv")
df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
df["has_F02"] = df["F02"].notna().astype(int)
df["has_pulse"] = df["PulseRate"].notna().astype(int)
CLASSES = ["flat", "mod", "tv"]
y = df["CallType"].to_numpy()

rows = []


def rec(item, independent, reported, tol, source, note=""):
    d = abs(float(independent) - float(reported))
    rows.append({"item": item, "independent": independent, "reported": reported,
                 "abs_diff": d, "tolerance": tol,
                 "status": "PASS" if d <= tol + 1e-12 else "FAIL",
                 "source": source, "note": note})


def mwu(xa, xb):
    r = stats.mannwhitneyu(xa, xb, alternative="two-sided")
    u = float(r.statistic)
    delta = 2 * u / (len(xa) * len(xb)) - 1
    return u, float(r.pvalue), float(delta)


# ---------------------------------------------------------------- pairwise
pw = pd.read_csv(A / "q1_pairwise_effects.csv")
tests = pd.read_csv(REPO / "2026APMCM_C_Q1Q3/data_derived/q1_tests.csv")
print("pairwise rows:", len(pw), "cols:", list(pw.columns))
rec("pairwise.n_rows", len(pw), 22, 0, "q1_pairwise_effects.csv")
req = ["measure", "group_a", "group_b", "n_a", "n_b", "U", "p_raw", "p_bh",
       "cliff_delta", "direction"]
rec("pairwise.required_columns", int(all(c in pw.columns for c in req)), 1, 0,
    "coordinator spec (+subset/family)")

checks = [
    ("Duration", "all", "flat", "mod"),
    ("F01", "all", "flat", "tv"),
    ("Fpeak", "all", "flat", "mod"),
    ("Q50", "all", "flat", "tv"),
    ("PulseRate", "measurable_mod_tv", "mod", "tv"),
    ("Fpeak", "high_mode_ge500Hz", "flat", "mod"),
]
for meas, subset, a, b in checks:
    r = pw[(pw.measure == meas) & (pw.subset == subset) &
           (pw.group_a == a) & (pw.group_b == b)].iloc[0]
    if subset == "high_mode_ge500Hz":
        xa = df.loc[(df.CallType == a) & (df.Fpeak >= 500), meas].dropna().to_numpy(float)
        xb = df.loc[(df.CallType == b) & (df.Fpeak >= 500), meas].dropna().to_numpy(float)
    else:
        xa = df.loc[df.CallType == a, meas].dropna().to_numpy(float)
        xb = df.loc[df.CallType == b, meas].dropna().to_numpy(float)
    u, p, d = mwu(xa, xb)
    tag = f"{meas}.{subset}.{a}-{b}"
    rec(f"{tag}.n_a", len(xa), int(r.n_a), 0, "q1_pairwise_effects")
    rec(f"{tag}.n_b", len(xb), int(r.n_b), 0, "q1_pairwise_effects")
    rec(f"{tag}.U", u, float(r.U), 1e-9, "q1_pairwise_effects")
    rec(f"{tag}.p_raw", p, float(r.p_raw), 1e-3 * float(r.p_raw), "q1_pairwise_effects")
    rec(f"{tag}.cliff_delta", d, float(r.cliff_delta), 1e-6, "q1_pairwise_effects")
    # cross-check the committed q1_tests.csv for the 19-family rows
    if subset != "high_mode_ge500Hz":
        name = meas.lower() if meas != "PulseRate" else "PulseRate"
        t = tests[(tests.measure.str.lower() == meas.lower()) &
                  (tests.test == "mannwhitney") &
                  (tests.group_a == a) & (tests.group_b == b)]
        if len(t):
            t = t.iloc[0]
            rec(f"{tag}.q1tests_U", u, float(t.statistic), 1e-9, "q1_tests.csv")
            rec(f"{tag}.q1tests_p_raw", p, float(t.p_raw), 1e-3 * float(t.p_raw), "q1_tests.csv")
            rec(f"{tag}.q1tests_delta", d, float(t.effect_size), 1e-6, "q1_tests.csv")

# BH over the 19 continuous family and the 3-row high-mode family.
# Recompute from full-precision p-values (not the 6-sig-fig CSV strings).
def bh(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    m = len(p)
    q = np.empty(m)
    prev = 1.0
    for rank, idx in enumerate(order[::-1]):
        i = m - rank
        val = min(prev, p[idx] * m / i)
        q[idx] = val
        prev = val
    return q

fam_p = {}
fam_keys = {}
for meas in ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]:
    for a, b in [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]:
        xa = df.loc[df.CallType == a, meas].dropna().to_numpy(float)
        xb = df.loc[df.CallType == b, meas].dropna().to_numpy(float)
        _, pv, _ = mwu(xa, xb)
        fam_p[("continuous_19", meas, a, b)] = pv
xa = df.loc[(df.CallType == "mod") & df.PulseRate.notna(), "PulseRate"].to_numpy(float)
xb = df.loc[(df.CallType == "tv") & df.PulseRate.notna(), "PulseRate"].to_numpy(float)
_, pv, _ = mwu(xa, xb)
fam_p[("continuous_19", "PulseRate", "mod", "tv")] = pv
high = df[df.Fpeak >= 500]
for a, b in [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]:
    xa = high.loc[high.CallType == a, "Fpeak"].to_numpy(float)
    xb = high.loc[high.CallType == b, "Fpeak"].to_numpy(float)
    _, pv, _ = mwu(xa, xb)
    fam_p[("fpeak_high_3", "Fpeak", a, b)] = pv
for fam in ["continuous_19", "fpeak_high_3"]:
    keys = [k for k in fam_p if k[0] == fam]
    q = bh([fam_p[k] for k in keys])
    for k, qq in zip(keys, q):
        r = pw[(pw.family == fam) & (pw.measure == k[1]) &
               (pw.group_a == k[2]) & (pw.group_b == k[3])].iloc[0]
        rb = float(r.p_bh)
        tol_bh = 0.5 * 10 ** (np.floor(np.log10(abs(rb))) - 5) if rb > 0 else 1e-12
        rec(f"BH.{fam}.{k[1]}.{k[2]}-{k[3]}", qq, rb, tol_bh, "recomputed BH",
            "6-sig-fig storage")

# direction consistency with delta sign
bad = 0
for _, r in pw.iterrows():
    if r.cliff_delta > 0 and r.direction != f"{r.group_a} > {r.group_b}":
        bad += 1
    if r.cliff_delta < 0 and r.direction != f"{r.group_b} > {r.group_a}":
        bad += 1
rec("pairwise.direction_consistent", bad, 0, 0, "q1_pairwise_effects")

# ------------------------------------------------------------- structural OR
so = pd.read_csv(A / "q1_structural_or.csv")
print("structural OR rows:", len(so))
rec("structural_or.n_rows", len(so), 6, 0, "q1_structural_or.csv")
Z = 1.959963984540054
for _, r in so.iterrows():
    na = int((df.CallType == r.group_a).sum())
    nb = int((df.CallType == r.group_b).sum())
    flag = {"F02": "has_F02", "PulseRate": "has_pulse"}[r.measure]
    a = int(df.loc[df.CallType == r.group_a, flag].sum())
    c_ = int(df.loc[df.CallType == r.group_b, flag].sum())
    b = na - a
    d = nb - c_
    if min(a, b, c_, d) > 0:
        aa, bb, cc, dd = a, b, c_, d
    else:
        aa, bb, cc, dd = a + .5, b + .5, c_ + .5, d + .5
    or_ha = (aa * dd) / (bb * cc)
    se = np.sqrt(1 / aa + 1 / bb + 1 / cc + 1 / dd)
    lo = float(np.exp(np.log(or_ha) - Z * se))
    hi = float(np.exp(np.log(or_ha) + Z * se))
    _, p = stats.fisher_exact([[a, b], [c_, d]], alternative="two-sided")
    tag = f"OR.{r.measure}.{r.group_a}-{r.group_b}"
    # CSV stores OR as round(.,6) then .8g; CI as round(.,8) then .8g
    tol_or = max(5e-7, 0.5 * 10 ** (np.floor(np.log10(abs(r.odds_ratio_ha))) - 7))
    tol_ci = lambda v: max(5e-9, 0.5 * 10 ** (np.floor(np.log10(abs(v))) - 7))
    rec(f"{tag}.or_ha", or_ha, float(r.odds_ratio_ha), tol_or, "q1_structural_or", "6-dp + 8g storage")
    rec(f"{tag}.ci_low", lo, float(r.ci_low), tol_ci(float(r.ci_low)), "q1_structural_or", "8-dp + 8g storage")
    rec(f"{tag}.ci_high", hi, float(r.ci_high), tol_ci(float(r.ci_high)), "q1_structural_or", "8-dp + 8g storage")
    rec(f"{tag}.p_raw", p, float(r.p_raw), 1e-6 * max(float(r.p_raw), 1e-300), "q1_structural_or", "6-sig-fig storage")

# --------------------------------------------------------------- information
info = pd.read_csv(A / "q1_information.csv")
print("information rows:", len(info))
h_c = -sum((np.array([(y == c).sum() for c in CLASSES]) / len(y)) *
           np.log(np.array([(y == c).sum() for c in CLASSES]) / len(y)))
rec("information.H_C", h_c, float(info.H_C_nats.iloc[0]), 1e-6, "q1_information")
for _, r in info.iterrows():
    if r.feature in ("has_F02", "has_pulse"):
        x = df[r.feature].to_numpy(int)
    else:
        x = pd.qcut(df[r.feature], 4, labels=False, duplicates="drop").to_numpy(int)
    mi = float(mutual_info_score(y, x))
    tag = f"info.{r.feature}"
    rec(f"{tag}.n_bins", len(np.unique(x)), int(r.n_bins), 0, "q1_information")
    rec(f"{tag}.MI", mi, float(r.MI_nats), 1e-6, "q1_information")
    rec(f"{tag}.H_C_given_X", h_c - mi, float(r.H_C_given_X_nats), 1e-6, "q1_information")
    rec(f"{tag}.NMI", mi / h_c, float(r.NMI), 1e-6, "q1_information")

# ------------------------------------------------------------ cluster bootstrap
rc = pd.read_csv(A / "q1_rule_cluster_ci.csv")
rule = np.where(df.has_F02 == 1, "tv", np.where(df.has_pulse == 1, "mod", "flat"))
correct = (rule == y).astype(float)
dates = df.Date.to_numpy()
ud = np.unique(dates)
by_date = {d: correct[dates == d] for d in ud}
rng = np.random.default_rng(20261129)
boot = np.empty(10000)
for b in range(10000):
    draw = rng.choice(ud, size=len(ud), replace=True)
    boot[b] = np.concatenate([by_date[d] for d in draw]).mean()
lo, hi = np.quantile(boot, [0.025, 0.975])
row = rc[rc.scheme == "date_cluster_bootstrap"].iloc[0]
rec("cluster.point", correct.mean(), float(rc[rc.scheme == "point_estimate"].accuracy.iloc[0]),
    1e-6, "q1_rule_cluster_ci", "6-dp storage")
rec("cluster.ci_low", lo, float(row.ci_low), 1e-6, "q1_rule_cluster_ci")
rec("cluster.ci_high", hi, float(row.ci_high), 1e-6, "q1_rule_cluster_ci")

out = pd.DataFrame(rows)
out.to_csv(OUT, index=False)
print(out.to_string(max_rows=200))
print(f"\n{len(out)} checks; {int((out.status=='FAIL').sum())} FAIL")
print(f"[write] {OUT}")
