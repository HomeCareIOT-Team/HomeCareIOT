"""Contact sheets of development clip boundaries only. No model-based selection."""
import cv2,numpy as np,pandas as pd
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parent
d=pd.read_csv(root/'fall_reference/manifest.csv').query("dataset=='GMDCSA24' and split=='development'")
cv2.setNumThreads(1)
for j in range(0,len(d),40):
 sheet=np.zeros((10*79,8*128,3),np.uint8)
 for i,r in enumerate(d.iloc[j:j+40].itertuples()):
  c=cv2.VideoCapture(r.source)
  t=np.load(root/f'part1/poses/{r.key}.npz')['t8']
  for side,ts in enumerate([0,t[-1]]):
   if side:c.set(cv2.CAP_PROP_POS_MSEC,ts*1000)
   ok,im=c.read()
   if not ok:continue
   x=(i*2+side)%8*128;y=i//4*79
   sheet[y:y+70,x:x+128]=cv2.resize(im,(128,70))
   cv2.putText(sheet,str(j+i)+('B' if side else 'A'),(x+2,y+78),0,.33,(220,220,220),1)
  c.release()
 cv2.imwrite(str(out/f'sheet{j}.jpg'),sheet)
