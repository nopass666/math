import sys, os
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
CODE = r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/code"
sys.path.insert(0, CODE); os.chdir(CODE)
import q3_response as q3

d = q3.load_data02()
call_d = d[d["Type"]=="call"].copy()
rng = np.random.default_rng(q3.SEED)
n=len(call_d)
f_full = ("C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")
f_all = ("C(CallType, Treatment(reference='flat')) + Distance + Npenguins")
for it in range(200):
    idx = rng.integers(0,n,n)
    boot = call_d.iloc[idx].reset_index(drop=True)
    for tag,f in [("full",f_full),("all",f_all)]:
        try:
            m = smf.logit(f"ResponseYesNo ~ {f}", data=boot).fit(
                cov_type="cluster", cov_kwds={"groups": boot["expID"].to_numpy()}, disp=0)
        except Exception as e:
            print(f"FAIL iter={it} model={tag} error={type(e).__name__}: {e}")
            print("resampled n:", len(boot), "unique expID:", boot.expID.nunique())
            ct = boot["CallType"].to_numpy(); cx = boot["Context"].to_numpy(); y = boot["ResponseYesNo"].to_numpy()
            print("CallType counts:", dict(zip(*np.unique(ct, return_counts=True))))
            print("Context counts:", dict(zip(*np.unique(cx, return_counts=True))))
            cells = {}
            for a in np.unique(ct):
                for b in np.unique(cx):
                    msk = (ct==a)&(cx==b)
                    cells[(a,b)] = (int(y[msk].sum()), int(msk.sum()))
            print("cells (sum,count):", cells)
            print("Distance unique:", sorted(boot["Distance"].unique().tolist()))
            print("Npenguins unique:", sorted(boot["Npenguins"].unique().tolist()))
            sys.exit(0)
    if it % 20 == 0: print("iter", it, "ok")
print("no failure in 200")
