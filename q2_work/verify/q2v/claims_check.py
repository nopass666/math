"""Independent claim reconciliation checks."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
RAW = REPO / "2026APMCM_C_Q1Q3" / "data" / "raw"
OUT = REPO / "q2_work" / "verify" / "q2v"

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

out = {}

# 1. upstream model count
up = REPO / "q2 yazeli" / "q2_analysis" / "q2_model_comparison.csv"
rows = []
if up.exists():
    df = pd.read_csv(up)
    out["upstream_columns"] = list(df.columns)
    out["upstream_shape"] = list(df.shape)
    for ct, g in df.groupby("call_type"):
        names = sorted(g["model"].unique())
        aicc = g["aicc"].round(6)
        dup_groups = {}
        for val, sub in g.assign(aicc6=aicc).groupby("aicc6"):
            if len(sub) > 1:
                dup_groups[round(float(val), 6)] = sorted(sub["model"].unique().tolist())
        rows.append({"call_type": ct, "n_rows": int(len(g)), "n_unique_models": int(len(names)),
                     "models": names, "n_unique_aicc6": int(len(aicc.unique())),
                     "duplicate_aicc_groups": dup_groups})
    out["upstream_model_table"] = rows
    # anchor vs upper1 parameters, if columns exist
    if {"model", "call_type"}.issubset(df.columns):
        a = df[df.model == "logistic3_anchor"].sort_values("call_type")
        b = df[df.model == "logistic3_upper1"].sort_values("call_type")
        if len(a) and len(b):
            numcols = [c for c in df.columns if df[c].dtype.kind in "fi" and c not in ("aicc", "bic", "loo", "r2")]
            comp = {}
            for ct in a.call_type.unique():
                ra = a[a.call_type == ct].iloc[0]; rb = b[b.call_type == ct].iloc[0]
                comp[ct] = {c: [float(ra[c]), float(rb[c])] for c in numcols
                            if pd.notna(ra[c]) and pd.notna(rb[c])}
            out["anchor_vs_upper1_params"] = comp
else:
    out["upstream_model_table"] = "not found"

# 2. complete-case vs equal-weight Fisher-z
rec = []
for ct, files in FILES.items():
    frames = [pd.read_csv(RAW / f) for f in files]
    stack = np.stack([f.to_numpy(float) for f in frames], axis=0)  # 3 x 300 x 7
    z = np.arctanh(np.clip(stack, 1e-6, 1 - 1e-6))
    with np.errstate(invalid="ignore"):
        equal = np.tanh(np.nanmean(z, axis=0))
    all3 = np.all(np.isfinite(stack), axis=0)
    complete = np.where(all3, np.tanh(np.mean(z, axis=0)), np.nan)
    both = np.isfinite(equal) & np.isfinite(complete)
    maxd = float(np.max(np.abs(equal[both] - complete[both]))) if both.any() else np.nan
    rec.append({"call_type": ct, "rows": int(equal.size), "all_family_missing": int(np.sum(~np.isfinite(equal))),
                "not_complete": int(np.sum(~all3)), "n_both": int(both.sum()),
                "max_abs_diff": maxd,
                "equal_nan_but_complete_nan_same_mask": bool(np.array_equal(np.isfinite(equal), np.isfinite(complete)))})
out["complete_vs_equal"] = rec
out["complete_vs_equal_totals"] = {
    "rows": int(sum(r["rows"] for r in rec)),
    "all_family_missing": int(sum(r["all_family_missing"] for r in rec)),
    "n_both": int(sum(r["n_both"] for r in rec)),
    "max_abs_diff": float(max(r["max_abs_diff"] for r in rec)),
}

# 3. pair mismatch
df = pd.read_csv(RAW / "Data02_AfricanPenguins_playbacks_data.csv")
pairs = df.pivot_table(index="expID", columns="Type", values="Distance", aggfunc="first").reset_index()
pairs["gap"] = (pairs["control"] - pairs["call"]).abs()
out["pair_mismatch"] = {"n": int(len(pairs)), "n_mismatch": int((pairs["gap"] > 0).sum()),
                        "n_matched": int((pairs["gap"] == 0).sum()),
                        "median_gap": float(pairs["gap"].median()), "max_gap": float(pairs["gap"].max())}

# 4. Q3 direct ORs and call-type terms
q3 = pd.read_csv(REPO / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_logit.csv")
out["q3_columns"] = list(q3.columns)
out["q3_models"] = sorted(q3["model"].unique().tolist())
q3b = q3[q3["model"] == "B_flat_ref"]
q3rows = []
for b in ("any", "vocal", "headsup", "approach"):
    sub = q3b[q3b.behavior == b]
    rec2 = {"behavior": b}
    for _, r in sub.iterrows():
        rec2[r["term"]] = {"or": float(r["odds_ratio"]), "p": float(r["p_value"])}
    q3rows.append(rec2)
out["q3_B_flat_ref"] = q3rows

# 5. task-quoted Q3 ORs
out["q3_distance_or"] = {b: next((r["Distance"]["or"] for r in q3rows if r["behavior"] == b), None)
                         for b in ("any", "vocal", "headsup", "approach")}
out["q3_distance_p"] = {b: next((r["Distance"]["p"] for r in q3rows if r["behavior"] == b), None)
                        for b in ("any", "vocal", "headsup", "approach")}
# call-type contrasts
ct_terms = {}
for b in ("any", "vocal", "headsup", "approach"):
    sub = q3b[q3b.behavior == b]
    ct_terms[b] = {str(t): {"or": float(r["odds_ratio"]), "p": float(r["p_value"])}
                   for t, r in zip(sub["term"], sub.to_dict("records")) if str(t).startswith("CallType")}
out["q3_calltype_terms"] = ct_terms

with open(OUT / "claims_check.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, default=float, ensure_ascii=False)

print(json.dumps(out, indent=2, default=float, ensure_ascii=False))
