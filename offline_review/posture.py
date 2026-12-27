"""A5 matched six-way posture comparison then A4 external forced-class probe."""
from pathlib import Path
import json,os
import numpy as np,pandas as pd
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import accuracy_score,f1_score
out=Path(__file__).resolve().parent
def read(name):return np.load(out/'poses'/(name+'.npz'))
def convert(k):
 # right then left ankle, knee, hip, wrist, elbow, shoulder and facial center
 xy=np.where((k[:,:,2]>=.25)[...,None],k[:,:,:2],np.nan)
 head=xy[:,:5]
 center=np.nansum(head,1)/np.maximum(np.isfinite(head).sum(1),1)
 center[~np.isfinite(head).any(1)]=np.nan
 return np.concatenate([xy[:,[16,15,14,13,12,11,10,9,8,7,6,5]],center[:,None]],1)
def vector(x,hip,shoulder):
 ok=np.isfinite(x).all(2)
 keep=(ok.sum(1)>=5)&ok[:,hip].any(1)&ok[:,shoulder].any(1)
 x=x[keep]
 if len(x)<3:return None
 # Interpolate available observations in normalized time. Retain missing-joint mask.
 n,j,c=x.shape
 z=np.full((60,j,c),np.nan)
 for a in range(j):
  good=np.isfinite(x[:,a]).all(1)
  if good.any():
   for b in range(c):z[:,a,b]=np.interp(np.linspace(0,n-1,60),np.where(good)[0],x[good,a,b])
 root=np.nanmean(z[:,hip],1);torso=np.nanmean(z[:,shoulder],1)-root
 scale=max(float(np.median(np.linalg.norm(torso,axis=1))),1e-5)
 rel=(z-root[:,None])/scale
 # Gravity axis sign for 3D source is learned from training examples.
 trajectory=(root-root[0])/scale
 shape=np.nanmax(rel,1)-np.nanmin(rel,1)
 a=np.column_stack([np.nan_to_num(rel.reshape(60,-1)),trajectory,torso/scale,shape])
 return np.r_[a.reshape(6,10,-1).mean(1).ravel(),a.std(0),np.abs(np.diff(a,axis=0)).mean(0),np.isfinite(z[0,:,0])]
def extract(k,mode):
 if mode=='coco':return vector(np.where((k[:,:,2]>=.25)[...,None],k[:,:,:2],np.nan),[11,12],[5,6])
 return vector(convert(k),[4,5],[10,11])
def model(x,y):
 valid=[i for i,v in enumerate(x) if v is not None]
 return ExtraTreesClassifier(n_estimators=250,min_samples_leaf=2,random_state=42,n_jobs=2,class_weight='balanced').fit(np.stack([x[i] for i in valid]),np.array(y)[valid])
def predict(m,x):
 good=[i for i,v in enumerate(x) if v is not None];ans=np.full(len(x),'INSUFFICIENT',object)
 if good:ans[good]=m.predict(np.stack([x[i] for i in good]))
 return ans
def control():
 d=pd.read_csv(out/'posture_subset.csv');X={s:[] for s in ['coco','native3d','native2d','mapped2d']}
 checks=[]
 for name in d.video_name:
  n=Path(name).stem
  j=json.load(open('toyota_datasets/trimmed/toyota_smarthome_skeleton/json/'+n+'.json'))['frames']
  p=[max(f,key=lambda a:a['cumscore']) for f in j if f]
  for c in (2,3):
   raw=np.array([v[f'pose{c}d'] for v in p]).reshape(-1,c,13).transpose(0,2,1)
   X[f'native{c}d'].append(vector(raw,[4,5],[10,11]))
  z=read(n)
  for key in ['coco','mapped2d']:X[key].append(extract(z['k'],key))
  for t,k in zip(z['t'],z['k']):
   i=round(t*len(j)/float(z['duration']))
   if i>=len(j) or not j[i]:continue
   a=np.array(max(j[i],key=lambda b:b['cumscore'])['pose2d']).reshape(2,13).T
   b=convert(k[None])[0]
   for q in range(12):
    if np.isfinite(b[[q,q^1]]).all():checks.append((q,np.linalg.norm(a[q]-b[q]),np.linalg.norm(a[q]-b[q^1])))
 pd.DataFrame(checks,columns=['joint','matched_px','swapped_px']).groupby('joint').median().to_csv(out/'joint_check.csv')
 for s in d.subject.unique():
  train=np.where(d.subject!=s)[0];test=np.where(d.subject==s)[0]
  for mode in ('coco','native3d','native2d'):
   m=model([X[mode][i] for i in train],d.activity.iloc[train])
   for key in ([mode,'mapped2d'] if mode=='native2d' else [mode]):
    d.loc[test,key]=predict(m,[X[key][i] for i in test])
 d.to_csv(out/'controls.csv',index=False)
 rr=[]
 for c in ['all',*sorted(d.activity.unique())]:
  a=d if c=='all' else d[d.activity==c]
  for mode in X:
   rr.append(dict(activity=c,mode=mode,n=len(a),subjects=a.subject.nunique(),correct=int((a[mode]==a.activity).sum()),abstain=int((a[mode]=='INSUFFICIENT').sum()),accuracy=(a[mode]==a.activity).mean()))
 pd.DataFrame(rr).to_csv(out/'control_rates.csv',index=False)
 print(pd.DataFrame(rr).pivot(index='activity',columns='mode',values='accuracy'))
 return {s:model(X[s],d.activity) for s in ['coco','native2d']}
def external(models):
 from fall_prep import inventory
 rows=[];features={'coco':[],'native2d':[]}
 for r in inventory(include_up=True):
  z=read(r['key'])
  for label,a,b in r['intervals']:
   if label not in (1,2,3,5):continue
   if label in (3,5) and r['fall_type']!='ADL':continue
   mask=(z['t']>=a)&(z['t']<b)
   for mode in features:features[mode].append(extract(z['k'][mask],mode))
   rows.append(dict(dataset=r['dataset'],clip=r['key'],subject=r['subject'],phase={1:'fall',2:'fallen',3:'sit_down',5:'lie_down'}[label],start=a,end=b,frames=int(mask.sum())))
 d=pd.DataFrame(rows)
 for mode in models:d[mode]=predict(models[mode],features[mode])
 d.rename(columns={'native2d':'mapped2d'},inplace=True)
 d.to_csv(out/'segments.csv',index=False)
 for mode in ['coco','mapped2d']:
  table=pd.crosstab([d.dataset,d.phase],d[mode]);table.to_csv(out/(mode+'_segments.csv'));print(table.to_string())
if __name__=='__main__':
 import sys
 m=control()
 if '--external' in sys.argv:external(m)
