"""Independent recomputation of Q1 descriptive stats / nonparametric tests.

Does not import anything from 2026APMCM_C_Q1Q3/code. Compares its own numbers
against the committed CSVs in data_derived/ and prints max abs differences.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv"
DER = REPO / "2026APMCM_C_Q1Q3" / "data_derived"

CALL_TYPES = ["flat", "mod", "tv"]
MEASURES = {"duration": "Duration", "F01": "F01", "F02": "F02", "Fpeak": "Fpeak",
            "Q25": "Q25", "Q50": "Q50", "Q75": "Q75", "PulseRate": "PulseRate"}
PAIRS = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]


def bh(p):
    p = np.asarray(p, float)
    n = len(p)
    o = np.argsort(p)
    q = p[o] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    q = np.minimum(q, 1.0)
    out = np.empty(n)
    out[o] = q
    return out


def cliffs(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return ((a[:, None] > b[None, :]).sum() - (a[:, None] < b[None, :]).sum()) / (len(a) * len(b))


df = pd.read_csv(RAW)

# ---------------- descriptive ----------------
rows = []
for ct in CALL_TYPES:
    sub = df[df.CallType == ct]
    for m, col in MEASURES.items():
        v = sub[col].dropna()
        rows.append(dict(call_type=ct, measure=m, n=len(v), n_missing=len(sub) - len(v),
                         median=v.median() if len(v) else np.nan,
                         q1=v.quantile(.25) if len(v) else np.nan,
                         q3=v.quantile(.75) if len(v) else np.nan,
                         mean=v.mean() if len(v) else np.nan,
                         sd=v.std(ddof=1) if len(v) > 1 else np.nan))
mine = pd.DataFrame(rows)
com = pd.read_csv(DER / "q1_descriptive.csv")
print("=== descriptive: rows mine/committed:", len(mine), len(com))
key = ["call_type", "measure"]
mg = mine.merge(com, on=key, suffixes=("_mine", "_com"), how="outer", indicator=True)
print("key match:", mg["_merge"].value_counts().to_dict())
for c in ["n", "n_missing", "median", "q1", "q3", "mean", "sd"]:
    a = pd.to_numeric(mg[f"{c}_mine"], errors="coerce")
    b = pd.to_numeric(mg[f"{c}_com"], errors="coerce")
    d = (a - b).abs()
    print(f"  max|diff| {c:9s} = {d.max():.3e}   (n compared={d.notna().sum()})")

# ---------------- tests ----------------
rows = []
kw = {}
for m, col in MEASURES.items():
    groups = [df[df.CallType == ct][col].dropna().to_numpy() for ct in CALL_TYPES]
    if any(len(g) == 0 for g in groups):
        rows.append(dict(measure=m, test="kruskal", group_a="", group_b="", statistic=np.nan,
                         p_raw=np.nan, p_fdr=np.nan, effect_size=np.nan))
        kw[m] = np.nan
    else:
        H, p = sps.kruskal(*groups)
        kw[m] = p
        rows.append(dict(measure=m, test="kruskal", group_a="", group_b="", statistic=H,
                         p_raw=p, p_fdr=np.nan, effect_size=np.nan))
ok = [m for m in MEASURES if not np.isnan(kw[m])]
adj = bh([kw[m] for m in ok])
for m, q in zip(ok, adj):
    for r in rows:
        if r["measure"] == m and r["test"] == "kruskal":
            r["p_fdr"] = q
for m, col in MEASURES.items():
    for ga, gb in PAIRS:
        a = df[df.CallType == ga][col].dropna().to_numpy()
        b = df[df.CallType == gb][col].dropna().to_numpy()
        if len(a) == 0 or len(b) == 0:
            rows.append(dict(measure=m, test="mannwhitney", group_a=ga, group_b=gb,
                             statistic=np.nan, p_raw=np.nan, p_fdr=np.nan, effect_size=np.nan))
        else:
            U, p = sps.mannwhitneyu(a, b, alternative="two-sided")
            rows.append(dict(measure=m, test="mannwhitney", group_a=ga, group_b=gb,
                             statistic=U, p_raw=p, p_fdr=np.nan, effect_size=cliffs(a, b)))
mine_t = pd.DataFrame(rows)
mw = mine_t[mine_t.test == "mannwhitney"]
valid = mw["p_raw"].notna().to_numpy()
mine_t.loc[mw.index[valid], "p_fdr"] = bh(mw.loc[valid, "p_raw"])
com_t = pd.read_csv(DER / "q1_tests.csv")
print("\n=== tests: rows mine/committed:", len(mine_t), len(com_t))
key = ["measure", "test", "group_a", "group_b"]
for c in key:
    mine_t[c] = mine_t[c].fillna("")
    com_t[c] = com_t[c].fillna("")
mg = mine_t.merge(com_t, on=key, suffixes=("_mine", "_com"), how="outer", indicator=True)
print("key match:", mg["_merge"].value_counts().to_dict())
for c in ["statistic", "p_raw", "p_fdr", "effect_size"]:
    a = pd.to_numeric(mg[f"{c}_mine"], errors="coerce")
    b = pd.to_numeric(mg[f"{c}_com"], errors="coerce")
    d = (a - b).abs()
    print(f"  max|diff| {c:12s} = {d.max():.3e}  (n compared={d.notna().sum()})")
    if d.max() > 1e-6:
        bad = mg[d > 1e-6][key + [f"{c}_mine", f"{c}_com"]]
        print(bad.to_string(index=False))
