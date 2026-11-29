import pandas as pd, numpy as np, os, json
REG = r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/out/tables"
COM = r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived"
KEYS = {
 "q3_rate.csv": ["behavior"],
 "q3_logit.csv": ["model","behavior","term"],
 "q3_presp.csv": ["call_type","context","distance_m"],
 "q3_combo.csv": ["combination"],
 "q3_latency.csv": ["behavior","call_type","context"],
 "q3_pred.csv": ["call_type","distance_m"],
}
for f, keys in KEYS.items():
    rp, cp = os.path.join(REG,f), os.path.join(COM,f)
    print("="*70); print(f)
    if not os.path.exists(rp):
        print("REGENERATED: MISSING (stage did not run)")
        continue
    a, b = pd.read_csv(rp), pd.read_csv(cp)
    print("shape regen", a.shape, "committed", b.shape)
    print("columns identical:", list(a.columns)==list(b.columns))
    if list(a.columns)!=list(b.columns):
        print(" regen cols", list(a.columns)); print(" com cols", list(b.columns))
    # row key match
    ka = a[keys].astype(str).agg("|".join, axis=1)
    kb = b[keys].astype(str).agg("|".join, axis=1)
    print("missing in regen (in committed):", sorted(set(kb)-set(ka)))
    print("extra in regen (not committed):", sorted(set(ka)-set(kb)))
    m = a.merge(b, on=keys, suffixes=("_regen","_com"), how="inner")
    print("matched rows:", len(m))
    num = [c for c in a.columns if c not in keys and pd.api.types.is_numeric_dtype(a[c]) and c in b.columns]
    for c in num:
        x = pd.to_numeric(m[c+"_regen"], errors="coerce").to_numpy(float)
        y = pd.to_numeric(m[c+"_com"], errors="coerce").to_numpy(float)
        d = np.abs(x-y)
        n_nan = int(np.isnan(d).sum())
        print(f"  {c}: max_abs_diff={np.nanmax(d) if len(d) and np.isfinite(d).any() else 'NA'}  n_nan={n_nan}  n={len(d)}")
    # exact string cell equality
    print("  exact dataframe equality (aligned):", a.reset_index(drop=True).equals(b.reset_index(drop=True)))
