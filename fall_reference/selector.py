from data import *
from collections import defaultdict
from adaptive_pose import affinity,AdaptiveTracker
from live_fall import LiveFallMonitor,pose_sample
from temporal_forest import features,NAMES
from experiments.recordable.endtime_coverage import label_at

def associate(dets,last,t):
 # Match strong candidates first. Only a close weak box can extend history.
 if last and t-last[0]<=.75:
  for weak in [False,True]:
   values=[]
   for d in dets:
    if (d[1]<.20)!=weak:continue
    value=affinity(last[1],d[0],weak)
    if value is not None:values.append((value+.15*d[1],d))
   if values:return max(values,key=lambda x:x[0])[1],True
 return max((d for d in dets if d[1]>=.20),key=lambda d:d[1],default=None),False

def checks():
 a=(np.array([10,10,90,140]),.75,None);b=(a[0]+3,.12,None);far=(a[0]+200,.18,None)
 assert associate([b],None,0)[0] is None
 assert associate([a,b],None,0)[0] is a
 assert associate([far],(0,a[0]),.25)[0] is None
 assert associate([b],(0,a[0]),.5)[0] is b
 assert associate([b],(0,a[0]),.76)[0] is None
 assert associate([a,b],(0,a[0]),.25)[0] is a

def tracks(z,proposals):
 tt=z['t8'];h=int(z['height']);count=z['count8'];conf=z['c8'];seg=z['segment8'];b=z['b8'];k=z['k8']
 by=defaultdict(list)
 for a in proposals:by[int(a[0])].append((a[1:5],a[5],a[6:].reshape(17,3)))
 old=AdaptiveTracker();monitor=LiveFallMonitor();prev=None
 last=None;sid=0
 seq={'part1':[],'two_stage':[],'adaptive':[]}
 for i,t in enumerate(tt):
  single=(b[i],conf[i],k[i]) if np.isfinite(conf[i]) else None
  ds=[single] if count[i]==1 and single is not None else by[i]
  seq['part1'].append((seg[i],single))
  found,cont=associate(ds,last,t)
  if found is not None:
   if not cont:sid+=1
   last=(t,found[0])
  seq['two_stage'].append((sid,found))
  monitor.prune(t)
  floor=.07 if any(q.confirmed and t-q.last_seen<=.55 for q in monitor.tracks.values()) else .20
  candidates=[d for d in ds if d[1]>=floor]
  poses=[pose_sample(bb,kk[:,:2],kk[:,2],h,t) for bb,cc,kk in candidates]
  ids=old.assign(monitor,poses,[d[1] for d in candidates],t)
  for j,identity in ids.items():monitor.update(identity,poses[j],float(candidates[j][1]),recovered=True)
  if ids:
   j=max(ids,key=lambda j:(ids[j]==prev,candidates[j][1]*np.prod(candidates[j][0][2:]-candidates[j][0][:2])))
   prev=ids[j];seq['adaptive'].append((prev,candidates[j]))
  else:seq['adaptive'].append((-1,None))
 return seq

def vectors(r,z,name,seq):
 tt=z['t8'];h=int(z['height']);w=int(z['width']);iv=ast.literal_eval(r.intervals)
 f=[(a,e) for l,a,e in iv if l==1];u=[(a,e) for l,a,e in iv if l==2]
 history=defaultdict(list)
 for i,(sid,d) in enumerate(seq):
  t=tt[i];label=label_at(t,f,u,.5)
  if d is not None:
   bb,c,k=d
   s=pose_sample(bb,k[:,:2],k[:,2],h,t)
   history[sid].append((t,bb,s))
  if t<2-1e-8:continue
  q=[a for a in history[sid] if t-a[0]<=2+1e-8] if d is not None else []
  x=features([a[2] for a in q if a[2] is not None]) if q and s is not None else None
  good=x is not None and np.isfinite(x).all()
  enough=len(q)>=3 and t-q[0][0]>=.55
  extra=np.zeros(5)
  if q:
   boxes=np.array([a[1] for a in q]);cx,cy=((boxes[:,:2]+boxes[:,2:])/2).T
   bw,bh=(boxes[:,2:]-boxes[:,:2]).T
   extra=[bw[-1]/max(1,bh[-1]),bh[-1]/h,cx[-1]/w,cy[-1]/h,max(np.diff(cy)/np.diff([a[0] for a in q]),default=0)/h]
  v=np.r_[x if good else np.zeros(len(NAMES)),extra,int(not good),int(not q or s is None)]
  neg=next(({3:'sit_down',5:'lie_down',10:'kneeling',11:'kneeling'}[l] for l,a,e in iv if l in (3,5,10,11) and a<=t<e),'ordinary')
  yield dict(key=r.key,clip_id=r.dataset+'/'+r.key,group=r.group,dataset=r.dataset,subject=r.subject,fall_type=r.fall_type,selector=name,end=t,label=label,negative=neg,usable=good or enough,pose=good,sid=sid,history=len(q),span=t-q[0][0] if q else 0,score=d[1] if d is not None else None,vector=v)

def run():
 checks();records=[]
 with np.load(out/'proposals.npz') as props:
  for r in development().itertuples():
   with np.load(root/f'part1/poses/{r.key}.npz') as z:
    for name,seq in tracks(z,props[r.key]).items():records.extend(vectors(r,z,name,seq))
 d=pd.DataFrame(records);x=np.stack(d.pop('vector'))
 assert np.isfinite(x).all()
 np.savez_compressed(out/'features.npz',X=x)
 d.to_csv(out/'windows.csv',index=False)
 old=pd.read_csv(root/'offline_review/fall_windows.csv')
 base=d[(d.selector=='part1')&(d.dataset=='GMDCSA24')].reset_index(drop=True)
 assert np.allclose(base.end,old.end) and (base.key==old['clip']).all()
 loss=base[old.usable&~base.usable&base.label.isin(['positive','fallen'])].copy()
 loss['reason']=np.where(loss.history==0,'weak',np.where(loss.history<3,'under_three','short_span'))
 weak=[]
 for row in loss.itertuples():
  with np.load(root/f'part1/poses/{row.key}.npz') as z:
   weak.append(z['best_conf8'][np.argmin(abs(z['t8']-row.end))])
 loss['best_conf']=weak
 assert loss.loc[loss.reason=='weak','best_conf'].between(.07,.2).all()
 for name in ['two_stage','adaptive']:
  c=d[(d.selector==name)&(d.dataset=='GMDCSA24')].reset_index(drop=True)
  loss[name]=c.usable
 loss.to_csv(out/'loss.csv',index=False)
 print(loss.groupby(['label','reason']).agg(n=('key','size'),recovered=('two_stage','sum')))
 a=d[d.label.isin(['positive','fallen'])]
 stats=a.groupby(['dataset','label','selector']).agg(n=('key','size'),usable=('usable','sum'),pose=('pose','sum'),clips=('key','nunique'),subjects=('group','nunique'))
 print(stats);stats.to_csv(out/'comparison.csv')
if __name__=='__main__':run()
