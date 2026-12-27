"""Read cached poses. The only write target is this offline directory."""
from extract import *
from outputs.onset8.extract import estimate
from offline_review.fall_prep import weights,label_at,features,NAMES
from scipy.stats import binomtest
sys.path.insert(0,str(root/'experiments/recordable'))
from events import match
from live_fall import LiveFallMonitor
from window_fall import RollingForest
P='UP-Fall'
C='CAUCAFall'
G='GMDCSA24'
final={C+'/'+str(i) for i in (2,6,9)}
def manifest():
 gm=pd.read_csv(root/'outputs/fall_type_inventory/definition_review/clips.csv').set_index('merged_id')
 rows=records()
 for r in rows:
  key=r['key'];ds=r['dataset'];a=r['description']
  if ds==C and a.startswith('Fall'):
   d={'Fall left':'sideways','Fall right':'sideways','Fall forward':'forward','Fall backwards':'backward','Fall sitting':'unknown'}[a]
   r.update(direction=d,start_posture='unknown' if d=='unknown' else 'standing',fall_type='other/unknown' if d=='unknown' else 'standing_'+d)
  if ds==G and key.startswith('FALL'):
   r.update(gm.loc[key,['start_posture','direction']].to_dict())
  if ds==P:r.update(start_posture='standing',direction='forward')
  g=ds+'/'+r['subject']
  r.update(group=g,split='pilot' if ds==P else 'reserve' if g in final else 'development',category='Fall sitting (unknown)' if a=='Fall sitting' else r['fall_type'])
  assert bool([x for x in r['intervals'] if x[0]==1])==(r['fall_type']!='ADL')
 pd.DataFrame(rows).to_csv(out/'manifest.csv',index=False)
 return rows
def save(data,name):
 d=pd.DataFrame(data);d.to_csv(out/(name+'.csv'),index=False);return d
def grouping(d):
 x=d[d.dataset!=P]
 for ds,g in list(d.groupby('dataset'))+[('Combined',x)]:
  for name,s in [('ALL',g),*g.groupby('category')]:yield dict(dataset=ds,category=name),s
def totals(d):
 return dict(clips=d.key.nunique(),subjects=d.loc[d.dataset!=P,'group'].nunique())
