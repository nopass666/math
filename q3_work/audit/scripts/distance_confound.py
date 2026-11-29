import numpy as np, pandas as pd
from scipy.stats import norm
from statsmodels.discrete.conditional_models import ConditionalLogit
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p)
d["call"]=(d.Type=="call").astype(float)
d["dist"]=d.Distance.astype(float)
d["np"]=d.Npenguins.astype(float)
for bh,col in [("any","ResponseYesNo"),("headsup","HeadsUpYesNo"),("vocal","VocalYesNo")]:
    y=d[col].to_numpy(int); X=d[["call","dist"]].to_numpy(float); g=d.expID.to_numpy()
    m=ConditionalLogit(y,X,groups=g).fit(disp=0)
    b=m.params; se=m.bse
    print(f"{bh}: conditional (paired) logit Type=call OR={np.exp(b[0]):.4f} [{np.exp(b[0]-1.96*se[0]):.4f},{np.exp(b[0]+1.96*se[0]):.4f}] p={2*norm.sf(abs(b[0]/se[0])):.3g}; Distance OR/m={np.exp(b[1]):.6f}")
    # also without distance
    m0=ConditionalLogit(y,X[:,:1],groups=g).fit(disp=0)
    print(f"    paired unadjusted Type OR={np.exp(m0.params[0]):.4f} [{np.exp(m0.params[0]-1.96*m0.bse[0]):.4f},{np.exp(m0.params[0]+1.96*m0.bse[0]):.4f}]")
print()
# unadjusted marginal 2x2 OR
import statsmodels.api as sm
tab=pd.crosstab(d.Type,d.ResponseYesNo)
print("2x2 Type x response:\n",tab.to_string())
a=int(tab.loc["call",1]); b=int(tab.loc["call",0]); c=int(tab.loc["control",1]); dd=int(tab.loc["control",0])
orv=(a*dd)/(b*c); se=np.sqrt(1/a+1/b+1/c+1/dd)
print(f"unadjusted OR={orv:.4f} [{np.exp(np.log(orv)-1.96*se):.4f},{np.exp(np.log(orv)+1.96*se):.4f}]")
# adjusted marginal standardization from pooled model
import statsmodels.formula.api as smf
m=smf.logit("ResponseYesNo ~ C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins",data=d).fit(cov_type="cluster",cov_kwds={"groups":d.expID.to_numpy()},disp=0)
for typ in ["call","control"]:
    dd2=d.copy(); dd2["Type"]=typ
    print(f"adjusted standardized P(response | Type={typ}) = {m.predict(dd2).mean():.4f}")
