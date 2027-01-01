from inventory import *
import cv2,time
sys.path.insert(0,str(root))
from offline_review.fall_prep import inventory
from live_fall import pose_sample
cache=out/'poses'
def records():
 rows=inventory(True)
 for r in rows:
  k=r['key']
  if k.startswith('Subject'):p=downloads/(k+'.zip')
  elif k.startswith('ADL'):p=root/f"fall detection data1/Subject {r['subject']}/ADL/{k.split('_')[1]}.mp4"
  else:p=root/'fall detection data1/FALL MERGED'/(k[5:]+'.mp4')
  assert p.exists(),p
  r['source']=str(p)
 a=pd.read_csv(labels/'CAUCAFall.csv')
 for v in pd.read_csv(out/'inventory.csv').itertuples():
  assert v.status=='OK'
  folder=Path(v.original).parent.name
  rows.append(dict(key=v.video,source=v.original,dataset='CAUCAFall',subject=str(v.subject),camera='1',description=folder,fall_type=folder if folder.startswith('Fall') else 'ADL',tags={'Hop':'hopping','Kneel':'kneeling','Pick up object':'picking_up','Sit down':'sit_down'}.get(folder,''),intervals=[(x.label,x.start,x.end) for x in a[a.path==v.path].itertuples()]))
 assert len({r['key'] for r in rows})==253
 return rows
def stream(p,z):
 if p.endswith('.avi'):
  with av.open(io.BytesIO(z.read(p))) as f:
   for fr in f.decode(video=0):yield fr.time,lambda:fr.to_ndarray(format='bgr24')
 elif p.endswith('.zip'):
  with zipfile.ZipFile(p) as f:
   for i,n in enumerate(sorted(n for n in f.namelist() if n.endswith('.png'))):
    stamp=datetime.datetime.strptime(Path(n).stem,'%Y-%m-%dT%H_%M_%S.%f')
    if i==0:first=stamp
    yield (stamp-first).total_seconds(),lambda:cv2.imdecode(np.frombuffer(f.read(n),np.uint8),1)
 else:
  cap=cv2.VideoCapture(p)
  while cap.grab():yield cap.get(cv2.CAP_PROP_POS_MSEC)/1000,lambda:cap.retrieve()[1]
  cap.release()
def center(b):return (b[:2]+b[2:])/2
def diag(b):return max(1,np.linalg.norm(b[2:]-b[:2]))
def choose(seq,h):
 last=None;rows=[];segment=0
 for i,(t,dets) in enumerate(seq):
  active=last is not None and t-seq[last][0]<=.75+1e-7
  prev=rows[last][1] if active else None
  def rank(d):
   b,c,k=d
   value=c*np.sqrt(np.prod(b[2:]-b[:2]))
   if active:value/=1+4*np.linalg.norm(center(b)-center(prev))/diag(prev)+abs(np.log(diag(b)/diag(prev)))
   return value
  best=max(dets,key=lambda x:x[1],default=(np.full(4,np.nan),np.nan,None))
  b,c,k=max((d for d in dets if d[1]>=.20),key=rank,default=(np.full(4,np.nan),np.nan,np.full((17,3),np.nan)))
  jump=False
  if np.isfinite(c):
   jump=bool(active and np.linalg.norm(center(b)-center(prev))>.6*diag(prev))
   if not active or jump:segment+=1
   elif last<i-1:
    for j in range(last+1,i):
     rows[j][1]=prev+(b-prev)*(seq[j][0]-seq[last][0])/(t-seq[last][0])
     rows[j][5]=True;rows[j][-1]=segment
   last=i
  missing=pose_sample(b,k[:,:2],k[:,2],h,t) is None
  rows.append([t,b,k,c,missing,False,best[0],best[1],len(dets),jump,segment if np.isfinite(c) else -1])
 return dict(zip('t b k c pose_missing interpolated candidate best_conf count jump segment'.split(),map(np.asarray,zip(*rows))))
def run():
 import torch
 from ultralytics import YOLO
 torch.set_num_threads(2);cv2.setNumThreads(1)
 model=YOLO(str(root/'routine_notebooks/yolo11n-pose320_ncnn_model'),task='pose')
 cache.mkdir(exist_ok=True)
 start=time.time();n=0
 with zipfile.ZipFile(archive) as z:
  for i,r in enumerate(records()):
   dest=cache/(r['key']+'.npz')
   if dest.exists():continue
   seq={8:[],5:[]};bright=[]
   for t,get in stream(r['source'],z):
    rates=[hz for hz in seq if t+1e-6>=len(seq[hz])/hz]
    if not rates:continue
    im=get();h,w=im.shape[:2]
    res=model.predict(im,classes=[0],conf=.07,iou=.55,imgsz=320,rect=False,device='cpu',verbose=False)[0]
    dets=list(zip(res.boxes.xyxy.numpy(),res.boxes.conf.numpy(),res.keypoints.data.numpy()))
    for hz in rates:seq[hz].append((t,dets))
    bright.append(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).mean());n+=1
   fields={}
   for hz in seq:
    assert len(seq[hz]) and np.all(np.diff([p[0] for p in seq[hz]])>0)
    fields.update({k+str(hz):v for k,v in choose(seq[hz],h).items()})
   np.savez_compressed(dest,**fields,width=w,height=h,subject=r['subject'],brightness=np.mean(bright))
   print(i+1,r['key'],n,round(time.time()-start,1))
if __name__=='__main__':run()