def audit():
 windows=[];motion=[];phases=[];lost=[];quality=[];events=[]
 for r in manifest():
  key=r['key'];z=np.load(cache/(key+'.npz'))
  meta={k:r[k] for k in ('key','dataset','category','group','fall_type','split','subject','tags')}
  iv=r['intervals'];f=[(a,b) for l,a,b in iv if l==1];u=[(a,b) for l,a,b in iv if l==2]
  for hz in (5,8):
   t,b,k,c,m,inter,seg,jump,bc,box=[z[p+str(hz)] for p in 't b k c pose_missing interpolated segment jump best_conf candidate'.split()]
   det=np.isfinite(c)
   assert (m|det).all() and not (det&inter).any()
   quality.append(dict(**meta,hz=hz,n=len(t),detections=det.sum(),usable=(~m).sum(),box_only=(det&m).sum(),interpolated=inter.sum(),jump=jump.sum(),segments=seg.max(),brightness=float(z['brightness'])))
   for phase,ivs in [('fall',f),('fallen',u)]:
    for a,e in ivs:
     take=(t>=a)&(t<e)
     phases.append(dict(**meta,hz=hz,phase=phase,n=take.sum(),det=det[take].sum(),pose=(~m[take]).sum(),box_only=(det&m&take).sum(),interpolated=inter[take].sum(),jump=jump[take].sum()))
     for i in np.flatnonzero(take&~det):
      lost.append(dict(**meta,hz=hz,phase=phase,time=t[i],best_conf=bc[i],candidate_xyxy=box[i].tolist() if np.isfinite(bc[i]) else 'none >=0.07',interpolated=inter[i]))
  h=int(z['height']);w=int(z['width'])
  samples=[pose_sample(bb,kk[:,:2],kk[:,2],h,tt) for bb,kk,tt in zip(b,k,t)]
  if f:
   assert len(f)==1
   est=estimate(t,*[np.array([getattr(s,attr,np.nan) for s in samples]) for attr in ('hip_y','tilt','height')],seg)
   delta=est.get('onset',np.nan)-f[0][0]
   issues=[]
   if f[0][0]<=.625:issues.append('fall starts inside baseline')
   ordered=sorted(iv,key=lambda x:x[1])
   for x,y in zip(ordered,ordered[1:]):
    if abs(y[1]-x[2])>.05:issues.append(f'label {x[0]} to {y[0]} gap {y[1]-x[2]:+.3f}s')
   if not u:issues.append('no fallen interval, following labels '+str([l for l,a,b in iv if a>=f[0][1]-.001]))
   elif abs(u[0][0]-f[0][1])>.1:issues.append('noncontiguous')
   if abs(delta)>1:issues.append('motion difference >1s')
   if f[0][1]>t[-1]+.2:issues.append('end beyond coverage')
   motion.append(dict(**meta,**est,start=f[0][0],end=f[0][1],offset=delta,review=' | '.join(issues)))
  monitor=LiveFallMonitor();forest=RollingForest.load(root/'fall_detection_output/fall_random_forest_live.npz')
  alerts=[]
  for i,end in enumerate(t):
   monitor.prune(end)
   if samples[i]:
    sid=int(seg[i]);_,alert,_=monitor.update(sid,samples[i],float(c[i]),recovered=True)
    if sid in monitor.tracks and monitor.tracks[sid].last_seen==end:
     _,alert,_=forest.update(sid,samples[i],alert)
     if alert:alerts.append(end)
   if end<2-1e-8:continue
   # Causal: do not use boxes interpolated from future frames.
   ix=np.where((t>=end-2-1e-8)&(t<=end)&(seg==seg[i])&det)[0]
   poses=[samples[j] for j in ix if samples[j]]
   x=features(poses) if samples[i] else None
   good=x is not None and np.isfinite(x).all()
   fallback=bool(det[i] and len(ix)>=3 and end-t[ix[0]]>=.55)
   extra=np.zeros(5)
   if len(ix):
    boxes=b[ix];cx,cy=((boxes[:,:2]+boxes[:,2:])/2).T
    bw,bh=(boxes[:,2:]-boxes[:,:2]).T
    extra=[bw[-1]/max(1,bh[-1]),bh[-1]/h,cx[-1]/w,cy[-1]/h,max(np.diff(cy)/np.diff(t[ix]),default=0)/h]
   vector=np.r_[x if good else np.zeros(len(NAMES)),extra,int(not good),int(m[i])]
   label=label_at(end,f,u,.5)
   hard={3:'sit_down',5:'lie_down',10:'kneeling',11:'kneeling'}
   neg=next((hard[l] for l,a,e in iv if l in hard and a<=end<e),'ordinary') if label=='negative' else ''
   windows.append(dict(**meta,clip_id=r['dataset']+'/'+key,end=end,label=label,wide=label_at(end,f,u,1),negative=neg,pose=good,usable=good or fallback,vector=vector))
  hits,extras=match(f,alerts)
  events.append(dict(**meta,n=len(f),hits=len(hits),delays=[x['delay'] for x in hits],alarm=bool(alerts)))
 smoke(pd.DataFrame(events))
 save(quality,'quality');save(lost,'lost')
 summarize(save(motion,'motion'),save(phases,'phases'))
 d=pd.DataFrame(windows);X=np.stack(d.pop('vector'));save(d,'windows')
 np.savez_compressed(out/'features.npz',X=X,names=[*NAMES,'box_aspect','box_height','center_x','center_y','max_down_speed','pose_vector_missing','pose_missing'])
 dry(d,X)
def smoke(d):
 assert len(match([(2,3)],[1])[0])==len(match([(2,3)],[6])[0])==1 and not match([(2,3)],[6.01])[0]
 for name,g in grouping(d):
  pos=g[g.n>0];neg=g[g.n==0]
  if len(pos):
   recall=pos.hits.sum()/pos.n.sum();counts=totals(pos);delays=sum(pos.delays.tolist(),[])
   assert 0<=recall<=1 and counts['clips'] and len(delays)==pos.hits.sum() and np.isfinite(delays).all()
   if delays:assert np.isfinite(np.mean(delays))
  if len(neg):
   ci=binomtest(int(neg.alarm.sum()),len(neg)).proportion_ci(.95,method='exact')
   assert ci.low<=neg.alarm.mean()<=ci.high
 print('Event matcher, delay, grouped counts and ADL exact CI smoke checks passed')

def limits(g,num,den):
 p=g.groupby('group')[[num,den]].sum().to_numpy()
 if len(p)<2:return [np.nan]*2
 v=p[np.random.default_rng(42).integers(len(p),size=(5000,len(p)))].sum(1)
 return np.quantile(v[:,0]/v[:,1],[.025,.975])
