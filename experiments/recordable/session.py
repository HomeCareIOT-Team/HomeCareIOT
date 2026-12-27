"""Separate experimental runner. Live and replay call Pipeline.process unchanged."""
import sys,csv,json,time,hashlib,zipfile,argparse
from pathlib import Path
from collections import deque
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import cv2,numpy as np,torch
from ultralytics import YOLO
from adaptive_pose import AdaptiveTracker
from live_fall import LiveFallMonitor,pose_sample
from window_fall import RollingForest,window_features,FEATURE_NAMES

class Pipeline:
 def __init__(self):
  cv2.setNumThreads(1);torch.set_num_threads(2)
  self.weights=ROOT/'routine_notebooks/yolo11n-pose320_ncnn_model'
  self.classifier=ROOT/'fall_detection_output/fall_random_forest_live.npz'
  self.model=YOLO(str(self.weights),task='pose');self.monitor=LiveFallMonitor();self.tracker=AdaptiveTracker();self.forest=RollingForest.load(self.classifier)
 def process(self,frame,t):
  self.monitor.prune(t);result=self.tracker.predict(self.model,frame,t,self.monitor,.20,320)
  people=[]
  for box,score,key,xy,pc in zip(result.boxes.xyxy.tolist(),result.boxes.conf.tolist(),result.boxes.id.tolist() if result.boxes.id is not None else [],result.keypoints.xy.tolist(),result.keypoints.conf.tolist()):
   key=int(key);sample=pose_sample(box,xy,pc,frame.shape[0],t)
   row=dict(subject_id=key,box=box,confidence=score,keypoints=xy,keypoint_confidences=pc,pose_missing=sample is None,features=None,classifier_score=None,alert=False,alert_visible=False,stillness=None)
   if sample is not None:
    accepted,alert,reason=self.monitor.update(key,sample,score,recovered=True)
    if key in self.monitor.tracks and self.monitor.tracks[key].last_seen==t:
     probability,alert,reason=self.forest.update(key,sample,alert)
     row.update(classifier_score=probability,alert=alert,accepted=accepted,reason=reason)
     row['features']=window_features(self.forest.tracks[key].samples).tolist()
     row['alert_visible']=self.forest.alert_visible(key,t)
   people.append(row)
  return people

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def json_numpy(value):
 if isinstance(value,np.generic):return value.item()
 if isinstance(value,np.ndarray):return value.tolist()
 raise TypeError(f'Unsupported log value: {type(value).__name__}')

def signatures():
 paths=[ROOT/'fall_detection_output/fall_random_forest_live.npz',*[p for p in (ROOT/'routine_notebooks/yolo11n-pose320_ncnn_model').glob('*') if p.is_file()],ROOT/'adaptive_pose.py',ROOT/'live_fall.py',ROOT/'window_fall.py',Path(__file__)]
 return {str(p.relative_to(ROOT)):digest(p) for p in paths}

class Recorder:
 def __init__(self,directory):
  self.path=Path(directory);self.path.mkdir(parents=True,exist_ok=False)
  (self.path/'frames').mkdir();self.buffer=deque();self.writer=None;self.index=0;self.last_save=-100;self.next_save=None
  self.file=(self.path/'frames.csv').open('w',newline='');self.csv=csv.writer(self.file)
  self.csv.writerow(['index','timestamp_s','capture_wall_unix_s','loop_ms','pose_missing','people_json','image_sha256'])
  (self.path/'metadata.json').write_text(json.dumps(dict(signatures=signatures(),feature_names=FEATURE_NAMES,classifier='RollingForest',threshold=.5,stillness_enabled=False),indent=2))
 def append(self,frame,t,people,loop_ms):
  # Serialize before writing a frame, so invalid metadata cannot desync the log.
  people_json=json.dumps(people,allow_nan=False,default=json_numpy)
  file=self.path/'frames'/f'{self.index:08}.png';ok=cv2.imwrite(str(file),frame)
  if not ok:raise IOError(file)
  if self.writer is None:
   self.writer=cv2.VideoWriter(str(self.path/'raw.avi'),cv2.VideoWriter_fourcc(*'FFV1'),8,(frame.shape[1],frame.shape[0]))
   if not self.writer.isOpened():raise RuntimeError('FFV1 writer unavailable')
  self.writer.write(frame)
  self.csv.writerow([self.index,t,time.time(),loop_ms,not people or all(p['pose_missing'] for p in people),people_json,hashlib.sha256(frame.tobytes()).hexdigest()]);self.file.flush()
  self.buffer.append((t,file));self.index+=1
  while self.buffer and t-self.buffer[0][0]>60:self.buffer.popleft()
  high=any(p['classifier_score'] is not None and p['classifier_score']>.30 for p in people)
  if high and t-self.last_save>=60:self.snapshot(t,'score');self.next_save=t+10
  if self.next_save is not None and t>=self.next_save:self.snapshot(t,'post');self.next_save=None
 def snapshot(self,t,reason):
  with zipfile.ZipFile(self.path/f'buffer_{self.index:08}_{reason}.zip','w',zipfile.ZIP_STORED) as z:
   for stamp,file in self.buffer:z.write(file,'frames/'+file.name)
   z.write(self.path/'frames.csv','history.csv');z.write(self.path/'metadata.json','metadata.json')
   z.writestr('REPLAY.txt','For exact state replay use the full parent session from frame zero. This snapshot contains at most 60 seconds of raw PNGs; classifier and track history preceding it is in the parent session.\n')
  self.last_save=t
  print('Saved buffer',reason,t,flush=True)
 def close(self):
  self.file.close()
  if self.writer:self.writer.release()

