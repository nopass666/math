import json, numpy as np, pandas as pd
from scipy.interpolate import PchipInterpolator, interp1d
from scipy.optimize import brentq

BASE = r'2026APMCM_C_Q1Q3/data_derived'
fit = pd.read_csv(BASE + r'/q2_fit.csv')
sel = pd.read_csv(r'q2 yazeli/q2_analysis/q2_selected_parameters.csv')
curve = pd.read_csv(r'q2 yazeli/q2_analysis/q2_selected_curve.csv')
presp = pd.read_csv(BASE + r'/q3_presp.csv')
idx = pd.read_csv(BASE + r'/q4_index.csv')
rad = pd.read_csv(BASE + r'/q4_radius.csv')
scen = pd.read_csv(BASE + r'/q4_scen.csv')
resp = pd.read_csv(BASE + r'/q4_responders.csv')

def fid(d,L,U,d50,k): return L + (U-L)/(1+np.exp(k*(d-d50)))
print('=== A. q2_fit vs q2_selected_parameters ===')
for _,r in fit.iterrows():
    p=json.loads(sel[sel.call_type==r.call_type].parameters_json.iloc[0])
    print(r.call_type, {k: float(abs(p[k]-r[k])) for k in ['L','U','d50','k']})
print('\n=== B. q4 fidelity vs Q2 selected_curve (exact formula, rounded) ===')
d=idx.merge(curve,on=['call_type','distance_m'],suffixes=('_q4','_q2'))
print('rows',len(d),'max |fid_q4 - round(fid_q2,4)|',float((d.fidelity - d.fitted_fidelity.round(4)).abs().max()))
print('max |fid_q4 - fid exact from fit|', max(abs(fid(r.distance_m,*(fit[fit.call_type==r.call_type][['L','U','d50','k']].iloc[0]))-r.fidelity) for _,r in d.iterrows()))
print(d[['call_type','distance_m','fidelity','fitted_fidelity']].assign(diff=lambda x:x.fidelity-x.fitted_fidelity.round(4)).to_string(index=False))

print('\n=== C. q4 p_resp vs q3_presp context=all ===')
pa=presp[presp.context=='all']
m=idx.merge(pa.rename(columns={'p_resp':'P_exact'}),on=['call_type','distance_m'])
print('rows',len(m),'max |p_q4 - round(P,4)|',float((m.p_resp-m.P_exact.round(4)).abs().max()))
print('max |p_q4 - P exact|', float((m.p_resp - m.P_exact).abs().max()))

# recompute exact E
rows=[]
for _,r in fit.iterrows():
    sub=pa[pa.call_type==r.call_type].sort_values('distance_m')
    for _,s in sub.iterrows():
        Fv=fid(s.distance_m,r.L,r.U,r.d50,r.k); Pv=s.p_resp
        rows.append(dict(call_type=r.call_type,distance_m=float(s.distance_m),F=Fv,P=Pv,E=Fv*Pv,
                         E_from_rounded=round(Fv,4)*round(Pv,4)))
ex=pd.DataFrame(rows)
print('\n=== D. E = F x P internal consistency ===')
j=idx.merge(ex,on=['call_type','distance_m'])
print('max |index - round(Fexact*Pexact,4)|', float((j['index']-j.E.round(4)).abs().max()))
print('rows where index != round(rounded_F*rounded_P,4):', int((j['index']!=j.E_from_rounded.round(4)).sum()))
print(j[j['index']!=j.E_from_rounded.round(4)][['call_type','distance_m','fidelity','p_resp','index','E','E_from_rounded']].to_string(index=False))

def solve(Efun,dgrid,thr):
    interp=PchipInterpolator(dgrid,Efun,extrapolate=False)
    if Efun[0]>thr>Efun[-1]:
        return float(brentq(lambda x: interp(x)-thr,dgrid[0],dgrid[-1]))
    return np.nan