def summarize(m,p):
 hist=[];summary=[];rates=[]
 edges=np.r_[-np.inf,np.arange(-4,4.1,.5),np.inf]
 for name,g in grouping(m):
  s=g.dropna(subset=['offset']).assign(one=1)
  low,high=limits(s,'offset','one')
  summary.append(dict(**name,**totals(g),estimated=len(s),estimated_subjects=totals(s)['subjects'],mean=s.offset.mean(),sd=s.offset.std(),median=s.offset.median(),low=low,high=high))
  for a,b,n in zip(edges,edges[1:],np.histogram(s.offset,edges)[0]):hist.append(dict(**name,left=a,right=b,count=n))
 save(summary,'onset_summary');save(hist,'histogram')
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 fig,axes=plt.subplots((len(summary)+2)//3,3,figsize=(15,3*((len(summary)+2)//3)),layout='constrained')
 for ax in axes.flat:ax.set_visible(False)
 for ax,(name,g) in zip(axes.flat,grouping(m)):
  ax.set_visible(True);x=g.offset.dropna()
  ax.hist(x,bins=np.arange(-9,9.5,.5),color='#226779');ax.axvline(0,color='darkorange')
  ax.set_title(f"{name['dataset']} {name['category']} ({len(x)}/{len(g)})",fontsize=9)
  ax.set_xlabel('Motion minus label (s)')
 fig.savefig(out/'histogram.png',dpi=120);plt.close(fig)
 for (hz,phase),a in p.groupby(['hz','phase']):
  for name,g in grouping(a):
   l,h=limits(g,'det','n');lo,hi=limits(g,'pose','n')
   rates.append(dict(**name,**totals(g),hz=hz,phase=phase,frames=g.n.sum(),detected=g.det.sum(),usable=g.pose.sum(),det_rate=g.det.sum()/g.n.sum(),det_low=l,det_high=h,pose_rate=g.pose.sum()/g.n.sum(),pose_low=lo,pose_high=hi,box_only=g.box_only.sum(),interpolated=g.interpolated.sum(),jump=g.jump.sum()))
 save(rates,'coverage')
def dry(d,X):
 assert np.isfinite(X).all()
 counts=[]
 for band,column in [(.5,'label'),(1,'wide')]:
  for name,g in grouping(d):
   for label in ['positive','fallen','ignored','negative']:
    s=g[g[column]==label];v=s[s.usable]
    counts.append(dict(**name,band=band,label=label,n=len(s),**totals(s),pose=s.pose.sum(),with_box=len(v),usable_clips=v.key.nunique(),usable_subjects=totals(v)['subjects'],status='UNTESTED' if totals(v)['subjects']<4 else 'coverage only'))
 save(counts,'counts')
 neg=d[(d.label=='negative')&(d.dataset!=P)]
 hard=[]
 for ds,a in neg.groupby('dataset'):
  for source,column in [('interval','negative'),('clip only','tags')]:
   for k,g in a.groupby(column):
    if k:hard.append(dict(dataset=ds,source=source,tag=k,n=len(g),**totals(g)))
 save(hard,'negative_groups')
 for band,col in [(.5,'label'),(1,'wide')]:
  g=d[d.dataset!=P].copy()
  g['ready']=g.usable & g[col].eq('positive')
  table=g.groupby(['dataset','group','key','category'])[col].value_counts().unstack(fill_value=0)
  table['ready_positive']=g.groupby(['dataset','group','key','category']).ready.sum()
  table.to_csv(out/f'episodes_{band}.csv')
 old=pd.read_csv(root/'offline_review/fall_windows.csv')
 g=d[d.dataset==G].copy();g['tick']=g.end.round(6);old['tick']=old.end.round(6)
 merged=g.merge(old.rename(columns={'clip':'key','usable':'old'})[['key','tick','old']],on=['key','tick'],validate='one_to_one')
 assert len(merged)==len(old)==len(g)
 save([dict(label=l,n=len(s),original=s.old.sum(),new_pose=s.pose.sum(),new_total=s.usable.sum(),fallback_gain=(s.usable&~s.pose).sum(),old_lost_now_pose=(~s.old&s.pose).sum(),old_lost_now_box=(~s.old&~s.pose&s.usable).sum(),old_retained_now_lost=(s.old&~s.usable).sum()) for l,s in merged.groupby('label')],'recovery')
 a=d[d.split=='development'];folds=[]
 for val in sorted(a.group.unique()):
  tr=a[(a.group!=val)&a.usable&a.label.isin(['positive','negative'])]
  v=a[a.group==val]
  weight=weights(tr);y=tr.label=='positive'
  assert (weight>0).all() and np.isclose(weight[y].sum(),weight[~y].sum()) and y.nunique()==2
  assert set(tr.group).isdisjoint(final|{val}) and set(tr.clip_id).isdisjoint(v.clip_id)
  folds.append(dict(validation=val,train_windows=len(tr),train_clips=tr.key.nunique(),train_subjects=tr.group.nunique(),validation_windows=len(v),fit=False,mirroring=False))
 save(folds,'dry_run')
 clips=d.drop_duplicates('key')
 assert len(clips)==253
 pd.crosstab([clips.split,clips.group],clips.category).to_csv(out/'folds.csv')
 print('Dry run passed. No fit.')
if __name__=='__main__':audit()

