"""Five grouped folds, fixed budgets. Rebuild from architecture only."""
from pathlib import Path
import os,time,json,zipfile
os.environ['TF_CPP_MIN_LOG_LEVEL']='2'
os.environ['TF_NUM_INTRAOP_THREADS']='6'
os.environ['TF_NUM_INTEROP_THREADS']='2'
import numpy as np,pandas as pd
from sklearn.model_selection import GroupKFold
out=Path(__file__).resolve().parent
nb=Path('routine_notebooks/outputs')
d=pd.read_csv('toyota_clean_metadata.csv')
d['subject']=d.video_name.str.extract('_p([0-9]+)_')[0]
d['camera']=d.video_name.str.extract('_c([0-9]+)')[0]
dev=d.subject.isin('03 04 06 07 09 12 13 15 17 19 25'.split())
excluded=d.usable_frames.lt(10)
labels=np.load('processed_skeletons/labels.npy',allow_pickle=True).astype(str)
pd.crosstab(d.activity[excluded],np.where(dev[excluded],'development','test')).reindex(labels,fill_value=0).to_csv(out/'excluded.csv')
ix=np.where(dev & ~excluded)[0]
assert len(ix)==10409 and excluded.sum()==181
d=d.iloc[ix].copy().reset_index(drop=True)
y=np.load('processed_skeletons/y.npy')[ix].astype('int32').reshape(-1)
assert np.array_equal(labels[y],d.activity)
X=np.load('processed_skeletons/X_60_axis_blocks.npy',mmap_mode='r')[ix].astype('float32')
X=np.concatenate([X,np.diff(X,axis=1,prepend=X[:,:1])],axis=-1)
obj=nb/'activity_v8_temporal_interaction'
assert np.array_equal(np.load(obj/'temporal_object_video_names.npy',allow_pickle=True)[ix],d.video_name)
O=np.load(obj/'temporal_object_interaction_features.npy',mmap_mode='r')[ix].astype('float32')
assert np.isfinite(X).all() and np.isfinite(O).all()
families=pd.read_csv(nb/'activity_v14_hierarchical/class_counts.csv').set_index('activity').loc[labels].family
F=pd.Categorical(families).codes[y].astype('int32')
for i,(tr,va) in enumerate(GroupKFold(5).split(d,y,d.subject)):
 d.loc[va,'fold']=i
 assert not set(d.subject[tr])&set(d.subject[va])
d.fold=d.fold.astype(int)
d.drop(columns='json_path').to_csv(out/'folds.csv',index=False)
import tensorflow as tf
from tensorflow import keras
for i in range(5):
 tr=np.where(d.fold!=i)[0];va=np.where(d.fold==i)[0]
 for v,epochs in [(4,45),(12,44),(14,42)]:
  dest=out/f'fold{i}_v{v}.npz'
  if dest.exists():continue
  keras.backend.clear_session()
  keras.utils.set_random_seed(42)
  cfg=json.loads(zipfile.ZipFile(next(nb.glob(f'activity_v{v}*/best*.keras'))).read('config.json'))
  cfg.pop('compile_config',None)
  model=keras.models.model_from_json(json.dumps(cfg))
  if v!=4:model.get_layer('pose_normalization').adapt(X[tr])
  def data(idx):return X[idx] if v==4 else [X[idx],O[idx]]
  loss='sparse_categorical_crossentropy'
  kw=dict(loss={'activity':loss,'family':loss},loss_weights={'activity':1.,'family':.3}) if v==14 else dict(loss=loss)
  model.compile(optimizer=keras.optimizers.Adam(.0003,clipnorm=1.),**kw)
  yy=y[tr];counts=np.bincount(yy,minlength=31)
  w=1/np.sqrt(np.maximum(counts,1));w=(w[yy]/w[yy].mean()).astype('float32')
  if v==14:w={'activity':w,'family':np.ones_like(w)};yy={'activity':yy,'family':F[tr]}
  start=time.time()
  class Log(keras.callbacks.Callback):
   def on_epoch_end(self,epoch,logs=None):
    with (out/'progress.csv').open('a') as f:print(i,v,epoch+1,round(time.time()-start,2),logs['loss'],sep=',',file=f)
  print(i,v,len(tr),len(va),flush=True)
  model.fit(data(tr),yy,sample_weight=w,batch_size=32,epochs=epochs,verbose=0,callbacks=[Log(),keras.callbacks.LearningRateScheduler(lambda e: .0003 if e<20 else .00015 if e<30 else .00005)])
  p=model.predict(data(va),verbose=0)
  if v==14:p=p['activity']
  assert np.isfinite(p).all()
  np.savez_compressed(dest,indices=va,prob=p,classes=labels)
