import pandas as pd, numpy as np
p=r"c:/Users/admin/Desktop/亚太杯/math/2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
d=pd.read_csv(p)
print("shape:",d.shape," columns:",d.shape[1])
print("expID unique:",d.expID.nunique()," rows per expID:",d.groupby('expID').size().value_counts().to_dict())
print("expID x Type duplicates:",int(d.duplicated(['expID','Type']).sum()))
print("Type x CallType:"); print(pd.crosstab(d.Type,d.CallType).to_string())
print()
# pairing integrity
piv=d.pivot_table(index='expID',columns='Type',values=['Context','Distance','Npenguins','Date','PlaybackTrack'],aggfunc='first')
mism={}
for v in ['Context','Distance','Npenguins','Date']:
    mism[v]=int((piv[(v,'call')]!=piv[(v,'control')]).sum())
print("pair covariate mismatches (call vs control):",mism)
print("expIDs where track not 'control' in control row:",int((d[d.Type=='control'].PlaybackTrack!='control').sum()))
print()
# missingness
key=['Type','CallType','Context','Distance','Npenguins','PlaybackTrack','Date','ResponseYesNo','HeadsUpYesNo','VocalYesNo','ApproachYesNo']
print("NaNs in key columns:", {c:int(d[c].isna().sum()) for c in key})
print("NaNs by type for latency/duration/strength:")
for c in ['HeadsUpLatency','HeadsUpDuration','VocalLatency','VocalNcalls','ApproachLatency','ApproachDuration','ApproachRelDist']:
    s=d.groupby('Type')[c].apply(lambda x:int(x.isna().sum()))
    print(f"  {c:18s} NaN call={int(s.get('call',0)):3d} control={int(s.get('control',0)):3d}")
print()
print("VR columns non-null counts:")
print({f'VR{i}':int(d[f'VR{i}'].notna().sum()) for i in range(1,20)})
print("rows with any VR non-null:",int(d[[f'VR{i}' for i in range(1,20)]].notna().any(axis=1).sum()))
print("relation VR1 non-null vs VocalYesNo:"); print(pd.crosstab(d.VocalYesNo,d.VR1.notna()).to_string())
print()
print("=== PlaybackTrack ===")
print("unique values:",d.PlaybackTrack.nunique()," call-row unique:",d[d.Type=='call'].PlaybackTrack.nunique())
print("call track counts:"); print(d[d.Type=='call'].PlaybackTrack.value_counts().to_string())
print("tracks per calltype:",d[d.Type=='call'].groupby('CallType').PlaybackTrack.nunique().to_dict())
print("any track spanning >1 calltype:",int((d[d.Type=='call'].groupby('PlaybackTrack').CallType.nunique()>1).sum()))
print("call trials per track: min/median/max:",d[d.Type=='call'].PlaybackTrack.value_counts().agg(['min','median','max']).to_dict())
print("expIDs per call track: min/median/max:",d[d.Type=='call'].groupby('PlaybackTrack').expID.nunique().agg(['min','median','max']).to_dict())
print()
print("=== Date ===")
print("unique dates:",d.Date.nunique())
print(d.groupby('Date').agg(rows=('expID','size'),expIDs=('expID','nunique'),tracks=('PlaybackTrack',lambda x:x[d.loc[x.index,'Type']=='call'].nunique())).to_string())
print("expIDs on >1 date:",int((d.groupby('expID').Date.nunique()>1).sum()))
print()
print("=== distances: trials by Type x distance ===")
print(pd.crosstab(d.Distance,d.Type).to_string())
print()
for bh,col in [('any','ResponseYesNo'),('headsup','HeadsUpYesNo'),('vocal','VocalYesNo'),('approach','ApproachYesNo')]:
    print(f"=== call trials at 50/100/150 by CallType: {bh} events/trials ===")
    c=d[d.Type=='call']
    for ct in ['flat','mod','tv']:
        line=[]
        for dist in [50,100,150]:
            g=c[(c.CallType==ct)&(c.Distance==dist)]
            line.append(f"{dist}m {int(g[col].sum())}/{len(g)}")
        print(f"  {ct:5s} "+" | ".join(line))
print()
print("=== zero-event cells among call trials, behavior x calltype x distance (all distances) ===")
c=d[d.Type=='call']
for bh,col in [('headsup','HeadsUpYesNo'),('vocal','VocalYesNo'),('approach','ApproachYesNo')]:
    tab=c.groupby(['CallType','Distance'])[col].agg(['sum','count'])
    z=tab[tab['sum']==0]
    print(f"  {bh}: {len(z)} zero-event cells")
    print(z.to_string())
