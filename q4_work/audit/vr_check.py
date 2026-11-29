import pandas as pd, numpy as np
d=pd.read_csv(r'2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv')
vr=[f'VR{i}' for i in range(1,20)]
d['n_VR']=d[vr].notna().sum(axis=1)
c=d[d.Type=='call']
print(c[['expID','Context','CallType','Distance','Npenguins','ResponseYesNo','VocalYesNo','VocalNcalls','n_VR']].head(20).to_string(index=False))
print('\ncall rows with VR entries:',int((c.n_VR>0).sum()),'of',len(c))
print('mean n_VR %.3f max %d min %d'%(c.n_VR.mean(),c.n_VR.max(),c.n_VR.min()))
print('corr n_VR vs Npenguins %.3f'%c[['n_VR','Npenguins']].corr().iloc[0,1])
print('rows n_VR>Npenguins',int((c.n_VR>c.Npenguins).sum()))
print('vocal yes but n_VR=0',int(((c.VocalYesNo==1)&(c.n_VR==0)).sum()))
print('\nValue counts n_VR among vocal responders'); print(c[c.VocalYesNo==1].n_VR.value_counts().sort_index().to_string())
print('\nq_vocal = n_VR/Npenguins among vocal responders'); q=(c[c.VocalYesNo==1].n_VR/c[c.VocalYesNo==1].Npenguins); print(q.describe().to_string())
print('\nfirst rows with VR values'); print(c[c.n_VR>0][['expID','Npenguins','VocalYesNo','n_VR']+vr[:6]].head(10).to_string(index=False))
