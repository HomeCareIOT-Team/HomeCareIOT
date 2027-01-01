from pathlib import Path
import tempfile,sys,io,zipfile,datetime,json,collections,hashlib
import xml.etree.ElementTree as ET
import pandas as pd,numpy as np
sys.path.insert(0,str(Path.home()/'AppData/Local/Temp/homecare_av_part1'))
import av
out=Path(__file__).resolve().parent
root=out.parent
downloads=Path.home()/'Downloads'
archive=downloads/'Dataset CAUCAFall.zip'
labels=root/'omnifall_labels'
def inspect():
 z=zipfile.ZipFile(archive)
 print('Checking CRC',flush=True)
 assert z.testzip() is None
 p=collections.Counter(Path(f).suffix for f in z.namelist())
 stats=dict(zip_bytes=archive.stat().st_size,uncompressed_bytes=sum(f.file_size for f in z.infolist()),files=p)
 (out/'zip.json').write_text(json.dumps(stats,indent=2))
 print(stats)
 pd.DataFrame([dict(folder=k,files=len(v),bytes=sum(a.file_size for a in v)) for k,v in folders(z).items()]).to_csv(out/'folders.csv',index=False)
 x=zipfile.ZipFile(io.BytesIO(z.read('Dataset CAUCAFall/Dataset details.xlsx')))
 ss=[''.join(v.itertext()) for v in ET.fromstring(x.read('xl/sharedStrings.xml'))]
 cells={c.get('r'):ss[int(c.find('{*}v').text)] for c in ET.fromstring(x.read('xl/worksheets/sheet1.xml')).findall('.//{*}c') if c.get('t')=='s'}
 lights={int(cells[f'{col}{r}'].split()[1][:-1]):cells[f'{col}{r+1}'] for r in range(8,69,15) for col in 'CI'}
 a=pd.read_csv(labels/'CAUCAFall.csv')
 lookup={Path(q).name:q for q in a.path.unique()};assert len(lookup)==a.path.nunique()
 rr=[]
 for f in z.namelist():
  if not f.lower().endswith('.avi'):continue
  name=Path(f).stem;path=lookup.pop(name,None);s=int(f.split('/')[-3].split('.')[-1])
  row=dict(video=name,path=path,original=f,subject=s,lighting=lights[s],status='OK' if path else 'unmatched')
  try:
   with av.open(io.BytesIO(z.read(f))) as c:
    st=c.streams.video[0];t=[];last=0
    for frame in c.decode(st):
     assert not frame.is_corrupt
     t.append(float(frame.time));last=float(frame.duration*frame.time_base)
    assert len(t)>1 and np.all(np.diff(t)>0) and st.frames in (0,len(t)),(st.frames,len(t))
    duration=t[-1]-t[0]+(last or np.median(np.diff(t)))
    row.update(width=st.width,height=st.height,frames=len(t),fps=(len(t)-1)/(t[-1]-t[0]),seconds=duration,first_pts=t[0],last_pts=t[-1],max_gap=max(np.diff(t)),label_end=a[a.path==path].end.max())
  except Exception as e:row['status']=repr(e)
  rr.append(row)
 d=pd.DataFrame(rr);d.to_csv(out/'inventory.csv',index=False)
 print(d.status.value_counts(),lookup,d[['fps','seconds','width','height']].describe())
 (out/'unmatched.txt').write_text(str(lookup)+'\n'+str(d[d.path.isna()].original.tolist()))
 u=pd.read_csv(labels/'up_fall.csv')
 r=[]
 for f in downloads.glob('Subject*Activity*Trial*Camera*.zip'):
  if f.stem not in ['Subject1Activity1Trial1Camera1','Subject1Activity1Trial1Camera2']:continue
  with zipfile.ZipFile(f) as v:
   assert v.testzip() is None
   names=sorted(n for n in v.namelist() if n.endswith('.png'))
   stamps=[datetime.datetime.strptime(Path(n).stem,'%Y-%m-%dT%H_%M_%S.%f') for n in names]
   assert len(stamps)==195 and len(set(stamps))==195
   r.append(dict(name=f.name,frames=len(names),seconds=(stamps[-1]-stamps[0]).total_seconds()))
 print(r,u.path.nunique()-len(r));pd.DataFrame(r).to_csv(out/'pilot.csv',index=False)
def folders(z):
 d=collections.defaultdict(list)
 for f in z.infolist():d[str(Path(f.filename).parent)].append(f)
 return d
if __name__=='__main__':inspect()
