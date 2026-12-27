from pathlib import Path
import cv2,pandas as pd,numpy as np
out=Path(__file__).resolve().parent
root=out.parent
d=pd.read_csv(root/'fall_reference/manifest.csv').query("dataset=='GMDCSA24' and split=='development'")
keys=['FALL_65','FALL_66','FALL_69','FALL_78','ADL4_17','ADL2_14','ADL1_12']
sheet=np.zeros((14*95,6*160,3),np.uint8)
for j,key in enumerate(keys):
 c=cv2.VideoCapture(d[d.key==key].iloc[0].source)
 t=np.load(root/f'part1/poses/{key}.npz')['t8']
 i=0
 while c.grab():
  if c.get(0)*.001+1e-6<i/8:continue
  k=i if j<5 else len(t)-1-i
  if 0<=k<12:
   ok,im=c.retrieve();assert ok
   x=k%6*160;y=(2*j+k//6)*95
   sheet[y:y+84,x:x+160]=cv2.resize(im,(160,84))
   cv2.putText(sheet,f'{key} {i}',(x,y+94),0,.36,(255,255,255),1)
  i+=1
 c.release()
cv2.imwrite(str(out/'boundary.jpg'),sheet)
