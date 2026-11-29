import numpy as np, pandas as pd
from scipy.optimize import minimize
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p); call=d[d.Type=="call"].copy(); col="HeadsUpLatency"
def design(df):
    return np.column_stack([np.ones(len(df)),(df.CallType=="mod").astype(float),(df.CallType=="tv").astype(float),df.Distance.astype(float),df.Npenguins.astype(float)])
def negll(theta,X,T):
    b=theta[:X.shape[1]]; sig=np.exp(np.clip(theta[-1],-10,10)); mu=X@b; z=(np.log(T)-mu)/sig
    return -np.sum(-np.log(sig)+z-np.exp(z))
def fit(df):
    X=design(df); T=df.lat.to_numpy(); b0=np.linalg.lstsq(X,np.log(T),rcond=None)[0]
    r=np.log(T)-X@b0; ls0=np.log(max(r.std(ddof=1),0.1))
    res=minimize(negll,np.r_[b0,ls0],args=(X,T),method="L-BFGS-B",options={"maxiter":5000,"ftol":1e-13})
    return res.x[:X.shape[1]],np.exp(res.x[-1])
grid=pd.DataFrame([{"CallType":ct,"Distance":float(dist),"Npenguins":8.0} for ct in ["flat","mod","tv"] for dist in [50,100,150]])
base=call[call[col].notna()].copy(); n_zero=int((base[col]==0).sum())
print("call responders:",len(base),"zeros:",n_zero)
variants={}
for name,df,clip in [
    ("clip0.5",base,0.5),
    ("clip0.1",base,0.1),
    ("clip1.0",base,1.0),
    ("exclude_zeros",base[base[col]>0],None)]:
    x=df.copy(); x["lat"]=x[col] if clip is None else x[col].clip(lower=clip)
    x=x[x.lat>0]
    b,s=fit(x); m=np.exp(design(grid)@b)*(np.log(2)**s); variants[name]=m
    print(f"{name:14s} n={len(x):2d} sigma={s:.4f} medians={np.round(m,3).tolist()}")
base_m=variants["clip0.5"]
print("\ndiff vs clip0.5:")
for k,v in variants.items():
    print(f"  {k:14s} max|diff|={np.abs(v-base_m).max():.4f} at {grid.iloc[np.argmax(np.abs(v-base_m))].to_dict()}")
