"""Offline only. Default dry run. Explicit --fit produces research artifacts only."""
from pathlib import Path
import csv,json,re,sys,argparse
from collections import defaultdict
import numpy as np,pandas as pd
out=Path(__file__).resolve().parent
root=out.parent
sys.path.insert(0,str(root))
from experiments.recordable.endtime_coverage import label_at
from live_fall import pose_sample
from temporal_forest import features,NAMES
tags={'bending':r'\bbend','picking_up':r'\bpick','sleeping':r'\bsleep','push_ups':r'\bpush[- ]?up','kneeling':r'\bkneel','hopping':r'\bhop(?:ping|s)?\b'}
def inventory(include_up=False):
 ann=defaultdict(list)
 for r in csv.DictReader(open(root/'omnifall_labels/GMDCSA24.csv',encoding='utf-8-sig')):
  ann[r['path']].append((int(r['label']),float(r['start']),float(r['end'])))
 rows=[]
 for r in csv.DictReader(open(root/'outputs/fall_type_inventory/definition_review/clips.csv',encoding='utf-8-sig')):
  if r['interval_review_required']!='False':continue
  iv=ann[r['video_id']]
  assert sorted([[a,b] for k,a,b in iv if k==1])==sorted(json.loads(r['fall_intervals']))
  rows.append(dict(key=r['merged_id'],dataset='GMDCSA24',subject=r['subject'],camera=r['camera'],fall_type=r['fall_type'],intervals=iv,tags='',description=r['original_description']))
 assert len(rows)==70
 for s in range(1,5):
  for row in list(csv.reader(open(root/f'fall detection data1/Subject {s}/ADL.csv')))[1:]:
   n=Path(row[0]).stem;desc=row[4].strip()
   iv=ann[f'Subject_{s}/ADL/{n}']
   assert iv and all(k not in (1,2) for k,a,b in iv)
   rows.append(dict(key=f'ADL{s}_{n}',dataset='GMDCSA24',subject=str(s),camera='1',fall_type='ADL',intervals=iv,tags='|'.join(k for k,v in tags.items() if re.search(v,desc,re.I)),description=desc))
 assert len(rows)==151
 if include_up:
  for cam in '12':
   name='Subject1Activity1Trial1Camera'+cam
   iv=[(int(r['label']),float(r['start']),float(r['end'])) for r in csv.DictReader(open(root/'omnifall_labels/up_fall.csv')) if Path(r['path']).name==name]
   assert len(iv)==3
   rows.append(dict(key=name,dataset='UP-Fall',subject='1',camera=cam,fall_type='standing_forward',intervals=iv,tags='',description='Activity 1, trial 1'))
 return rows
def challenge(rows):
 report=[]
 for r in rows:
  if not r['tags']:continue
  z=np.load(out/'poses'/(r['key']+'.npz'))
  report.append(dict(clip=r['key'],subject=r['subject'],description=r['description'],tags=r['tags'],seconds=float(z['duration']),alerts=len(z['alerts']),alert_times=json.dumps(z['alerts'].tolist()),needs_annotation=True))
 d=pd.DataFrame(report);d.to_csv(out/'challenge_clips.csv',index=False)
 results=[]
 for tag in ['all',*tags]:
  g=d if tag=='all' else d[d.tags.str.split('|').apply(lambda x:tag in x)]
  sec=g.seconds.sum();n=g.alerts.sum()
  results.append(dict(tag=tag,clips=len(g),subjects=g.subject.nunique(),seconds=sec,clips_with_alerts=(g.alerts>0).sum(),alerts=n,alerts_per_clip=n/len(g) if len(g) else None,alerts_per_hour=n*3600/sec if sec else None))
 pd.DataFrame(results).to_csv(out/'challenge.csv',index=False)
def windows(rows):
 records=[];raw=[]
 for r in rows:
  z=np.load(out/'poses'/(r['key']+'.npz'));t,k,b,ids=[z[a] for a in ['t','k','b','ids']]
  assert np.all(np.diff(t)>0) and len(t)>0
  iv=r['intervals'];f=[(a,e) for l,a,e in iv if l==1];fallen=[(a,e) for l,a,e in iv if l==2]
  for i,end in enumerate(t):
   if end<2-1e-8:continue
   label=label_at(end,f,fallen,.5)
   hard={3:'sit_down',5:'lie_down',10:'kneeling',11:'kneeling'}
   neg=next((hard[l] for l,a,e in iv if l in hard and a<=end<e),'ordinary') if label=='negative' else ''
   records.append(dict(clip=r['key'],dataset=r['dataset'],subject=r['subject'],camera=r['camera'],end=end,label=label,negative=neg,fall_type=r['fall_type'],review_tags=r['tags']))
   take=(t>=end-2-1e-8)&(t<=end)&(ids==ids[i])&(ids>=0)
   raw.append((t[take],k[take],b[take],int(z['height'])))
 return pd.DataFrame(records),raw
