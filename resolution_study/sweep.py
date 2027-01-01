from study import *
import itertools
from scipy.stats import binomtest
def alert_times(sequence,threshold,required,hold):
 hits=0;prev=None;last=-1;trigger=None;start=None;alerts=[]
 for t,sid,fall,fallen in sequence:
  if sid!=prev or t-last>.25:
   hits=0;trigger=start=None
  prev=sid;last=t
  if trigger is not None:
   if fallen>=.50:
    if start is None:start=t
    if t-start>=hold-1e-8:
     alerts.append(t);trigger=start=None
   elif start is not None or t-trigger>=1-1e-8:trigger=start=None
  hits=hits+1 if fall>=threshold else 0
  if hits==required and trigger is None:
   if hold:trigger=t
   else:alerts.append(t)
 return alerts
def check():
 seq=[(i/8,1,.7 if i<2 else .1,.9) for i in range(48)]
 assert alert_times(seq,.5,2,0)==[.125]
 assert alert_times(seq,.5,2,2)==[2.25]
 assert alert_times(seq,.5,2,5)==[5.25]
 assert not alert_times(seq[:42],.5,2,5)
 assert not alert_times([seq[0],(.125,2,.75,.6)],.5,2,0)
 assert not alert_times(seq[:10]+seq[14:],.5,2,2)
def sources(size):
 d=pd.read_csv(out/f'scores{size}.csv');rows=[]
 for r in development().itertuples():
  iv=ast.literal_eval(r.intervals)
  falls=[(a,b) for l,a,b in iv if l==1]
  assert len(falls)<=1
  tags=set(r.tags.split('|')) if pd.notna(r.tags) else set()
  for l,a,b in iv:
   if l==3:tags.add('sit_down')
   if l==5:tags.add('lie_down')
  rows.append((r,falls,sorted(tags or {'other'}),list(d.loc[d.key==r.key,['end','sid','fall_score','state_score']].itertuples(index=False,name=None))))
 return rows
def score(source,conf,n,hold):
 rows=[]
 for r,f,tags,seq in source:
  alerts=alert_times(seq,conf,n,hold)
  matched=next((v-f[0][0] for v in alerts if f and f[0][0]-1<=v<=f[0][1]+3),None)
  rows.append(dict(key=r.key,dataset=r.dataset,group=r.group,category=r.category,hit=int(matched is not None),delay=matched if matched is not None else np.nan,alerts=len(alerts),times=str(alerts),alarm=int(bool(alerts)),tags=tags,one=1))
 return pd.DataFrame(rows)
def groups(d):
 fall=d[d.category!='ADL'];neg=d[d.category=='ADL']
 return fall,neg,[('all',neg),*neg.explode('tags').groupby('tags')]
def delay(g):
 v=g.delay.dropna()
 return dict(median=v.median() if len(v) else np.nan,mean=v.mean(),p25=v.quantile(.25),p75=v.quantile(.75))
def run():
 check()
 rec=[];fa=[];rank=[];settings=[];detail=[]
 for size in sizes:
  results=score(sources(size),.5,2,0);results.to_csv(out/f'events{size}.csv',index=False)
  fall,neg,typed=groups(results)
  for name,g in subgroups(fall):
   rec.append(dict(size=size,name=name,**intervals(g,'hit','one'),**delay(g)))
  for name,g in typed:
   fa.append(dict(size=size,name=name,**intervals(g,'alarm','one'),alerts=g.alerts.sum(),per_clip=g.alerts.mean()))
  rank.append((-fall.hit.sum(),neg.alarm.sum(),size))
 pd.DataFrame(rec).to_csv(out/'recall.csv',index=False)
 pd.DataFrame(fa).to_csv(out/'false_alarms.csv',index=False)
 for _,_,size in sorted(rank)[:2]:
  source=sources(size)
  for score100,n,hold in itertools.product(range(10,96,5),[1,2,3],[0,2,3,5]):
   config=dict(size=size,threshold=score100/100,consecutive=n,confirmation=hold)
   results=score(source,score100/100,n,hold)
   fall,neg,typed=groups(results)
   row=dict(**config,hits=fall.hit.sum(),recall=fall.hit.mean(),alarm_clips=neg.alarm.sum(),alerts=neg.alerts.sum(),**delay(fall))
   for tag,g in typed:
    k=g.alarm.sum()
    detail.append(dict(**config,tag=tag,clips=len(g),affected=k,alerts=g.alerts.sum(),per_clip=g.alerts.mean(),fraction=k/len(g)))
    row[tag]=int(k)
    if tag=='sit_down':
     row['sit_fraction']=k/len(g);row['under5']=k/len(g)<.05
   settings.append(row)
 d=pd.DataFrame(settings)
 d['cost_pp']=0.
 for size,g in d.groupby('size'):
  v=g.query('threshold==0.5 and consecutive==2 and confirmation==0').iloc[0]
  d.loc[g.index,'cost_pp']=100*(v.recall-g.recall)
 d.to_csv(out/'sweep.csv',index=False)
 d[d.under5].to_csv(out/'under5.csv',index=False)
 pd.DataFrame(detail).to_csv(out/'sweep_types.csv',index=False)
 print(d[d.under5].sort_values(['hits','alarm_clips'],ascending=[False,True]).head(4).to_string())
if __name__=='__main__':run()
