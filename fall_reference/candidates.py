"""Fill missing candidate lists for development only, retaining no images."""
from data import *
import cv2,torch,time
from ultralytics import YOLO
def gm(p):
 cap=cv2.VideoCapture(p)
 while cap.grab():yield cap.get(cv2.CAP_PROP_POS_MSEC)/1000,lambda:cap.retrieve()[1]
 cap.release()
def decode(z,r):
 if r.dataset=='CAUCAFall':
  for t,im in frames(z,r.source):yield t,lambda:im
 else:yield from gm(r.source)
def run():
 torch.set_num_threads(2);cv2.setNumThreads(1)
 model=YOLO(str(out/'models/pose320_ncnn_model'),task='pose')
 accum={};start=time.time();total=0
 with zipfile.ZipFile(archive) as z:
  for r in development().itertuples():
   with np.load(root/f'part1/poses/{r.key}.npz') as p:
    times=p['t8'];count=p['count8'];conf=p['c8']
    need={round(times[i],6):i for i in np.flatnonzero((count>1)|((count==1)&np.isnan(conf)))}
   det=[]
   if need:
    for t,read in decode(z,r):
     j=need.pop(round(t,6),None)
     if j is None:continue
     res=model.predict(read(),classes=[0],conf=.07,imgsz=320,rect=False,device='cpu',iou=.55,verbose=False)[0]
     total+=1
     for b,c,k in zip(res.boxes.xyxy.numpy(),res.boxes.conf.numpy(),res.keypoints.data.numpy()):
      det.append(np.r_[j,b,c,k.ravel()])
     if not need:break
    assert not need,r.key
   accum[r.key]=np.array(det,dtype=np.float32).reshape(-1,57)
   if len(accum)%10==0:print(len(accum),total,round(time.time()-start,1))
 np.savez_compressed(out/'proposals.npz',**accum)
if __name__=='__main__':run()
