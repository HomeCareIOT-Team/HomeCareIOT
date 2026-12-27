"""Offline pose cache for audits. Reads only dataset media."""
from pathlib import Path
import sys,csv,json,re,hashlib
import cv2,numpy as np,pandas as pd
out=Path(__file__).resolve().parent
root=out.parent
sys.path[:0]=[str(root),str(root/'experiments/recordable')]
from session import Pipeline
from upfall_batch import infer,select,REGIONS
from upfall_trial import read_zip
from live_fall import LiveFallMonitor
from adaptive_pose import AdaptiveTracker
from window_fall import RollingForest
cv2.setNumThreads(1)
engine=Pipeline()
cache=out/'poses'
cache.mkdir(exist_ok=True)
def extract(path,name,toyota=False):
 dest=cache/(name+'.npz')
 if dest.exists():return
 engine.tracker=AdaptiveTracker();engine.monitor=LiveFallMonitor();engine.forest=RollingForest.load(engine.classifier)
 if path.suffix=='.zip':
  info,frames=read_zip(path,8);source=zip(info['time'],frames);duration=info['source_time'][-1]
 else:
  cap=cv2.VideoCapture(str(path))
  assert cap.isOpened(),path
  fps=cap.get(5);duration=cap.get(7)/fps
  def stream():
   due=0
   while cap.grab():
    t=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
    if t+1e-6<due:continue
    due+=.125
    ok,im=cap.retrieve()
    assert ok
    yield t,im
  source=stream()
 tt=[];keys=[];boxes=[];ids=[];alerts=[];prev=None
 for t,im in source:
  h,w=im.shape[:2];key=-1;box=np.full(4,np.nan);kp=np.full((17,3),np.nan)
  if toyota or path.suffix=='.zip':
   candidate=select(infer(engine.model,im),None,im.shape,REGIONS.get(name))
   if candidate is not None:box,_,kp=candidate;key=0
  else:
   people=engine.process(im,t)
   alerts.extend(t for p in people if p['alert'])
   if people:
    p=max(people,key=lambda p:(p['subject_id']==prev,p['confidence']*np.prod(np.subtract(p['box'][2:],p['box'][:2]))))
    key=prev=p['subject_id'];box=p['box'];kp=np.column_stack([p['keypoints'],p['keypoint_confidences']])
  tt.append(t);keys.append(kp);boxes.append(box);ids.append(key)
 if path.suffix!='.zip':
  cap.release()
  assert tt and abs(tt[-1]-duration)<.30,(name,len(tt),duration,tt[-1:])
 assert np.all(np.diff(tt)>0)
 np.savez_compressed(dest,t=tt,k=keys,b=boxes,ids=ids,alerts=alerts,duration=duration,width=w,height=h)
 print(name,len(tt),flush=True)
if __name__=='__main__':
 d=pd.read_csv(out/'folds.csv')
 activities=['Walk','Sitdown','Getup','Laydown','Enter','Leave']
 selected=pd.concat([g.sample(min(6,len(g)),random_state=42) for _,g in d[d.activity.isin(activities)&d.subject.isin([3,9,12,15,17,25])].groupby(['subject','activity'])])
 selected.to_csv(out/'posture_subset.csv',index=False)
 for name in selected.video_name:extract(root/'toyota_datasets/trimmed/toyota_smarthome_mp4/mp4'/name,Path(name).stem,True)
 for s in range(1,5):
  for f in sorted((root/f'fall detection data1/Subject {s}/ADL').glob('*.mp4')):extract(f,f'ADL{s}_{f.stem}')
 for r in csv.DictReader(open(root/'outputs/fall_type_inventory/definition_review/clips.csv',encoding='utf-8-sig')):
  if r['interval_review_required']=='False':extract(root/'fall detection data1/FALL MERGED'/(r['merged_id'][5:]+'.mp4'),r['merged_id'])
 for name in REGIONS:extract(Path.home()/'Downloads'/(name+'.zip'),name)
