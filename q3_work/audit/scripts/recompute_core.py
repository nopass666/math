import numpy as np, pandas as pd
from scipy.stats import binomtest, chi2, norm
from scipy.optimize import minimize
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p)
# ---------- paired sets ----------
call=d[d.Type=="call"].set_index("expID").sort_index()
ctrl=d[d.Type=="control"].set_index("expID").sort_index()
ids=sorted(set(call.index)&set(ctrl.index)); print("paired expIDs:",len(ids))
B={"any":"ResponseYesNo","headsup":"HeadsUpYesNo","vocal":"VocalYesNo","approach":"ApproachYesNo"}
print("\n=== independent McNemar recomputation ===")
rows=[]
for bh,col in B.items():
    a=call.loc[ids,col].to_numpy(int); b=ctrl.loc[ids,col].to_numpy(int)
    n01=int(((a==1)&(b==0)).sum()); n10=int(((a==0)&(b==1)).sum())
    pv=binomtest(n01,n01+n10,0.5).pvalue if n01+n10>0 else np.nan
    rd=a.mean()-b.mean()
    # Wald (unpaired-ish) and exact-ish Newcombe paired CI for reference
    rows.append(dict(behavior=bh,call_rate=a.mean(),control_rate=b.mean(),risk_diff=rd,
                     b_call_yes_ctrl_no=n01,c_call_no_ctrl_yes=n10,p_exact=pv))
R=pd.DataFrame(rows)
print(R.to_string(index=False))
comm=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_rate.csv")
mm=comm.merge(R,on="behavior")
print("\nmax |p diff|:",(mm.p_mcnemar-mm.p_exact).abs().max(),"  max |risk-diff diff|:",(mm["diff"]-mm.risk_diff).abs().max(),
      "  discordant counts equal:",bool((mm.n_discordant==mm.b_call_yes_ctrl_no+mm.c_call_no_ctrl_yes).all()))

# ---------- independent pooled logistic with cluster sandwich ----------
print("\n=== independent pooled logit (Type + Context + Distance + Npenguins), cluster by expID ===")
y=d.ResponseYesNo.to_numpy(float); g=d.expID.to_numpy()
X=np.column_stack([
    np.ones(len(d)),
    (d.Type=="call").astype(float),
    (d.Context=="commuting").astype(float),
    (d.Context=="searching").astype(float),
    d.Distance.astype(float),
    d.Npenguins.astype(float)])
names=["Intercept","Type=call","Context=commuting","Context=searching","Distance","Npenguins"]
beta=np.zeros(X.shape[1])
for it in range(100):
    eta=X@beta; pr=1/(1+np.exp(-eta)); W=pr*(1-pr)
    H=X.T@(X*W[:,None]); grad=X.T@(y-pr)
    step=np.linalg.solve(H,grad); beta=beta+step
    if np.max(np.abs(step))<1e-12: break
eta=X@beta; pr=1/(1+np.exp(-eta)); W=pr*(1-pr)
H=X.T@(X*W[:,None]); bread=np.linalg.inv(H)
u=(y-pr)[:,None]*X
meat=np.zeros_like(H)
for gi in np.unique(g):
    ui=u[g==gi].sum(axis=0)[:,None]
    meat+=ui@ui.T
k=X.shape[1]; G=len(np.unique(g)); n=len(d)
V=bread@meat@bread*(G/(G-1))*((n-1)/(n-k))
se=np.sqrt(np.diag(V))
orv=np.exp(beta); lo=np.exp(beta-1.959963984540054*se); hi=np.exp(beta+1.959963984540054*se)
z=beta/se; pv=2*norm.sf(np.abs(z))
out=pd.DataFrame(dict(term=names,OR=orv,lo=lo,hi=hi,p=pv))
print(out.to_string(index=False))
q3=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_logit.csv")
ref=q3[(q3.model=="A_pooled")&(q3.behavior=="any")].set_index("term")
print("\ncommitted A_pooled/any:")
print(ref[["odds_ratio","ci_low","ci_high","p_value"]].to_string())
print("\nOR diff for Type=call:", orv[1]-float(ref.loc["Type=call","odds_ratio"]),
      " CI low diff:", lo[1]-float(ref.loc["Type=call","ci_low"]),
      " CI high diff:", hi[1]-float(ref.loc["Type=call","ci_high"]))

# ---------- 8 combos ----------
print("\n=== independent 8-combination distribution ===")
h=d.HeadsUpYesNo.to_numpy(int); v=d.VocalYesNo.to_numpy(int); a=d.ApproachYesNo.to_numpy(int)
combo=np.array([f"HU{hh}_VO{vv}_AP{aa}" for hh,vv,aa in zip(h,v,a)])
is_call=(d.Type=="call").to_numpy()
combos=[f"HU{hh}_VO{vv}_AP{aa}" for hh in (0,1) for vv in (0,1) for aa in (0,1)]
rows=[]
for c in combos:
    m=combo==c
    nc=int((m&is_call).sum()); nt=int((m&~is_call).sum())
    rows.append(dict(combination=c,n_call=nc,n_ctrl=nt,call_prob=nc/is_call.sum(),control_prob=nt/(~is_call).sum()))
C=pd.DataFrame(rows); C["diff"]=C.call_prob-C.control_prob
commc=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_combo.csv")
print(C.to_string(index=False))
print("counts sum call:",C.n_call.sum(),"ctrl:",C.n_ctrl.sum())
print("max |call_prob diff| vs committed:",(C.call_prob.values-commc.call_prob.values).__abs__().max())
print("max |control_prob diff| vs committed:",(C.control_prob.values-commc.control_prob.values).__abs__().max())

# per-combo exact McNemar + BH
print("\n=== per-combination paired McNemar exact + BH (multiplicity check) ===")
def bh(p):
    p=np.asarray(p,float); o=np.argsort(p); n=len(p); q=np.empty(n); prev=1
    for rank,i in enumerate(o[::-1]):
        q[i]=min(prev,p[i]*n/(n-rank)); prev=q[i]
    return q
n01s=[];n10s=[];ps=[]
for c in combos:
    ac=((combo==c)&is_call); bc=((combo==c)&~is_call)
    a1=ac[is_call]; b1=bc[~is_call]  # aligned by row order: each pair adjacent? use expID merge instead
    # align by expID properly
    cc=pd.DataFrame({"expID":d.expID,"hit":(combo==c).astype(int),"call":is_call})
    piv=cc.pivot_table(index="expID",columns="call",values="hit",aggfunc="first")
    aa=piv[True].to_numpy(int); bb=piv[False].to_numpy(int)
    n01=int(((aa==1)&(bb==0)).sum()); n10=int(((aa==0)&(bb==1)).sum())
    n01s.append(n01);n10s.append(n10)
    ps.append(binomtest(n01,n01+n10,0.5).pvalue if n01+n10>0 else np.nan)
C["b"]=n01s; C["c"]=n10s; C["p_mcnemar"]=ps; C["p_mcnemar_bh"]=bh(ps)
C["p_perm_committed"]=commc.p_value.values; C["p_perm_bh"]=bh(commc.p_value.values)
print(C.to_string(index=False))
