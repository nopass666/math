import sys, os
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
CODE = r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/code"
sys.path.insert(0, CODE); os.chdir(CODE)
import q3_response as q3

d = q3.load_data02()
forms = {
 "A_pooled": "C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins",
 "B_control_ref": "C(CallType, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins",
 "B_flat_ref": "C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins",
}
print("=== convergence of every model in q3_logit ===")
for beh in ["any","headsup","vocal"]:
    y = q3.BEHAVIORS[beh]
    for mn,f in forms.items():
        m = smf.logit(f"{y} ~ {f}", data=d.reset_index(drop=True)).fit(
            cov_type="cluster", cov_kwds={"groups": d.reset_index(drop=True)["expID"].to_numpy()}, disp=0)
        print(f"  {beh:8s} {mn:15s} converged={bool(m.mle_retvals['converged'])}  llf={m.llf:.3f}  niter={m.mle_retvals.get('iterations')}")
call_d = d[d.Type=="call"].copy()
m = smf.logit(f"ApproachYesNo ~ {forms['B_flat_ref']}", data=call_d.reset_index(drop=True)).fit(
    cov_type="cluster", cov_kwds={"groups": call_d.reset_index(drop=True)["expID"].to_numpy()}, disp=0)
print(f"  approach B_flat_ref converged={bool(m.mle_retvals['converged'])} llf={m.llf:.3f} niter={m.mle_retvals.get('iterations')}")
print("  approach call-only response rate:", call_d.ApproachYesNo.mean(), "events", int(call_d.ApproachYesNo.sum()))
print("  approach cells call-only:")
print(call_d.groupby(["CallType","Context"]).ApproachYesNo.agg(["sum","count"]).to_string())

print()
print("=== presp full-sample model vs committed bootstrap means ===")
comp = pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_presp.csv")
f_full = "C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins"
f_all  = "C(CallType, Treatment(reference='flat')) + Distance + Npenguins"
m_full = smf.logit(f"ResponseYesNo ~ {f_full}", data=call_d.reset_index(drop=True)).fit(
    cov_type="cluster", cov_kwds={"groups": call_d.reset_index(drop=True)["expID"].to_numpy()}, disp=0)
m_all = smf.logit(f"ResponseYesNo ~ {f_all}", data=call_d.reset_index(drop=True)).fit(
    cov_type="cluster", cov_kwds={"groups": call_d.reset_index(drop=True)["expID"].to_numpy()}, disp=0)
print("  full model converged:", bool(m_full.mle_retvals['converged']), "all model converged:", bool(m_all.mle_retvals['converged']))
rows=[]
for _,r in comp.iterrows():
    if r.context=="all":
        X=pd.DataFrame([{"CallType":r.call_type,"Distance":float(r.distance_m),"Npenguins":8}])
        p=float(m_all.predict(X)[0])
    else:
        X=pd.DataFrame([{"CallType":r.call_type,"Context":r.context,"Distance":float(r.distance_m),"Npenguins":8}])
        p=float(m_full.predict(X)[0])
    rows.append((r.call_type,r.context,r.distance_m,r.p_resp,p,r.p_resp-p))
cmp=pd.DataFrame(rows,columns=["call_type","context","distance_m","committed","fullfit","diff"])
print("  max |committed - full-sample fit|:", cmp["diff"].abs().max())
print("  mean |diff|:", cmp["diff"].abs().mean())
print(cmp.sort_values("diff", key=lambda s: s.abs(), ascending=False).head(12).to_string(index=False))
print()
print("=== presp internal monotonicity in distance ===")
for (ct,cx),g in comp.groupby(["call_type","context"]):
    g=g.sort_values("distance_m")
    mono = bool((np.diff(g.p_resp.values)<=1e-12).all())
    print(f"  {ct:5s} {cx:9s} monotone_decreasing={mono}  p4={g.p_resp.iloc[0]:.3f} p256={g.p_resp.iloc[-1]:.3f}")
print()
print("=== paper claim: P(call response) 50m vs 150m, Npenguins=8 ===")
for dist in [50,150]:
    vals=[]
    for ct in ["flat","mod","tv"]:
        X=pd.DataFrame([{"CallType":ct,"Context":"after","Distance":float(dist),"Npenguins":8}])
        vals.append(float(m_full.predict(X)[0]))
    print(f"  distance {dist}: per-type {dict(zip(['flat','mod','tv'],np.round(vals,3)))} mean={np.mean(vals):.3f}")
