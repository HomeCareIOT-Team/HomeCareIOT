"""Definition-aware inventory revision. No training or deployment changes."""
import csv,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from live_fall import pose_sample
P=Path(__file__).resolve().parent
OUT=P/'definition_review'
OUT.mkdir(exist_ok=True)
def read(name):return list(csv.DictReader((P/name).open(encoding='utf-8-sig')))
def save(name,rows):
 with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
rows=read('clips.csv'); comparisons=[];starts=[]
for r in rows:
 local,fall,fallen=[json.loads(r[k]) for k in ('local_fall_intervals','fall_intervals','fallen_intervals')]
 matched=len(local)==len(fall) and len(fall)>0
 group='c_missing_unmatched' if not matched else 'clear'
 if matched:
  for i,((ls,le),(fs,fe)) in enumerate(zip(local,fall),1):
   connected=[(a,b) for a,b in fallen if abs(a-fe)<.001]
   assert len(connected)<=1
   combined_end=connected[0][1] if connected else fe
   sd=fs-ls;old=fe-le;new=combined_end-le
   comparisons.append(dict(video_id=r['video_id'],local_start=ls,omnifall_start=fs,start_offset_s=round(sd,6),local_end=le,omnifall_fall_end=fe,omnifall_fallen_end=connected[0][1] if connected else '',combined_start=fs,combined_end=combined_end,old_end_offset_s=round(old,6),mapped_end_offset_s=round(new,6),old_end_over_1s=abs(old)>1,mapped_end_over_1s=abs(new)>1))
   assert abs(new)<=1,'Unexpected unresolved end'
   if abs(sd)>1:group='b_start_disagreement'
  if group=='clear' and r['interval_review_required']=='True':group='a_definition_only'
 r['previous_hold']=r['interval_review_required']
 r['review_category']=group
 r['interval_review_required']=group.startswith(('b_','c_'))
 r['training_status']='HOLD_INTERVAL_REVIEW' if r['interval_review_required'] else 'INTERVAL_CLEAR_NOT_TRAINED_WAITING_FOR_DATASETS'
 if group.startswith('b_'): starts.append(r)
save('clips.csv',rows);save('comparison.csv',comparisons);save('start_disagreements.csv',[r for r in comparisons if abs(r['start_offset_s'])>1]);save('holds.csv',[r for r in rows if r['interval_review_required']])
counts=[]
for old in read('counts.csv'):
 group=[r for r in rows if r['fall_type']==old['fall_type']];clear=[r for r in group if not r['interval_review_required']]
 counts.append(dict(fall_type=old['fall_type'],clips=len(group),subjects=len({r['subject'] for r in group}),interval_clear_clips=len(clear),interval_clear_subjects=len({r['subject'] for r in clear}),held=len(group)-len(clear),status='excluded_unknown' if old['fall_type']=='other/unknown' else ('untested' if len({r['subject'] for r in group})<4 else 'coverage_only_not_validated')))
save('counts.csv',counts)
plotdata=[]
for r in starts:
 d=json.loads((P.parent/'temporal_audit'/(r['merged_id']+'.json')).read_text())
 t=[];hip=[];tilt=[];ids=[]
 for _,stamp,people in d['frames']:
  candidates=[]
  for key,conf,box,xy,pc in people:
   s=pose_sample(box,xy,pc,d['height'],stamp)
   if s is not None:candidates.append((conf*(box[2]-box[0])*(box[3]-box[1]),key,s))
  best=max(candidates,key=lambda x:x[0]) if candidates else None
  t.append(stamp);hip.append(best[2].hip_y if best else np.nan);tilt.append(best[2].tilt if best else np.nan);ids.append(best[1] if best else None)
  plotdata.append(dict(video_id=r['video_id'],time_s=stamp,track_id=ids[-1],hip_height=hip[-1],torso_angle=tilt[-1]))
 fig,axes=plt.subplots(2,1,figsize=(10,5.8),sharex=True)
 local,fall,fallen=[json.loads(r[k]) for k in ('local_fall_intervals','fall_intervals','fallen_intervals')]
 for ax,values,title in zip(axes,[hip,tilt],['Hip y / image height (larger = lower)','Torso angle from vertical (degrees)']):
  ax.plot(t,values,'.-',color='#183b56',lw=1.5)
  for j,(a,b) in enumerate(local):ax.axvspan(a,b,facecolor='none',edgecolor='#c45911',hatch='///',alpha=.4,label='Local falling' if j==0 else None);ax.axvline(a,color='#c45911',ls='--')
  for j,(a,b) in enumerate(fall):ax.axvspan(a,b,color='#2196ad',alpha=.22,label='OmniFall fall' if j==0 else None);ax.axvline(a,color='#2196ad',ls='--')
  for j,(a,b) in enumerate(fallen):ax.axvspan(a,b,color='#79b65c',alpha=.18,label='OmniFall fallen' if j==0 else None)
  ax.set_ylabel(title);ax.grid(alpha=.15);ax.set_xlim(0,d['duration'])
 axes[0].legend(loc='best',fontsize=9)
 axes[1].set_xlabel('Seconds from first video frame')
 fig.suptitle(r['video_id']+'  |  '+r['merged_id']+'  |  '+r['fall_type'])
 fig.tight_layout();fig.savefig(OUT/(r['merged_id']+'.png'),dpi=140);plt.close(fig)
save('plot_pose_values.csv',plotdata)
values=np.array([r['mapped_end_offset_s'] for r in comparisons]);old=sum(r['old_end_over_1s'] for r in comparisons)
stats=dict(comparable_clips=len(values),old_end_disagreements=old,resolved_end_disagreements=old,mean=float(values.mean()),sd=float(values.std()),median=float(np.median(values)),min=float(values.min()),max=float(values.max()),q25=float(np.quantile(values,.25)),q75=float(np.quantile(values,.75)))
(OUT/'stats.json').write_text(json.dumps(stats,indent=2))
print(Counter(r['review_category'] for r in rows));print(stats)
for r in counts:print(r)
assert sum(r['previous_hold']=='True' for r in rows)==69
assert len(rows)==79 and len(starts)==6

