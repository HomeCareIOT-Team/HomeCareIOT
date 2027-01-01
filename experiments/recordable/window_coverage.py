"""Training-only proposed ignore-band coverage. Does not assign test labels."""
import csv,json
from pathlib import Path
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/ignore_band_coverage';OUT.mkdir(exist_ok=True)
rows=list(csv.DictReader((ROOT/'outputs/fall_type_inventory/definition_review/clips.csv').open(encoding='utf-8-sig')))
result=[]
for r in rows:
 if r['interval_review_required']=='True':continue
 data=np.load(ROOT/'outputs/onset8'/(r['merged_id']+'.npz'));ts=data['time'];valid=data['usable'].astype(bool);ids=data['track_id']
 falls=json.loads(r['fall_intervals']);fallen=json.loads(r['fallen_intervals'])
 episodes=[]
 for start,end in falls:
  follow=[b for a,b in fallen if abs(a-end)<.001];episodes.append((start,follow[0] if follow else end))
 before=after_band=after_core=0
 for t in ts:
  # Full 4-second supports only. Allow one sampling tick at lower boundary.
  if t<4 or not any(a<=t<=b for a,b in episodes):continue
  keep=(ts>=t-4-1e-6)&(ts<=t+1e-6)
  vv=ts[keep&valid]
  if len(vv)<5 or vv[-1]-vv[0]<3.8 or np.max(np.diff(vv))>1.2 or len(set(ids[keep&valid]))!=1:continue
  before+=1
  clear=not any(t>=s-1 and t-4<=s+1 for s,e in falls)
  after_band+=int(clear)
  after_core+=int(clear and any(t-4>=a+1 and t<=b-.25 for a,b in episodes))
 result.append(dict(video_id=r['video_id'],subject=r['subject'],fall_type=r['fall_type'],before_band=before,after_band=after_band,after_core=after_core,episode_duration=episodes[0][1]-episodes[0][0],short_episode=any(b-a<5.25 for a,b in episodes)))
def save(path,rows):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
save(OUT/'clips.csv',result)
summary=[]
for typ in dict.fromkeys(r['fall_type'] for r in result):
 rr=[r for r in result if r['fall_type']==typ]
 summary.append(dict(type=typ,clips=len(rr),before_band=sum(r['before_band'] for r in rr),after_band=sum(r['after_band'] for r in rr),after_core=sum(r['after_core'] for r in rr),zero_core_clips=sum(r['after_core']==0 for r in rr),short_clips=sum(r['short_episode'] for r in rr),short_clips_with_core=sum(r['short_episode'] and r['after_core']>0 for r in rr)))
save(OUT/'counts.csv',summary)
print(summary)
