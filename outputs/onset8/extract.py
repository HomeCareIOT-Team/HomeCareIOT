"""Fresh 8 Hz pose-onset audit. Writes only audit outputs."""
import sys,csv,json,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import cv2,numpy as np,torch
from ultralytics import YOLO
from adaptive_pose import AdaptiveTracker
from live_fall import LiveFallMonitor,pose_sample
OUT=Path(__file__).resolve().parent

def estimate(t,hip,angle,height,ids,margin=15):
 valid=np.isfinite(hip)&np.isfinite(angle)
 base=(t<=.625)&valid
 if base.sum()<5:return dict(status='insufficient_baseline')
 bidx=np.where(base)[0]
 if len(set(ids[base]))!=1 or t[bidx[-1]]-t[bidx[0]]<.49:return dict(status='unstable_identity_baseline')
 bh=float(np.median(hip[base]));ba=float(np.median(angle[base]));scale=float(np.median(height[base]))
 info=dict(baseline_hip=bh,baseline_angle=ba,baseline_height=scale)
 if np.ptp(angle[base])>10 or np.ptp(hip[base])/scale>.05:return dict(status='moving_baseline',**info)
 key=ids[bidx[0]]
 deviation=(abs(angle-ba)>=margin)|(abs(hip-bh)/scale>=.10)
 for i in np.where((t>.625)&deviation&valid&(ids==key))[0]:
  j=np.searchsorted(t,t[i]+.5-1e-6)
  if j>=len(t):continue
  sl=slice(i,j+1)
  if np.all(valid[sl]&deviation[sl]&(ids[sl]==key)) and np.max(np.diff(t[sl]))<=.20:
   return dict(status='estimated',onset=float(t[i]),confirmed_at=float(t[j]),**info)
 return dict(status='no_sustained_deviation',**info)

def run(row):
 torch.set_num_threads(2);cv2.setNumThreads(1)
 path=ROOT/'fall detection data1/FALL MERGED'/(row['merged_id'].split('_')[1]+'.mp4')
 assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
 model=YOLO(str(ROOT/'routine_notebooks/yolo11n-pose320_ncnn_model'),task='pose')
 tracker=AdaptiveTracker();monitor=LiveFallMonitor()
 cap=cv2.VideoCapture(str(path));due=0.;trace=[];last=-1.;origin=None;index=-1;primary=None
 while True:
  ok,im=cap.read();index+=1
  if not ok:break
  stamp=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
  if origin is None:origin=stamp
  stamp-=origin
  assert stamp>last;last=stamp
  if stamp+1e-6<due:continue
  due+=.125
  monitor.prune(stamp)
  res=tracker.predict(model,im,stamp,monitor,.20,320)
  assert tuple(model.predictor.imgsz)==(320,320)
  people=[]
  for b,score,key,xy,pc in zip(res.boxes.xyxy.tolist(),res.boxes.conf.tolist(),res.boxes.id.tolist() if res.boxes.id is not None else [],res.keypoints.xy.tolist(),res.keypoints.conf.tolist()):
   sample=pose_sample(b,xy,pc,im.shape[0],stamp)
   if sample is None:continue
   accepted,_,_=monitor.update(int(key),sample,score,recovered=True)
   people.append((score*(b[2]-b[0])*(b[3]-b[1]),int(key),sample,accepted))
  if primary is None and people:primary=max(people,key=lambda x:x[0])[1]
  p=next((p for p in people if p[1]==primary),None)
  trace.append(dict(time=stamp,source_index=index,track_id=primary if p else -1,hip=p[2].hip_y if p else np.nan,angle=p[2].tilt if p else np.nan,height=p[2].height if p else np.nan,usable=int(p is not None)))
 cap.release()
 cols={k:np.array([r[k] for r in trace]) for k in trace[0]}
 np.savez_compressed(OUT/(row['merged_id']+'.npz'),**cols)
 e=estimate(cols['time'],cols['hip'],cols['angle'],cols['height'],cols['track_id'])
 fs=json.loads(row['fall_intervals'])[0][0]
 e.update(video_id=row['video_id'],merged_id=row['merged_id'],subject=row['subject'],fall_type=row['fall_type'],held=row['interval_review_required'],omnifall_start=fs,delta=e.get('onset',np.nan)-fs,frames=len(trace),usable_frames=sum(cols['usable']),sample_gap_max=float(np.diff(cols['time']).max()))
 print(row['merged_id'],e['status'],e['delta'],flush=True)
 (OUT/(row['merged_id']+'.json')).write_text(json.dumps(e,default=lambda x:int(x)))
 return e

if __name__=='__main__':
 rows=list(csv.DictReader((ROOT/'outputs/fall_type_inventory/definition_review/clips.csv').open(encoding='utf-8-sig')))
 rows=[r for r in rows if r['review_category']!='c_missing_unmatched']
 assert len(rows)==76
 with ProcessPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,rows))
 keys=list(dict.fromkeys(k for r in results for k in r))
 with (OUT/'onsets.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(results)
