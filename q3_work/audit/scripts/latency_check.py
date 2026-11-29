import numpy as np, pandas as pd
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p)
call=d[d.Type=="call"]
LAT={"headsup":("HeadsUpYesNo","HeadsUpLatency"),"vocal":("VocalYesNo","VocalLatency"),"approach":("ApproachYesNo","ApproachLatency")}
CTS=["flat","mod","tv"]; CX=["after","commuting","searching"]
print("=== responder counts by definition (call rows only) ===")
for beh,(flag,lat) in LAT.items():
    a=int(call[lat].notna().sum()); b=int(call[flag].sum())
    print(f"{beh:9s}: latency-nonnull={a:3d}  flag_yes={b:3d}  diff={a-b}")
print()
print("=== cell-by-cell: committed q3_latency vs flag-based recomputation ===")
comp=pd.read_csv(r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data_derived/q3_latency.csv")
rng=np.random.default_rng(20261126)
rows=[]
for beh,(flag,lat) in LAT.items():
    for ct in CTS:
        for cx in CX:
            g_call=call[(call.CallType==ct)&(call.Context==cx)]
            gA=g_call[g_call[lat].notna()][lat].to_numpy(float)   # code definition
            gB=g_call[(g_call[flag]==1)&g_call[lat].notna()][lat].to_numpy(float)  # stated definition
            def med_ci(g):
                if len(g)==0: return (np.nan,np.nan,np.nan)
                bs=[np.median(g[rng.integers(0,len(g),len(g))]) for _ in range(1000)]
                return float(np.median(g)), float(np.percentile(bs,2.5)), float(np.percentile(bs,97.5))
            mA=med_ci(gA); mB=med_ci(gB)
            row=comp[(comp.behavior==beh)&(comp.call_type==ct)&(comp.context==cx)].iloc[0]
            rows.append(dict(behavior=beh,call_type=ct,context=cx,
                n_trials=len(g_call), n_censored=int((g_call[lat].isna()).sum()),
                n_code=len(gA), n_flag=len(gB),
                med_code_committed=float(row.median_latency), med_flag=mB[0],
                ci_flag_lo=mB[1], ci_flag_hi=mB[2],
                delta_med=mB[0]-float(row.median_latency)))
R=pd.DataFrame(rows)
pd.set_option("display.width",200)
print(R[R.n_code!=R.n_flag].to_string(index=False))
print()
print("=== cells where medians differ by definition ===")
print(R[R.delta_med.abs()>1e-12].to_string(index=False))
print()
print("=== paper claims ===")
g=call[(call.CallType=="flat")&(call.Distance==50)&(call.HeadsUpLatency.notna())]
print("flat@50m headsup latencies (call, responders):", g.HeadsUpLatency.tolist(), "median", g.HeadsUpLatency.median())
allhu=call[call.HeadsUpLatency.notna()].HeadsUpLatency
print("overall call heads-up conditional median:", float(allhu.median()), "n=",len(allhu))
print("overall call heads-up mean:", float(allhu.mean()))
print()
print("=== n_events + n_censored vs n_trials (committed CSV internal consistency) ===")
comp["implied_trials"]=comp.n_events+comp.n_censored
trials=call.groupby(["CallType","Context"]).size().rename("actual_trials").reset_index()
m=comp.merge(trials,left_on=["call_type","context"],right_on=["CallType","Context"])
print("max |implied-actual|:", int((m.implied_trials-m.actual_trials).abs().max()))
print(m[m.implied_trials!=m.actual_trials][["behavior","call_type","context","n_events","n_censored","implied_trials","actual_trials"]].to_string(index=False))
print()
print("=== distance-cell zero events for heads-up (q3_pred cells) ===")
for ct in CTS:
    for dist in [50,100,150]:
        g=call[(call.CallType==ct)&(call.Distance==dist)]
        print(f"  {ct:5s} {dist:3d}m trials={len(g):2d} events={int(g.HeadsUpYesNo.sum()):2d} lat_nonnull={int(g.HeadsUpLatency.notna().sum()):2d}")
