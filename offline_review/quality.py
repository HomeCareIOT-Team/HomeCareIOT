"""Training subjects only. Relative motion and apparent bone-length instability proxies."""
import numpy as np,pandas as pd,struct
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
out=Path(__file__).resolve().parent
d=pd.read_csv(out/'folds.csv')
orig=pd.read_csv('toyota_clean_metadata.csv').set_index('video_name')
ix=orig.index.get_indexer(d.video_name)
assert min(ix)>=0
def seconds(name):
 path=Path('toyota_datasets/trimmed/toyota_smarthome_mp4/mp4')/name
 if not path.exists():return np.nan
 with path.open('rb') as f:
  while True:
   h=f.read(8)
   if len(h)<8:return np.nan
   size,kind=struct.unpack('>I4s',h)
   if kind==b'moov':
    buf=f.read(512);a=buf.find(b'mvhd')
    if a<0:return np.nan
    if buf[a+4]==0:scale,n=struct.unpack_from('>II',buf,a+16)
    else:scale,n=struct.unpack_from('>IQ',buf,a+24)
    return n/scale if scale else np.nan
   if size==1:f.seek(struct.unpack('>Q',f.read(8))[0]-16,1)
   elif size>=8:f.seek(size-8,1)
   else:return np.nan
with ThreadPoolExecutor(4) as pool:dur=np.asarray(list(pool.map(seconds,d.video_name)))
print(np.isfinite(dur).sum(),np.nanpercentile(d.num_frames/dur,[1,50,99]))
x=np.load('processed_skeletons/X_60_axis_blocks.npy',mmap_mode='r')[ix]
bones=np.linalg.norm(x[:,:,[0,1,2,3,6,7,8,9]]-x[:,:,[2,3,4,5,8,9,10,11]],axis=-1)
instability=np.median(bones.std(1)/np.maximum(bones.mean(1),1e-6),1)
motion=np.linalg.norm(np.diff(x,axis=1),axis=-1).mean(2).sum(1)/np.maximum(dur,1e-6)
pd.DataFrame(dict(video_name=d.video_name,duration_s=dur,motion_per_s=motion,bone_cv=instability)).to_csv(out/'quality.csv',index=False)
