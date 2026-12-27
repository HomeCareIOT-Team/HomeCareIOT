from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import binomtest
out=Path(__file__).resolve().parent
old=out.parent/'offline_review'
def ci(k,n):
 if n==0:return np.nan,np.nan
 return tuple(binomtest(int(k),int(n)).proportion_ci(.95,method='exact'))
d=pd.read_csv(old/'control_rates.csv')
d[['low95','high95']]=[ci(k,n) for k,n in zip(d.correct,d.n)]
d.to_csv(out/'controls_ci.csv',index=False)
c=pd.read_csv(old/'challenge.csv').drop(columns=['alerts_per_hour'],errors='ignore')
c[['low95','high95']]=[ci(k,n) for k,n in zip(c.clips_with_alerts,c.clips)]
c.to_csv(old/'challenge.csv',index=False)
print(d.head(4).to_string(index=False));print(c.to_string(index=False))
w=pd.read_csv(old/'fall_windows.csv');loss=[]
for name,g in w[~w.usable].groupby('clip'):
 z=np.load(old/'poses'/(name+'.npz'));t=z['t'];ids=z['ids']
 for row in g.itertuples():
  i=np.argmin(abs(t-row.end));keep=(t>=t[i]-2-1e-8)&(t<=t[i])&(ids==ids[i])
  reason='absent endpoint' if ids[i]<0 else 'under 3 observations' if keep.sum()<3 else 'span under 0.55s' if np.ptp(t[keep])<.55 else 'other'
  loss.append((name,row.label,row.end,reason))
a=pd.DataFrame(loss,columns=['clip','label','end','reason']);a.to_csv(out/'old_loss.csv',index=False)
print(pd.crosstab(a.label,a.reason))