print('\n=== E. independent radius on exact E (PCHIP+Brent) ===')
for ct in ['flat','mod','tv']:
    s=ex[ex.call_type==ct].sort_values('distance_m')
    dg=s.distance_m.values; Eg=s.E.values
    mono=bool(np.all(np.diff(Eg)<0))
    r=solve(Eg,dg,0.5)
    r_lin=float(brentq(lambda x: interp1d(dg,Eg)(x)-0.5,dg[0],dg[-1])) if Eg[0]>0.5>Eg[-1] else np.nan
    r_round=solve(idx[idx.call_type==ct].sort_values('distance_m')['index'].values,dg,0.5)
    print(ct,'E0=%.6f'%Eg[0],'Eend=%.6f'%Eg[-1],'monotone',mono,'radius_exactE=%.4f'%r,'linear=%.4f'%r_lin,'radius_from_rounded_index=%.4f'%r_round,'committed',rad[rad.call_type==ct].radius_m.iloc[0])

print('\n=== F. radius using Q3 v2 P (5-200) with same F ===')
v2=pd.read_csv(r'q3_work/fix/q3_presp_v2.csv'); v2a=v2[v2.context=='all']
for ct in ['flat','mod','tv']:
    f=fit[fit.call_type==ct].iloc[0]
    s=v2a[v2a.call_type==ct].sort_values('distance_m')
    dg=s.distance_m.values.astype(float); Eg=fid(dg,f.L,f.U,f.d50,f.k)*s.p_resp.values
    print(ct,'grid',dg.min(),dg.max(),'E0=%.4f'%Eg[0],'Eend=%.4f'%Eg[-1],'radius50=%.2f'%solve(Eg,dg,0.5),'radius60=%.2f'%solve(Eg,dg,0.6),'radius70=%.2f'%solve(Eg,dg,0.7))

print('\n=== G. scenario maxima and 20% check ===')
for ct in ['flat','mod','tv']:
    Emax=idx[idx.call_type==ct]['index'].max()
    print(ct,'Emax=%.4f'%Emax,'x0.95=%.4f'%(Emax*.95),'x0.90=%.4f'%(Emax*.9),'x0.80=%.4f'%(Emax*.8))
print('20% scenario unique values:', scen[scen.decay_pct==20].radius_m.unique().tolist())
print('0.6 thresholds:'); print(scen[(scen.threshold==0.6)&(scen.decay_pct==0)].to_string(index=False))
print('0.7 thresholds:'); print(scen[(scen.threshold==0.7)&(scen.decay_pct==0)].to_string(index=False))
print('rows total',len(scen),'combos',scen.groupby(['threshold','decay_pct']).ngroups)

print('\n=== H. responders internal check ===')
print('max |R - round(8*P,2)|',float((resp.expected_responders-(8*resp.p_resp).round(2)).abs().max()) if 'p_resp' in resp else 'no p_resp col')
m=resp.merge(idx,on=['call_type','distance_m'])
print('max |R - round(8*p_resp_idx,2)|',float((m.expected_responders-(8*m.p_resp).round(2)).abs().max()))
print('R range',resp.expected_responders.min(),resp.expected_responders.max())
# individual-consistency expectation under independence
for P in [0.6959,0.7524,0.7976,0.5319,0.5924,0.6531]:
    q=1-(1-P)**(1/8); print('P=%.4f -> per-bird q=%.4f, E[responders]=Nq=%.3f (N*P=%.3f)'%(P,q,8*q,8*P))

print('\n=== I. F weighting: equal vs entropy ===')
comp=pd.read_csv(r'q2 yazeli/q2_analysis/q2_composite_weighted.csv')
for i in [0,1,6,14]:
    r=comp.iloc[i]
    eq=np.tanh(np.arctanh(np.clip([r.spectrogram,r.amplitude,r.envelope],1e-6,1-1e-6)).mean())
    print(r.call_type,int(r.distance_m),'stored fidelity=%.6f'%r.fidelity,'recomputed equal-z=%.6f'%eq,'entropy_geometric=%.6f'%r.entropy_geometric,'diff_eq=%.2e diff_ent=%.4f'%(r.fidelity-eq,r.fidelity-r.entropy_geometric))
print('weights:'); print(pd.read_csv(r'q2 yazeli/q2_analysis/q2_weight_schemes.csv').to_string(index=False))
