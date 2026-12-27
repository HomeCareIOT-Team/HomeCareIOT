from data import *
import cv2,time,torch
from ultralytics import YOLO
from live_fall import pose_sample
def iou(b,g):
 a=np.maximum(0,np.minimum(b[2:],g[2:])-np.maximum(b[:2],g[:2])).prod()
 return a/max(1,np.prod(b[2:]-b[:2])+np.prod(g[2:]-g[:2])-a)
def run():
 torch.set_num_threads(2);cv2.setNumThreads(1)
 gt=pd.read_csv(out/'boxes.csv')
 dev=development()
 start=time.time()
 with zipfile.ZipFile(archive) as z:
  for size in (320,416,480,640):
   path=out/f'models/pose{size}_ncnn_model'
   model=YOLO(str(path),task='pose')
   print(path)
   records=[];elapsed=[]
   for r in dev.itertuples():
    idx=gt[gt.key==r.key].set_index('frame')
    if idx.empty:continue
    for i,(ts,im) in enumerate(frames(z,r.source)):
     if i not in idx.index:continue
     row=idx.loc[i];assert abs(ts-row.t)<1e-6
     b=np.array([row.x1,row.y1,row.x2,row.y2])
     result=model.predict(im,classes=[0],conf=.10,iou=.55,imgsz=size,rect=False,device='cpu',verbose=False)[0]
     elapsed.append(result.speed['inference'])
     if len(elapsed)==1:
      print(type(model.predictor.model.backend),model.predictor.imgsz)
      assert model.predictor.model.format=='ncnn' and list(model.predictor.imgsz)==[size,size]
     det=[(iou(box,b),float(c),pose_sample(box,k[:,:2],k[:,2],480,ts) is not None) for box,c,k in zip(result.boxes.xyxy.numpy(),result.boxes.conf.numpy(),result.keypoints.data.numpy())]
     for floor in (.10,.25):
      candidates=[j for j in det if j[1]>=floor]
      v,conf,ok=max(candidates,default=(0,np.nan,False))
      records.append([r.key,i,floor,len(candidates),v,conf,ok and v>=.5])
    print(size,r.key,len(elapsed),round(np.median(elapsed),2),round(time.time()-start,1))
    pd.DataFrame(records,columns=['key','frame','conf','detections','iou','best_overlap_conf','pose_hit']).to_csv(out/f'iou{size}.csv',index=False)
   assert len(elapsed)==len(gt)
if __name__=='__main__':run()