def vector(raw,rng=None):
 times,k,boxes,h=raw
 poses=[]
 for t,p,b in zip(times,k,boxes):
  conf=p[:,2].copy()
  if rng is not None:conf[rng.random(len(conf))<.05]=0
  sample=pose_sample(b,p[:,:2],conf,h,t)
  if sample:poses.append(sample)
 if not poses or poses[-1].t!=times[-1]:return None
 return features(poses)
def weights(d):
 # Equal binary mass. Unknown positives retain ordinary clip weight.
 w=pd.Series(0.,index=d.index)
 for label in ('positive','negative'):
  part=d[d.label==label].copy()
  if part.empty:raise ValueError('Missing binary class')
  category='fall_type' if label=='positive' else 'negative'
  unknown=part[part.fall_type=='other/unknown'] if label=='positive' else part.iloc[:0]
  known=part.drop(unknown.index)
  frac=unknown.clip_id.nunique()/part.clip_id.nunique()
  for _,g in known.groupby(category):
   for _,dataset in g.groupby('dataset'):
    for _,s in dataset.groupby('subject'):
     for _,c in s.groupby('clip_id'):
      w.loc[c.index]=(1-frac)/known[category].nunique()/g.dataset.nunique()/dataset.subject.nunique()/s.clip_id.nunique()/len(c)
  for _,c in unknown.groupby('clip_id'):w.loc[c.index]=frac/unknown.clip_id.nunique()/len(c)
 return w*len(d)/2
def main():
 p=argparse.ArgumentParser();p.add_argument('--fit',action='store_true');p.add_argument('--keypoint-dropout',action='store_true');p.add_argument('--include-up',action='store_true')
 args=p.parse_args();rows=inventory(args.include_up);challenge(rows)
 d,raw=windows(rows);d['clip_id']=d.dataset+'/'+d['clip'];d['group']=d.dataset+'/'+d.subject
 X=np.array([x if (x:=vector(r)) is not None else np.full(len(NAMES),np.nan) for r in raw])
 d['usable']=np.isfinite(X).all(1)
 d.to_csv(out/'fall_windows.csv',index=False)
 results=[]
 groups=sorted(d.group.unique())
 for i,test in enumerate(groups):
  val=groups[(i+1)%len(groups)]
  tr=~d.group.isin([val,test]);eligible=tr & d.usable & d.label.isin(['positive','negative'])
  ix=d.index[eligible];x=X[ix].copy();y=(d.label.loc[ix]=='positive').astype(int).to_numpy()
  weight=weights(d.loc[ix]).to_numpy()
  if args.keypoint_dropout:
   rng=np.random.default_rng(42+i)
   for j,n in enumerate(ix):
    v=vector(raw[n],rng)
    if v is not None:x[j]=v
  assert len(set(y))==2 and np.all(weight>0) and np.isfinite(x).all()
  assert np.isclose(weight[y==0].sum(),weight[y==1].sum())
  for group in [test,val]:assert not set(d.loc[d.group==group,'clip_id'])&set(d.loc[ix,'clip_id'])
  results.append(dict(test=test,validation=val,training='|'.join(sorted(d.group[tr].unique())),train_rows=len(y),train_clips=d.clip_id.loc[ix].nunique(),train_subjects=d.group.loc[ix].nunique(),validation_windows=(d.group==val).sum(),test_windows=(d.group==test).sum(),train_ignored=(tr&(d.label=='ignored')).sum(),train_fallen=(tr&(d.label=='fallen')).sum(),dropout=args.keypoint_dropout,mirroring=False,fit=args.fit))
  if args.fit:
   from sklearn.ensemble import RandomForestClassifier
   import joblib
   model=RandomForestClassifier(n_estimators=150,min_samples_leaf=2,random_state=42,n_jobs=1).fit(x,y,sample_weight=weight)
   joblib.dump(model,out/f'research_fold_{i}.joblib')
 pd.DataFrame(results).to_csv(out/'dry_folds.csv' if not args.fit else out/'fit_folds.csv',index=False)
 print(len(rows),len(d),len(results),'fit',args.fit)
if __name__=='__main__':main()
