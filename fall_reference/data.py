from pathlib import Path
import pandas as pd,numpy as np,io,zipfile,ast,sys
out=Path(__file__).resolve().parent
root=out.parent
sys.path.insert(0,str(root))
archive=Path.home()/'Downloads/Dataset CAUCAFall.zip'
def development():
 d=pd.read_csv(out/'manifest.csv')
 d=d[d.split=='development']
 assert len(d)==221 and set(d.group).isdisjoint({'CAUCAFall/2','CAUCAFall/6','CAUCAFall/9','UP-Fall/1'})
 return d
def frames(z,name):
 import av
 with av.open(io.BytesIO(z.read(name))) as video:
  for f in video.decode(video=0):yield f.time,f.to_ndarray(format='bgr24')
def build():
 import xml.etree.ElementTree as ET
 with zipfile.ZipFile(archive) as z:
  x=zipfile.ZipFile(io.BytesIO(z.read('Dataset CAUCAFall/Dataset details.xlsx')))
 ss=[''.join(v.itertext()) for v in ET.fromstring(x.read('xl/sharedStrings.xml'))]
 cells={c.get('r'):ss[int(c.find('{*}v').text)] if c.get('t')=='s' else c.find('{*}v').text for c in ET.fromstring(x.read('xl/worksheets/sheet1.xml')).findall('.//{*}c') if c.find('{*}v') is not None}
 d=pd.read_csv(root/'part1/manifest.csv')
 d=d[d.split!='pilot'].copy()
 for r in d[d.dataset=='CAUCAFall'].itertuples():
  s=int(r.subject);row=8+15*((s-1)//2);cols='CDEFG' if s%2 else 'IJKLM'
  assert cells[cols[0]+str(row)]==f'Subject {s}:'
  light=cells[cols[0]+str(row+1)]
  j=next(j for j in range(row+3,row+13) if cells[cols[0]+str(j)].lower().strip()==r.description.lower())
  _,n,dist,angle,occ=[cells[c+str(j)] for c in cols]
  d.loc[r.Index,'lighting']='natural' if 'natural' in light else 'artificial' if 'artificial' in light else 'night'
  d.loc[r.Index,'workbook_frames']=int(n)
  if r.fall_type!='ADL':
   assert occ in ['–','ü']
   d.loc[r.Index,['distance_m','angle_deg','occlusion']]=[float(dist),float(angle.rstrip('º').replace(',','.')),int(occ=='ü')]
  if r.description=='Fall sitting':
   d.loc[r.Index,['start_posture','direction','fall_type','category']]=['sitting','unknown','from_sitting_unspecified','from_sitting_unspecified']
 d.to_csv(out/'manifest.csv',index=False)
 pd.crosstab([d.split,d.group],d.category).to_csv(out/'split.csv')
 d.groupby(['split','dataset','category']).agg(clips=('key','size'),subjects=('group','nunique')).to_csv(out/'types.csv')
if __name__=='__main__':
 build()
 import cv2,re
 cv2.setNumThreads(1)
 rows=[];align=[]
 def thumb(im):return cv2.resize(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(72,48),interpolation=cv2.INTER_AREA).astype('float32')
 with zipfile.ZipFile(archive) as z:
  groups={}
  for name in z.namelist():
   if name.endswith('.png'):groups.setdefault(name.rsplit('/',1)[0],[]).append(name)
  for r in development().itertuples():
   if r.dataset!='CAUCAFall' or r.fall_type=='ADL':continue
   names=sorted(groups[r.source.rsplit('/',1)[0]],key=lambda n:int(re.search(r'(\d+)\.png',n)[1]))
   t,ims=zip(*[(t,thumb(im)) for t,im in frames(z,r.source)])
   png=np.array([thumb(cv2.imdecode(np.frombuffer(z.read(n),np.uint8),1)) for n in names])
   assert len(names)>=len(t)
   errors=[np.abs(png[j:j+len(t)]-ims).mean() for j in range(len(names)-len(t)+1)]
   offset=int(np.argmin(errors))
   align.append([r.key,len(t),len(names),offset,min(errors),str(errors)])
   for i,ts in enumerate(t):
    phases=[l for l,a,b in ast.literal_eval(r.intervals) if l in (1,2) and a<=ts<b]
    if not phases:continue
    name=names[i+offset].replace('.png','.txt')
    vals=z.read(name).decode().split() if name in z.NameToInfo else []
    valid=len(vals)==5 and vals[0] in ['0','1']
    x,y,w,h=map(float,vals[1:] if valid else [np.nan]*4)
    valid=valid and 0<w<=1 and 0<h<=1 and 0<=x<=1 and 0<=y<=1
    rows.append(dict(key=r.key,subject=r.subject,lighting=r.lighting,category=r.category,occlusion=r.occlusion,frame=i,t=ts,phase='fall' if 1 in phases else 'fallen',anno=name,valid=valid,x1=720*(x-w/2),y1=480*(y-h/2),x2=720*(x+w/2),y2=480*(y+h/2)))
   print(align[-1][:5])
 pd.DataFrame(align,columns=['key','avi','png','offset','mae','errors']).to_csv(out/'alignment.csv',index=False)
 d=pd.DataFrame(rows);print(d.valid.value_counts())
 d.to_csv(out/'boxes.csv',index=False)
