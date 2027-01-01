from poses import *
from offline_review.fall_prep import weights
from sklearn.ensemble import RandomForestClassifier
from scipy.stats import binomtest,chi2
from collections import defaultdict
sizes=[320,480,640]
def intervals(g,k,n):
 a=int(g[k].sum());b=int(g[n].sum());lo,hi=binomtest(a,b).proportion_ci(method='exact')
 v=g.groupby('group')[[k,n]].sum().to_numpy()
 l=h=np.nan
 if len(v)>1:
  z=v[np.random.default_rng(42).integers(len(v),size=(5000,len(v)))].sum(1)
  l,h=np.quantile(z[:,0]/z[:,1],[.025,.975])
 return dict(clips=g.key.nunique(),subjects=len(v),numerator=a,denominator=b,rate=a/b,low95=lo,high95=hi,subject_low=l,subject_high=h)
def subgroups(d):
 yield 'overall',d
 for col in ['dataset','category']:
  yield from d.groupby(col)
def extract(size):
 rows=[];phases=[];empty=[]
 # Zero-based development indices reviewed before inspecting predictions.
 clear={'FALL_66':7,'FALL_78':2,'ADL4_17':3}
 for r in development().itertuples():
  with np.load(out/str(size)/(r.key+'.npz')) as z:
   tt=z['t8'];ok=z['usable'];sid=z['sid']
   seq=[(s,(box,c,k) if np.isfinite(c) else None) for s,box,c,k in zip(sid,z['b'],z['c'],z['k'])]
   for j in range(clear.get(r.key,0)):
    empty.append(dict(size=size,key=r.key,index=j,time=tt[j],boxes=z['n'][j]))
   for l,a,b in ast.literal_eval(r.intervals):
    if l in (1,2):
     ix=(tt>=a)&(tt<b)
     phases.append(dict(size=size,key=r.key,group=r.group,dataset=r.dataset,category=r.category,phase='fall' if l==1 else 'fallen',frames=ix.sum(),usable=ok[ix].sum()))
   rows.extend(vectors(r,z,'two_stage',seq))
 d=pd.DataFrame(rows);X=np.stack(d.pop('vector'))
 assert len(d)==11956 and np.isfinite(X).all()
 pd.DataFrame(empty).to_csv(out/f'empty{size}.csv',index=False)
 return d,X,pd.DataFrame(phases)
def benchmark(model,forest,r,size):
 # Streaming measurement, using the same vector generator and current fold.
 timer=[];results=[]
 with np.load(out/str(size)/(r.key+'.npz')) as z,zipfile.ZipFile(archive) as avi:
  times=z['t8'];source=decode(avi,r)
  def sequence():
   last=None;sid=0
   for i,t in enumerate(times):
    start=time.perf_counter()
    while True:
     ts,read=next(source)
     if ts+1e-6>=i/8:break
    assert abs(ts-t)<1e-5
    im=read()
    d,cont,_=detect(model,im,size,last,t)
    if d is not None:
     if not cont:sid+=1
     last=(t,d[0])
    timer.append(start)
    yield sid,d
  prior=None;last=-9;run=0
  for a in vectors(r,z,'two_stage',sequence()):
   score=forest.predict_proba(a['vector'][None])[0,1] if a['usable'] else np.nan
   if a['sid']!=prior or a['end']-last>.25:run=0
   run=run+1 if score>=.5 else 0
   fired=run==2;prior=a['sid'];last=a['end']
   ms=(time.perf_counter()-timer[-1])*1000
   results.append(dict(size=size,key=r.key,group=r.group,dataset=r.dataset,category=r.category,end=last,score=score,ms=ms,alert=fired))
  source.close()
 return results
def fit(size):
 d,X,p=extract(size)
 clips=development();d['fall_score']=np.nan;d['state_score']=np.nan
 logs=[];lat=[]
 model=model_for(size)
 for i,val in enumerate(sorted(d.group.unique())):
  tr=d[(d.group!=val)&d.usable&(d.label!='ignored')]
  test=d[(d.group==val)&d.usable]
  assert not set(tr.key)&set(test.key)
  for state in (False,True):
   if not state:
    a=tr[tr.label!='fallen'];y=a.label=='positive';w=weights(a);col='fall_score'
   else:
    a=tr;y=a.label=='fallen';col='state_score'
    # Equal binary mass, then equal subjects and clips within state.
    w=a.assign(y=y).groupby(['y','group','key']).end.transform('size').rdiv(1.)
    w/=a.assign(y=y).groupby(['y','group']).key.transform('nunique')
    w/=a.assign(y=y).groupby('y').group.transform('nunique')
    w*=len(a)/2
   assert np.isclose(w[y].sum(),w[~y].sum()) and (w>0).all()
   rf=RandomForestClassifier(n_estimators=150,min_samples_leaf=2,random_state=42,n_jobs=1)
   rf.fit(X[a.index],y,sample_weight=w)
   d.loc[test.index,col]=rf.predict_proba(X[test.index])[:,1]
   logs.append(dict(size=size,validation=val,model=col,train_subjects=a.group.nunique(),training_rows=len(a),positives=int(y.sum()),scored=len(test)))
   if not state:
    sample=['FallBackwardsS1','HopS10','FallSittingS3','FallForwardS4','FallLeftS5','WalkS7','FallRightS8',
            'FALL_02','FALL_08','ADL2_01','FALL_59','FALL_63','ADL4_17']
    for clip in clips[(clips.group==val)&clips.key.isin(sample)].itertuples():
     timing=benchmark(model,rf,clip,size)
     cached=d[d.key==clip.key].fall_score
     assert np.allclose(cached,[b['score'] for b in timing],equal_nan=True,atol=1e-5),clip.key
     lat.extend(timing)
  print(size,val,len(lat),flush=True)
 assert d.fall_score.notna().equals(d.usable)
 assert {q['key'] for q in lat}==set(sample)
 d.to_csv(out/f'scores{size}.csv',index=False)
 pd.DataFrame(logs).to_csv(out/f'folds{size}.csv',index=False)
 pd.DataFrame(lat).to_csv(out/f'latency{size}.csv',index=False)
 p.to_csv(out/f'phase{size}.csv',index=False)
def summary():
 cover=[];timing=[];empty=[]
 for size in sizes:
  for phase,g in pd.read_csv(out/f'phase{size}.csv').groupby('phase'):
   for name,s in subgroups(g):cover.append(dict(size=size,name=name,phase=phase,**intervals(s,'usable','frames')))
  d=pd.read_csv(out/f'latency{size}.csv')
  for name,s in subgroups(d):
   timing.append(dict(size=size,name=name,n=len(s),clips=s.key.nunique(),mean=s.ms.mean(),median=s.ms.median(),p95=s.ms.quantile(.95),over125=(s.ms>125).mean()))
  d=pd.read_csv(out/f'empty{size}.csv');k=d.boxes.sum();n=len(d)
  empty.append(dict(size=size,boxes=k,n=n,per1000=k*1000/n,lo=500*chi2.ppf(.025,2*k)/n if k else 0,hi=500*chi2.ppf(.975,2*(k+1))/n))
 for name,data in [('coverage',cover),('timing',timing),('empty',empty)]:
  pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
if __name__=='__main__':
 for s in sizes:fit(s)
 summary()
