"""Read only completed predictions. No fitting of networks or test evaluation."""
import numpy as np,pandas as pd
from pathlib import Path
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
out=Path(__file__).resolve().parent
d=pd.read_csv(out/'folds.csv')
d=d.merge(pd.read_csv(out/'quality.csv'),on='video_name',validate='one_to_one')
assert len(d)==10409
labels=np.load('processed_skeletons/labels.npy',allow_pickle=True).astype(str)
y=pd.Index(labels).get_indexer(d.activity)
assert min(y)>=0
def metrics(a,b):
 cm=confusion_matrix(a,b,labels=range(31))
 n=cm.sum(1);tp=cm.diagonal()
 return np.array([(a==b).mean(),np.mean(2*tp/np.maximum(n+cm.sum(0),1)),np.mean(tp/np.maximum(n,1))])
P=np.zeros((len(d),3,31),np.float32)
for i in range(5):
 for j,v in enumerate([4,12,14]):
  z=np.load(out/f'fold{i}_v{v}.npz')
  assert np.array_equal(z['indices'],np.flatnonzero(d.fold==i)) and np.array_equal(z['classes'],labels)
  P[z['indices'],j]=z['prob']
assert np.allclose(P.sum(-1),1,atol=1e-5)
rows=[];weight_rows=[]
def blend(w):return sum(P[:,i]*a for i,a in enumerate(w))
def tune(mask,scope):
 best=None
 for a in range(21):
  for b in range(21-a):
   w=np.array([a,b,20-a-b])/20
   pred=blend(w).argmax(1)
   value=metrics(y[mask],pred[mask])[1]
   weight_rows.append([scope,*w,value])
   if best is None or value>best[0]:best=(value,w)
 return best[1]
cross=np.zeros((len(d),31))
for i in range(5):
 q=d.fold.values==i;cross[q]=blend(tune(~q,f'exclude_{i}'))[q]
w=tune(np.ones(len(d),bool),'all')
pd.DataFrame(weight_rows,columns=['scope','V4','V12','V14','macro_f1']).to_csv(out/'weight_search.csv',index=False)
for name,p in [('V4',P[:,0]),('V12',P[:,1]),('V14',P[:,2]),('refit_all',blend(w)),('crossfit_weights',cross)]:
 pred=p.argmax(1);d[name]=labels[pred]
 for i in [*range(5),'pooled']:
  q=np.ones(len(d),bool) if i=='pooled' else d.fold.values==i
  rows.append([name,i,q.sum(),*metrics(y[q],pred[q])])
scores=pd.DataFrame(rows,columns=['model','fold','clips','accuracy','macro_f1','mean_recall'])
scores.to_csv(out/'metrics.csv',index=False)
np.savez_compressed(out/'oof.npz',components=P,refit=blend(w),crossfit=cross,labels=labels)
pred=cross.argmax(1);d['correct']=pred==y
d.to_csv(out/'oof.csv',index=False)
cm=confusion_matrix(y,pred,labels=range(31))
pd.DataFrame(cm,index=labels,columns=labels).to_csv(out/'confusion.csv')
prec,rec,f1,support=precision_recall_fscore_support(y,pred,labels=range(31),zero_division=0)
d.groupby('camera').agg(clips=('correct','size'),subjects=('subject','nunique'),accuracy=('correct','mean')).to_csv(out/'views.csv')
report=[];errors=[];strata=[]
mobility={'Walk','Leave','Enter','Getup','Sitdown','Laydown'}
def factor(a,b):
 if any(support[list(labels).index(x)]<25 or d[d.activity==x].subject.nunique()<4 for x in (a,b)):return 'DATA'
 if {a,b}&{'WatchTV','Readbook','Eat.Snack','Eat.Attable','Enter','Leave','Walk','Sitdown','Getup','Laydown'}:return 'CONTEXT'
 return 'HAND/OBJECT'
for j,a in enumerate(labels):
 g=d[d.activity==a].copy();subjects=g.subject.nunique()
 status='UNTESTED' if len(g)==0 else 'DATA-LIMITED' if subjects<4 or len(g)<25 else 'RELIABLE' if min(prec[j],rec[j])>=.7 and f1[j]>=.75 and len(g)>=50 else 'UNCERTAIN'
 top=[]
 for k in np.argsort(-cm[j]):
  if j==k or cm[j,k]==0:continue
  b=labels[k];reason=factor(a,b)
  errors.append([a,b,cm[j,k],cm[j,k]/support[j],reason,cm[k,j],int(g[g.crossfit_weights==b].subject.nunique())])
  top.append(f'{b} {cm[j,k]} ({reason})')
  if len(top)==3:break
 for name,col in [('length','duration_s'),('motion','motion_per_s'),('instability','bone_cv')]:
  g[name]=np.where(g[col].isna(),'missing',np.where(g[col]<=g[col].median(),'lower','higher'))
 g['quality']=np.where(g.usable_frame_ratio<.8,'low','high')
 def gap(var):
  agg=g.groupby(var).correct.agg(['size','mean'])
  for key,row in agg.iterrows():strata.append([a,var,key,int(row['size']),row['mean']])
  ok=agg[agg['size']>=10]['mean']
  return round(ok.max()-ok.min(),4) if len(ok)>=2 else np.nan
 gap('motion')
 gap('instability')
 report.append([a,len(g),subjects,prec[j],rec[j],f1[j],status,' | '.join(top),gap('camera'),gap('length'),gap('quality'),g.num_frames.median(),(g.usable_frame_ratio<.8).mean()])
r=pd.DataFrame(report,columns=['activity','clips','subjects','precision','recall','f1','status','top_confusions','view_gap','duration_gap','pose_gap','median_frames','low_pose_fraction'])
r.to_csv(out/'classes.csv',index=False)
pair=[]
for a,b,count,fraction,reason,rev,subjects in errors:
 i,j=[list(labels).index(c) for c in (a,b)]
 def rate(p):
  return .5*((p[y==i,i]>p[y==i,j]).mean()+(p[y==j,j]>p[y==j,i]).mean())
 sk=rate(P[:,0]);en=rate(cross)
 pair.append([a,b,sk,en,(d.loc[d.activity==a,'V4']==b).sum(),support[j],sk<.65])
pd.DataFrame(pair,columns=['actual','alternative','pose_pair_balanced_accuracy','ensemble_pair_balanced_accuracy','pose_top1_errors_to_alternative','alternative_support','weak_pose_separation']).to_csv(out/'pair_evidence.csv',index=False)
pd.crosstab(d.activity,d.fold).to_csv(out/'fold_support.csv')
pd.DataFrame(errors,columns=['actual','predicted','clips','fraction','hypothesis','reverse_count','subjects']).to_csv(out/'confusions_top.csv',index=False)
pd.DataFrame(strata,columns=['activity','factor','group','clips','recall']).to_csv(out/'strata.csv',index=False)
print(scores[scores.fold=='pooled'].to_string(index=False),w)
print(r.sort_values('f1').iloc[:6,:7].to_string(index=False))
