from pathlib import Path
import time,sys,zipfile,ast
out=Path(__file__).resolve().parent
root=out.parent
ref=root/'fall_reference'
sys.path.insert(0,str(ref))
from data import development,archive,np,pd
from selector import associate,pose_sample,vectors
from candidates import decode
import cv2,torch
from ultralytics import YOLO
def model_for(size):
 cv2.setNumThreads(1);torch.set_num_threads(2)
 return YOLO(str(ref/f'models/pose{size}_ncnn_model'),task='pose')
def detect(model,im,size,last,t):
 result=model.predict(im,classes=[0],conf=.10,imgsz=size,rect=False,iou=.55,device='cpu',verbose=False)[0]
 assert model.predictor.model.format=='ncnn' and model.predictor.imgsz==[size,size]
 found,cont=associate(list(zip(result.boxes.xyxy.numpy(),result.boxes.conf.numpy(),result.keypoints.data.numpy())),last,t)
 return found,cont,len(result.boxes)
def run(size):
 model=model_for(size)
 start=time.perf_counter()
 folder=out/str(size);folder.mkdir(exist_ok=True)
 with zipfile.ZipFile(archive) as z:
  for j,r in enumerate(development().itertuples()):
   dest=folder/(r.key+'.npz')
   if dest.exists():continue
   last=None;sid=0;rows=[]
   times=np.load(root/'part1/poses'/(r.key+'.npz'))['t8']
   tick=time.perf_counter()
   for t,get in decode(z,r):
    if t+1e-6<len(rows)/8:continue
    im=get();h,w=im.shape[:2]
    then=time.perf_counter()
    d,cont,n=detect(model,im,size,last,t)
    if d is not None:
     if not cont:sid+=1
     last=(t,d[0]);b,c,k=d
     ok=pose_sample(b,k[:,:2],k[:,2],h,t) is not None
    else:b,c,k,ok=np.full(4,np.nan),np.nan,np.full((17,3),np.nan),False
    now=time.perf_counter()
    rows.append((t,sid,b,c,k,n,ok,1000*(now-tick),1000*(now-then)))
    tick=now
   fields=dict(zip('t8 sid b c k n usable ms inference'.split(),map(np.asarray,zip(*rows))))
   assert np.allclose(fields['t8'],times,atol=1e-6),r.key
   np.savez_compressed(dest,**fields,height=h,width=w)
   if j%10==0 or j==220:print(size,j+1,r.key,round(time.perf_counter()-start,1),flush=True)
if __name__=='__main__':
 for size in (320,480,640):run(size)
