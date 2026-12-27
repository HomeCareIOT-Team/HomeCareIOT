from data import *
from scipy.stats import binomtest
def estimate(d,metric,den='frames'):
 k=int(d[metric].sum());n=int(d[den].sum())
 lo,hi=binomtest(k,n).proportion_ci(.95,method='exact')
 a=d.groupby('subject')[[metric,den]].sum().to_numpy()
 cl=ch=np.nan
 if len(a)>1:
  v=a[np.random.default_rng(42).integers(len(a),size=(5000,len(a)))].sum(1)
  cl,ch=np.quantile(v[:,0]/v[:,1],[.025,.975])
 return dict(clips=d.key.nunique(),subjects=len(a),hits=k,n=n,rate=k/n,exact_low=lo,exact_high=hi,cluster_low=cl,cluster_high=ch)
def groups(d):
 yield 'all','all',d
 for col in ['lighting','category','visibility']:
  for k,s in d.groupby(col):yield col,k,s
 for (l,c),s in d.groupby(['lighting','category']):yield 'lighting x type',l+' / '+c,s
def run():
 dev=development()
 rows=[]
 for r in dev.itertuples():
  if r.dataset!='CAUCAFall' or r.fall_type=='ADL':continue
  with np.load(root/f'part1/poses/{r.key}.npz') as z:
   t=z['t8'];m=z['pose_missing8'];conf=z['c8']
   for l,a,b in ast.literal_eval(r.intervals):
    if l not in [1,2]:continue
    idx=(a<=t)&(t<b)
    rows.append(dict(key=r.key,subject=r.subject,lighting=r.lighting,phase='fall' if l==1 else 'fallen',frames=idx.sum(),usable=(~m&idx).sum(),detected=(np.isfinite(conf)&idx).sum()))
 p=pd.DataFrame(rows)
 pd.DataFrame([dict(phase=a,lighting=b,metric=m,**estimate(g,m)) for (a,b),g in p.groupby(['phase','lighting']) for m in ['usable','detected']]).to_csv(out/'lighting8.csv',index=False)
 gt=pd.read_csv(out/'boxes.csv')
 assert gt.valid.all() and set(gt.key)<=set(dev.key)
 edge=(gt.x1<=1)|(gt.y1<=1)|(gt.x2>=719)|(gt.y2>=479)
 gt['visibility']=np.select([gt.occlusion.eq(1),edge],['occlusion flagged','edge unflagged'],'interior unflagged')
 stats=[]
 for size in (320,416,480,640):
  res=pd.read_csv(out/f'iou{size}.csv')
  for floor,b in res.groupby('conf'):
   a=gt.merge(b,on=['key','frame'],validate='one_to_one')
   assert len(a)==len(gt)
   a['frames']=1;a['hit']=a.iou>=.5
   for phase,d in [('both',a),*a.groupby('phase')]:
    for group,name,s in groups(d):
     stats.append(dict(size=size,conf=floor,phase=phase,group=group,name=name,**estimate(s,'hit'),no_box=(s.detections==0).sum(),poor_overlap=((~s.hit)&(s.detections>0)).sum(),usable_hits=s.pose_hit.sum()))
 pd.DataFrame(stats).to_csv(out/'coverage.csv',index=False)
if __name__=='__main__':run()
