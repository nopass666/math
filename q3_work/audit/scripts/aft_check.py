import numpy as np, pandas as pd
from scipy.optimize import minimize
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p)
call=d[d.Type=="call"].copy()
col="HeadsUpLatency"
resp=call[call[col].notna()].copy()
resp["lat"]=resp[col].clip(lower=0.5).astype(float)
n=len(resp); print("n responders:",n,"zeros clipped:",int((resp[col]==0).sum()),"min lat:",resp.lat.min())
# design: intercept, mod, tv, Distance, Npenguins (flat reference)
def design(df):
    X=np.column_stack([np.ones(len(df)),
                       (df.CallType=="mod").astype(float),
                       (df.CallType=="tv").astype(float),
                       df.Distance.astype(float),
                       df.Npenguins.astype(float)])
    return X
def negll(theta,X,T):
    b=theta[:X.shape[1]]; ls=theta[-1]; sig=np.exp(np.clip(ls,-10,10))
    mu=X@b; z=(np.log(T)-mu)/sig
    return -np.sum(-np.log(sig)+z-np.exp(z))
def fit(df):
    X=design(df); T=df.lat.to_numpy()
    b0=np.linalg.lstsq(X,np.log(T),rcond=None)[0]
    r=np.log(T)-X@b0; ls0=np.log(max(r.std(ddof=1),0.1))
    res=minimize(negll,np.r_[b0,ls0],args=(X,T),method="L-BFGS-B",options={"maxiter":5000,"ftol":1e-14,"gtol":1e-10})
    return res.x[:X.shape[1]], np.exp(res.x[-1]), res
def med(df,b,sig):
    X=design(df); return np.exp(X@b)*(np.log(2)**sig)
grid=pd.DataFrame([{"CallType":ct,"Distance":float(dist),"Npenguins":8.0} for ct in ["flat","mod","tv"] for dist in [50,100,150]])
b,sig,res=fit(resp)
print("full-fit converged:",res.success,"sigma:",sig)
print("coefs [intercept, mod, tv, Distance, Npenguins]:",b)
print("full-fit predicted medians:",np.round(med(grid,b,sig),4).tolist())
print()
rng=np.random.default_rng(20261126)
boots=[]
for i in range(200):
    idx=rng.integers(0,n,n)
    bb,ss,rr=fit(resp.iloc[idx].reset_index(drop=True))
    boots.append(med(grid,bb,ss))
boots=np.array(boots)
ours=pd.DataFrame({"call_type":grid.CallType,"distance_m":grid.Distance,
    "lat_median":np.median(boots,axis=0),
    "ci_low":np.percentile(boots,2.5,axis=0),"ci_high":np.percentile(boots,97.5,axis=0)})
comp=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_pred.csv")
m=comp.merge(ours,on=["call_type","distance_m"])
m["diff_median"]=m.latency_median-m.lat_median
m["diff_lo"]=m.ci_low_y-m.ci_low_x if False else m["ci_low_y"]-m["ci_low_x"]
print("=== committed q3_pred vs independent Weibull AFT bootstrap ===")
print(m[["call_type","distance_m","latency_median","lat_median","diff_median","ci_low_x","ci_low_y","ci_high_x","ci_high_y"]].to_string(index=False))
print("max |median diff|:",m.diff_median.abs().max())
print("max |ci_low diff|:",(m["ci_low_y"]-m["ci_low_x"]).abs().max())
print("max |ci_high diff|:",(m["ci_high_y"]-m["ci_high_x"]).abs().max())
# also all-200 reproducibility under a different seed to gauge Monte Carlo error
rng2=np.random.default_rng(12345); boots2=[]
for i in range(200):
    idx=rng2.integers(0,n,n)
    bb,ss,rr=fit(resp.iloc[idx].reset_index(drop=True)); boots2.append(med(grid,bb,ss))
boots2=np.array(boots2)
print("Monte Carlo sd of bootstrap median (seed1 vs seed2), per cell:",np.round(np.std(np.vstack([boots,boots2]),axis=0),4).tolist())