def replay(directory,verify=True):
 p=Path(directory);meta=json.loads((p/'metadata.json').read_text())
 if meta['signatures']!=signatures():raise ValueError('Model or code changed since recording')
 engine=Pipeline();cap=cv2.VideoCapture(str(p/'raw.avi'));alerts=[]
 with (p/'frames.csv').open() as f:
  rows=list(csv.DictReader(f))
 for row in rows:
  ok,frame=cap.read()
  if not ok:raise ValueError('Missing video frame')
  assert hashlib.sha256(frame.tobytes()).hexdigest()==row['image_sha256'],'Lossy or changed video frame'
  people=engine.process(frame,float(row['timestamp_s']))
  expected=json.loads(row['people_json'])
  if verify:
   assert [v['subject_id'] for v in people]==[v['subject_id'] for v in expected]
   for a,b in zip(people,expected):
    assert a['alert']==b['alert']
    assert a['classifier_score']==b['classifier_score']
  alerts.extend(float(row['timestamp_s']) for v in people if v['alert'])
 assert not cap.read()[0];cap.release();print('Exact frame, score, ID and alert replay passed',len(rows),flush=True)
 return alerts

SKELETON_EDGES=((0,1),(0,2),(1,3),(2,4),(5,6),(5,7),(7,9),(6,8),(8,10),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16))

def draw_preview(frame,people,recording=False):
 # Display only: never alter the raw frame used by inference or recording.
 view=frame.copy()
 cv2.putText(view,'RECORDING | S saves buffer | Q stops' if recording else 'PREVIEW ONLY - NOT RECORDING | Q stops',(10,22),0,.55,(0,255,255),1)
 status=f'Tracked people: {len(people)}' if people else 'No tracked person - check full-body view and lighting'
 cv2.putText(view,status,(10,45),0,.5,(0,255,255),1)
 for p in people:
  alert=bool(p.get('alert') or p.get('alert_visible'))
  color=(0,0,255) if alert else (0,255,0)
  box=np.asarray(p['box'],float)
  if not np.isfinite(box).all():continue
  x1,y1,x2,y2=map(int,box)
  cv2.rectangle(view,(x1,y1),(x2,y2),color,2)
  xy=np.asarray(p['keypoints'],float);conf=np.asarray(p['keypoint_confidences'],float)
  valid=np.isfinite(xy).all(axis=1)&np.isfinite(conf)&(conf>=.25)&~np.all(xy==0,axis=1)
  for a,b in SKELETON_EDGES:
   if a<len(valid) and b<len(valid) and valid[a] and valid[b]:cv2.line(view,tuple(xy[a].astype(int)),tuple(xy[b].astype(int)),color,2)
  for point in xy[valid]:cv2.circle(view,tuple(point.astype(int)),3,(0,255,255),-1)
  score=p.get('classifier_score')
  state='FALL ALERT' if alert else ('POSE INCOMPLETE' if p['pose_missing'] else ('WARMING UP' if score is None else 'NO FALL ALERT'))
  label=f"ID {p['subject_id']} | {state}"
  if score is not None:label+=f' | RF {score:.2f}'
  cv2.putText(view,label,(max(0,x1),max(65,y1-8)),0,.5,color,1)
 return view

def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['live','webcam','replay','video']);ap.add_argument('session',type=Path,nargs='?');ap.add_argument('--input',type=Path);ap.add_argument('--camera-index',type=int,default=0);ap.add_argument('--record',action='store_true',help='Explicitly enable webcam recording; default is preview only');args=ap.parse_args()
 recording=args.mode!='webcam' or args.record
 if recording and args.session is None:ap.error('A session directory is required for recording or replay')
 if args.mode=='replay':replay(args.session);return
 engine=Pipeline();rec=Recorder(args.session) if recording else None;camera=None;cap=None;origin=time.monotonic();due=0
 try:
  if args.mode=='live':
   from picamera2 import Picamera2
   camera=Picamera2();camera.configure(camera.create_video_configuration(main={'size':(640,480),'format':'RGB888'},controls={'FrameDurationLimits':(125000,125000)},queue=False));camera.start()
  elif args.mode=='webcam':
   cap=cv2.VideoCapture(args.camera_index)
   if not cap.isOpened():raise RuntimeError('Cannot open webcam. Close other camera apps, check camera permissions, or try --camera-index 1.')
   cap.set(cv2.CAP_PROP_FRAME_WIDTH,640);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480);cap.set(cv2.CAP_PROP_FPS,8)
   print('WEBCAM RECORDING ENABLED' if recording else 'PREVIEW ONLY: no video, images, prediction logs or replay buffers are saved. S is disabled.',flush=True)
  else:
   if args.input is None:raise ValueError('--input required')
   cap=cv2.VideoCapture(str(args.input))
  while True:
   start=time.perf_counter()
   if camera:frame=camera.capture_array('main');t=time.monotonic()-origin
   else:
    ok,frame=cap.read()
    if not ok:
     if args.mode=='webcam':raise RuntimeError('Webcam stopped returning frames. Check camera connection and permissions.')
     break
    if args.mode=='webcam':t=time.monotonic()-origin
    else:
     t=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
     if t<due:continue
     due+=.125
   people=engine.process(frame,t)
   if rec is not None:rec.append(frame,t,people,(time.perf_counter()-start)*1000)
   if any(p['alert'] for p in people):print('POSSIBLE FALL',t,flush=True)
   if camera or args.mode=='webcam':
    cv2.imshow('Recordable experiment',draw_preview(frame,people,recording=rec is not None))
    key=cv2.waitKey(1)&255
    if key==ord('s') and rec is not None:rec.snapshot(t,'manual')
    if key==ord('q'):break
 finally:
  if rec is not None:rec.close()
  if camera:camera.stop();camera.close()
  if cap:cap.release()
  if camera or args.mode=='webcam':cv2.destroyAllWindows()
if __name__=='__main__':main()
