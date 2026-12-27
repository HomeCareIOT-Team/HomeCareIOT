"""Toyota proposal only. Read filenames and container durations, no decoded frames."""
from pathlib import Path
import pandas as pd, numpy as np, av,re,time
out=Path(__file__).resolve().parent
root=out.parent
folder=root/'toyota_datasets/trimmed/toyota_smarthome_mp4/mp4'
dev={3,4,6,7,9,12,13,15,17,19,25}
metadata=pd.read_csv(root/'toyota_clean_metadata.csv')
names=set(metadata.video_name)
rows=[]
for p in sorted(folder.glob('*.mp4')):
 m=re.fullmatch(r'(.*)_p(\d+)_r\d+_v\d+_c(\d+)\.mp4',p.name)
 assert m,p
 a,s,c=m.groups()
 rows.append(dict(video=p.name,activity=a,subject=int(s),camera=c,partition='development' if int(s) in dev else 'test',has_metadata=p.name in names))
d=pd.DataFrame(rows)
print(len(d),d.groupby('partition').subject.unique(),len(names-set(d.video)))
d.to_csv(out/'toyota_inventory.csv',index=False)
if __name__=='__main__':
 durations=[]
 for i,p in enumerate(d.video):
  with av.open(str(folder/p)) as v:
   st=v.streams.video[0]
   durations.append(float(st.duration*st.time_base) if st.duration else v.duration/av.time_base)
  if i%2000==0:print(i)
 d['seconds']=durations
 assert d.seconds.gt(0).all()
 d['samples8']=np.ceil(8*d.seconds).astype(int)
 d.to_csv(out/'toyota_inventory.csv',index=False)
 print(d.groupby('partition').seconds.agg(['size','sum']))
 pd.crosstab([d.partition,d.activity],d.camera,margins=True).to_csv(out/'toyota_views.csv')
 d.groupby(['partition','activity']).agg(clips=('video','size'),subjects=('subject','nunique'),seconds=('seconds','sum'),samples8=('samples8','sum')).to_csv(out/'toyota_classes.csv')
