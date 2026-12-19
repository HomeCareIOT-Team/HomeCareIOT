"""Replay Dataset 1 through the v4 detector at the observed Pi cadence."""
import csv, hashlib, json
from pathlib import Path
import cv2, torch
from ultralytics import YOLO
from live_fall import LiveFallMonitor, pose_sample
from window_fall import RollingForest

root=Path('fall detection data1')
out=Path('outputs/temporal_audit')
out.mkdir(exist_ok=True,parents=True)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def extract():
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    model=YOLO('routine_notebooks/yolo11n-pose_ncnn_model')
    rows=list(csv.DictReader(open('fall_detection_output/rolling_forest_holdout.csv')))
    misses=[Path(r['video']) for r in rows if r['actual_fall']=='1' and r['alert']=='0']
    paths=misses+sorted(set(root.glob('*MERGED/*.mp4'))-set(misses))
    for i,p in enumerate(paths):
        key=p.parent.name.split()[0]+'_'+p.stem
        dest=out/(key+'.json')
        if dest.exists():
            if p in misses: audit(p,dest)
            continue
        if model.predictor:
            for tracker in model.predictor.trackers: tracker.reset()
        cap=cv2.VideoCapture(str(p))
        fps=cap.get(5)
        assert fps>0,p
        n=0
        due=0
        frames=[]
        while cap.grab():
            t=n/fps
            n+=1
            if t+1e-6<due: continue
            due=t+1/2.7
            ok,im=cap.retrieve()
            assert ok
            r=model.track(im,persist=True,tracker='bytetrack.yaml',classes=[0],conf=.20,iou=.55,imgsz=320,verbose=False)[0]
            b=r.boxes
            people=[]
            if len(b):
                ids=b.id.int().tolist() if b.id is not None else [None]*len(b)
                people=list(zip(ids,b.conf.tolist(),b.xyxy.tolist(),r.keypoints.xy.tolist(),r.keypoints.conf.tolist()))
            frames.append([n-1,t,people])
        cap.release()
        assert frames
        dest.write_text(json.dumps(dict(height=im.shape[0],frames=frames,duration=n/fps)))
        print(i+1,key,flush=True)
        if p in misses: audit(p,dest)
    subjects={}
    for p in root.glob('Subject */*/*.mp4'):
        h=digest(p)
        assert h not in subjects,p
        subjects[h]=p.parts[-3]
    with open(out/'subjects.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['clip','subject','sha256'])
        for p in paths:
            h=digest(p)
            w.writerow([p.parent.name.split()[0]+'_'+p.stem,subjects.get(h,''),h])

def audit(p,dest):
    d=json.loads(dest.read_text())
    mon=LiveFallMonitor()
    rf=RollingForest.load('fall_detection_output/fall_random_forest_holdout_live.npz')
    with dest.with_suffix('.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['frame','seconds','id','confidence','visible','state','rule','score','gate','alert','tilt','hip_y','height']+['kp'+str(i) for i in range(17)])
        for n,t,people in d['frames']:
            mon.prune(t)
            if not people: w.writerow([n,t,None,0,0,'no detection']+[None]*24)
            for k,c,b,xy,pc in people:
                s=pose_sample(b,xy,pc,d['height'],t)
                a=False
                score=rule=gate=None
                state='untracked' if k is None else 'insufficient pose'
                if s and k is not None:
                    old=mon.reconnect(k,s,c,len(people)==1)
                    if old is not None: rf.reconnect(old,k)
                    _,rule,state=mon.update(k,s,c)
                    if k in mon.tracks and mon.tracks[k].last_seen==t:
                        score,a,gate=rf.update(k,s,rule)
                w.writerow([n,t,k,c,sum(x>=.25 for x in pc),state,rule,score,gate,a,s and s.tilt,s and s.hip_y,s and s.height,*pc])
if __name__=='__main__': extract()
