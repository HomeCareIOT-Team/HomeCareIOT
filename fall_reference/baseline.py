"""Reference LOSO only. No weights are saved."""
from data import *
from coverage import estimate
from offline_review.fall_prep import weights
from sklearn.ensemble import RandomForestClassifier
sys.path.insert(0,str(root/'experiments/recordable'))
from events import match
def run():
 clips=development()
 d=pd.read_csv(out/'windows.csv');X=np.load(out/'features.npz')['X']
 assert set(d.key)==set(clips.key) and set(d.group)==set(clips.group)
 folds=[];events=[];preds=[]
 for val in sorted(d.group.unique()):
  train=d[d.group!=val]
  # Pre-specified criterion, no event-score tuning or test-subject selection.
  part=train[train.label.isin(['positive','fallen'])]
  coverage=part.groupby(['selector','dataset','label']).usable.mean().groupby('selector').mean()
  name=coverage.idxmax()
  tr=train[(train.selector==name)&train.usable&train.label.isin(['positive','negative'])]
  test=d[(d.group==val)&(d.selector==name)]
  assert set(tr.group).isdisjoint(test.group) and not set(tr.key)&set(test.key)
  y=tr.label.eq('positive');weight=weights(tr)
  assert np.isclose(weight[y].sum(),weight[~y].sum()) and (weight>0).all()
  forest=RandomForestClassifier(n_estimators=150,min_samples_leaf=2,random_state=42,n_jobs=1)
  forest.fit(X[tr.index],y,sample_weight=weight)
  p=pd.Series(np.nan,index=test.index)
  good=test.index[test.usable];p.loc[good]=forest.predict_proba(X[good])[:,1]
  folds.append(dict(validation=val,selector=name,training=len(tr),positive=y.sum(),test_windows=len(test),scored=len(good),**coverage.to_dict()))
  for r in clips[clips.group==val].itertuples():
   rows=test[test.key==r.key];assert len(rows)
   alerts=[];hits=0;prior=None;last=-np.inf
   for a in rows.itertuples():
    prob=p.at[a.Index]
    if a.sid!=prior or a.end-last>.25:hits=0
    hits=hits+1 if prob>=.5 else 0
    fired=hits==2
    if fired:alerts.append(a.end)
    prior=a.sid;last=a.end
    preds.append([r.key,val,a.end,prob,fired])
   f=[(a,b) for l,a,b in ast.literal_eval(r.intervals) if l==1]
   pairs,_=match(f,alerts)
   assert len(f)<=1
   events.append(dict(key=r.key,subject=val,category=r.category,dataset=r.dataset,tags=r.tags,description=r.description,frames=1,hit=int(bool(pairs)),alarm=int(bool(alerts)),alerts=len(alerts),times=str(alerts),delay=pairs[0]['delay'] if pairs else np.nan,scored=int(rows.usable.sum())))
  print(val,name,len(tr))
 pd.DataFrame(preds,columns=['key','validation','end','probability','alert']).to_csv(out/'oof.csv',index=False)
 pd.DataFrame(folds).to_csv(out/'folds.csv',index=False)
 a=pd.DataFrame(events);assert a.key.nunique()==len(a)==221
 a.to_csv(out/'events.csv',index=False)
 fall=a[a.category!='ADL'];adl=a[a.category=='ADL'].copy()
 results=[]
 for name,s in [('all',fall),*fall.groupby('dataset'),*fall.groupby('category')]:
  results.append(dict(category=name,**estimate(s,'hit'),median_delay=s.delay.median() if s.hit.sum() else None,mean_delay=s.delay.mean(),q25=s.delay.quantile(.25),q75=s.delay.quantile(.75)))
 pd.DataFrame(results).to_csv(out/'recall.csv',index=False)
 # Supplement explicit whole-clip tags only with labeled ADL transitions.
 labels={r.key:{l for l,b,e in ast.literal_eval(r.intervals)} for r in clips.itertuples()}
 def tags(r):
  items=set(str(r.tags).split('|')) if pd.notna(r.tags) else set()
  if 3 in labels[r.key]:items.add('sit_down')
  if 5 in labels[r.key]:items.add('lie_down')
  return sorted(items or {'other'})
 adl['type']=adl.apply(tags,axis=1)
 neg=[]
 for name,s in [('all',adl),*adl.explode('type').groupby('type')]:
  neg.append(dict(category=name,**estimate(s,'alarm'),alerts=s.alerts.sum(),alerts_per_clip=s.alerts.mean(),no_score=(s.scored==0).sum()))
 pd.DataFrame(neg).to_csv(out/'false_alarms.csv',index=False)
if __name__=='__main__':run()
