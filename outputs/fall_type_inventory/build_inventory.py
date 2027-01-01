import csv,re,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
root=Path('fall detection data1'); out=Path('outputs/fall_type_inventory')
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,rows):
 with (out/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
omni=defaultdict(list)
for r in read(out/'omnifall_GMDCSA24.csv'):omni[r['path']].append(r)
# Explicitly reviewed original CSV descriptions. S=standing, C=chair, B=bed sitting,
# L=bed lying, U=unspecified/outside taxonomy, E=elevated standing.
postures={1:'C C C C S S S S S S S S S S C C',2:'S S U S S S S U S S U S S S B S S S S S S S S S S',3:'U S S S S U S S U U S U U S S S U B S S S',4:'E L S S B B S B B C S B B B B S B'}
# Contradictory directions remain unknown. Subject 2/10 contains mixed directions.
directions={1:'s s s s s s s u f f b b b b s s',2:'s s f b s b f b b u b b b b s f f f f f s f s s b',3:'f f b b b b b s b f f b b b b s b s b f s',4:'s s f f s s s b b f f f s s f f s'}
notes={(1,8):'Description says left side; Classes says FW. Direction unresolved.',(2,3):'Landing on bed; starting posture unspecified.',(2,8):'Starts sitting on ground, outside requested posture taxonomy.',(2,10):'Description gives sideways then backward; Classes reverses order. Mixed direction.',(2,11):'From bed but starting posture unspecified; earlier walking does not resolve it.',(3,1):'Starting posture unspecified.',(3,6):'Sitting surface unspecified.',(3,9):'Starts sitting on ground, outside requested taxonomy.',(3,10):'Landing on bed; starting posture unspecified.',(3,12):'From bed; prior standing ends 0.8 s before annotated fall, unclear immediate posture.',(3,13):'Starts sitting on floor, outside requested taxonomy.',(3,17):'Sitting before falling onto bed; sitting surface unspecified.',(4,6):'Multiple movements, first starts sitting on bed.',(4,9):'Malformed local interval lacks to; parsed two numeric endpoints.',(4,14):'Multiple movements, first starts sitting on bed.',(4,15):'Local fall interval missing.'}
merged={hashlib.sha256(p.read_bytes()).hexdigest():p.stem for p in (root/'FALL MERGED').glob('*.mp4')}
rows=[];comparisons=[]
for subject in range(1,5):
 data=read(root/f'Subject {subject}/Fall.csv')
 assert len(data)==len(postures[subject].split())==len(directions[subject].split())
 for n,r in enumerate(data,1):
  filename=r['File Name'].strip();assert int(Path(filename).stem)==n
  p=root/f'Subject {subject}/Fall'/filename
  sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha in merged
  key=f'Subject_{subject}/Fall/{n:02}'
  labels=omni[key];assert labels
  falls=[(float(x['start']),float(x['end'])) for x in labels if x['label']=='1']
  fallen=[(float(x['start']),float(x['end'])) for x in labels if x['label']=='2']
  localtext=r[' Classes'];local=[]
  for match in re.finditer(r'Fall(?:ing)?[^;\[]*\[([^\]]+)\]',localtext,re.I):
   nums=re.findall(r'\d+(?:\.\d+)?',match[1])
   if len(nums)==2:local.append(tuple(map(float,nums)))
  pc=postures[subject].split()[n-1];dc=directions[subject].split()[n-1]
  posture={'S':'standing','E':'standing','C':'sitting_chair','B':'sitting_bed','L':'lying_bed','U':'unknown'}[pc]
  direction={'s':'sideways','f':'forward','b':'backward','u':'unknown'}[dc]
  typ='other/unknown'
  if pc=='E':typ='from_elevated_standing'
  elif pc=='C':typ='from_sitting_chair'
  elif pc in ['B','L']:typ='from_bed'
  elif pc=='S' and dc!='u':typ='standing_'+direction
  flag=False
  if len(local)!=len(falls) or not falls:flag=True
  for i in range(max(len(local),len(falls),1)):
   l=local[i] if i<len(local) else None;o=falls[i] if i<len(falls) else None
   ds=o[0]-l[0] if o and l else None;de=o[1]-l[1] if o and l else None
   mismatch=ds is not None and (abs(ds)>1 or abs(de)>1)
   flag|=mismatch
   comparisons.append(dict(video_id=key,event_index=i+1,local_start=l[0] if l else '',local_end=l[1] if l else '',omnifall_start=o[0] if o else '',omnifall_end=o[1] if o else '',start_difference_s=round(ds,6) if ds is not None else '',end_difference_s=round(de,6) if de is not None else '',over_1s=mismatch,unpaired=not(o and l)))
  rows.append(dict(video_id=key,merged_id='FALL_'+merged[sha],dataset='GMDCSA24',subject=subject,camera=labels[0]['cam'],start_posture=posture,start_surface='bed' if pc=='E' else '',direction=direction,fall_type=typ,fall_intervals=json.dumps(falls),fallen_intervals=json.dumps(fallen),local_fall_intervals=json.dumps(local),original_description=r['Description'],original_classes=localtext,tag_source=str(root/f'Subject {subject}/Fall.csv'),interval_source='OmniFall labels/GMDCSA24.csv',notes=notes.get((subject,n),''),include_positive=True,per_type_eligible=typ!='other/unknown',interval_review_required=flag,training_status='HOLD_INTERVAL_REVIEW' if flag else 'NOT_TRAINED_WAITING_FOR_DATASETS',sha256=sha))
assert len(rows)==79 and len(set(r['sha256'] for r in rows))==79
save('clips.csv',rows);save('interval_comparison.csv',comparisons)
save('interval_review.csv',[r for r in rows if r['interval_review_required']])
save('unknown_types.csv',[r for r in rows if not r['per_type_eligible']])
types=['standing_forward','standing_backward','standing_sideways','from_sitting_chair','from_bed','from_elevated_standing','other/unknown']
counts=[]
for typ in types:
 group=[r for r in rows if r['fall_type']==typ];eligible=[r for r in group if not r['interval_review_required']]
 counts.append(dict(dataset='GMDCSA24',fall_type=typ,clips=len(group),subjects=len(set(r['subject'] for r in group)),subject_ids=' '.join(map(str,sorted(set(r['subject'] for r in group)))),pending_interval_review=len(group)-len(eligible),interval_clear_clips=len(eligible),interval_clear_subjects=len(set(r['subject'] for r in eligible)),status='excluded_unknown' if typ=='other/unknown' else ('untested' if len(set(r['subject'] for r in group))<4 else 'coverage_only_not_validated'),fewer_than_10_clips=len(group)<10))
save('counts.csv',counts)
for r in counts:print(r)
print('Review',sum(r['interval_review_required'] for r in rows),'over1',len(set(r['video_id'] for r in comparisons if r['over_1s'])))
