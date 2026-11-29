import sys, os, warnings
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
CODE = r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/code"
sys.path.insert(0, CODE); os.chdir(CODE)
import q3_response as q3
warnings.filterwarnings("ignore")

d=q3.load_data02(); call_d=d[d.Type=="call"].copy()
f_full=("C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")
f_all=("C(CallType, Treatment(reference='flat')) + Distance + Npenguins")

def robust_fit(formula, data, log):
    data=data.reset_index(drop=True)
    try:
        return smf.logit(formula,data=data).fit(cov_type="cluster",cov_kwds={"groups":data["expID"].to_numpy()},disp=0)
    except np.linalg.LinAlgError:
        log.append("newton_singular")
    try:
        return smf.logit(formula,data=data).fit(method="bfgs",cov_type="cluster",cov_kwds={"groups":data["expID"].to_numpy()},disp=0,maxiter=1000)
    except Exception as e:
        log.append(f"bfgs_fail:{type(e).__name__}")
        # last resort: nonrobust bfgs
        return smf.logit(formula,data=data).fit(method="bfgs",disp=0,maxiter=1000)

# count failures in 200 replicates, same rng sequence as _build_presp
rng=np.random.default_rng(q3.SEED); n=len(call_d)
fails_full=0; fails_all=0; first_fail=None
for it in range(200):
    idx=rng.integers(0,n,n); boot=call_d.iloc[idx].reset_index(drop=True)
    for tag,f in [("full",f_full),("all",f_all)]:
        try:
            smf.logit(f"ResponseYesNo ~ {f}",data=boot).fit(cov_type="cluster",cov_kwds={"groups":boot["expID"].to_numpy()},disp=0)
        except np.linalg.LinAlgError:
            if tag=="full": fails_full+=1
            else: fails_all+=1
            if first_fail is None: first_fail=(it,tag)
print("Newton failures over 200 replicate x 2 models (same RNG stream):",fails_full,"full /",fails_all,"all; first:",first_fail)

# rerun _build_presp with patch
log=[]
q3.fit_logit = lambda formula, data: robust_fit(formula, data, log)
import time; t0=time.time()
presp=q3._build_presp(call_d)
print("patched _build_presp elapsed %.1fs, fallbacks used: %d (%s)"%(time.time()-t0,len(log),set(log)))
comp=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_presp.csv")
m=presp.merge(comp,on=["call_type","context","distance_m"],suffixes=("_p","_c"))
for col in ["p_resp","ci_low","ci_high"]:
    dcol=np.abs(m[col+"_p"]-m[col+"_c"])
    print(f"{col}: max_abs_diff={dcol.max():.6f} mean_abs_diff={dcol.mean():.6f}")
print("max p_resp diff row:")
i=(m.p_resp_p-m.p_resp_c).abs().idxmax(); print(m.loc[i,["call_type","context","distance_m","p_resp_p","p_resp_c","ci_low_p","ci_low_c","ci_high_p","ci_high_c"]].to_string())
print("rows with |p diff|>0.02:",int(((m.p_resp_p-m.p_resp_c).abs()>0.02).sum()),"of",len(m))
