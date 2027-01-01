"""Event scoring with fixed tolerance, without filtering validation/test windows."""
import argparse,csv,json,sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from session import Pipeline,ROOT,cv2

def match(events,alerts):
 remaining=list(enumerate(sorted(alerts)));matched=[]
 for start,impact in sorted(events,key=lambda e:e[1]):
  found=next(((i,t) for i,t in remaining if start-1<=t<=impact+3),None)
  if found:
   remaining.remove(found);matched.append(dict(onset=start,impact=impact,alert=found[1],delay=found[1]-start))
 return matched,[t for i,t in remaining]

def evaluate(manifest,out):
 out.mkdir(parents=True,exist_ok=False);rows=list(csv.DictReader(manifest.open(encoding='utf-8-sig')));results=[]
 for row in rows:
  if row.get('held') not in ('False','0'):raise ValueError('Held or unreviewed clip in evaluator')
  engine=Pipeline();cap=cv2.VideoCapture(row['path']);due=0.;alerts=[];last=-1.;count=0;fps=cap.get(cv2.CAP_PROP_FPS)
  if not cap.isOpened() or fps<=0:raise ValueError(row['path'])
  while True:
   ok,frame=cap.read()
   if not ok:break
   t=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
   if t<=last:raise ValueError('Non-increasing video timestamps')
   last=t
   if t+1e-6<due:continue
   due+=.125;count+=1
   alerts.extend(t for p in engine.process(frame,t) if p['alert'])
  cap.release();duration=last+1/fps
  events=json.loads(row['events']);normal=row['normal']=='True'
  if normal and events:raise ValueError('Normal footage must have no falls')
  hits,extras=match(events,alerts)
  r=dict(**row,duration=duration,frames=count,event_count=len(events),detected=len(hits),alerts=alerts,unmatched=extras,delays=[v['delay'] for v in hits])
  results.append(r);print(row['video_id'],'smoke processed',count,flush=True)
 groups=defaultdict(list)
 for r in results:
  if not r['normal']=='True':groups[r['fall_type']].append(r)
 groups['overall']=[r for r in results if r['normal']!='True']
 summary=[]
 for name,group in groups.items():
  delays=[d for r in group for d in r['delays']];events=sum(r['event_count'] for r in group);hits=sum(r['detected'] for r in group)
  summary.append(dict(type=name,detected_events=hits,total_events=events,recall=hits/events if events else None,clips=len(group),clips_detected=sum(r['detected']>0 for r in group),subjects=len({(r['dataset'],r['subject']) for r in group}),subjects_with_detection=len({(r['dataset'],r['subject']) for r in group if r['detected']}),delay_mean=float(np.mean(delays)) if delays else None,delay_median=float(np.median(delays)) if delays else None,delay_p95=float(np.percentile(delays,95)) if delays else None))
 normal=[r for r in results if r['normal']=='True'];seconds=sum(r['duration'] for r in normal);false=sum(len(r['alerts']) for r in normal)
 report=dict(purpose='SMOKE CHECK ONLY — development data, not performance validation',types=summary,normal_seconds=seconds,normal_false_alerts=false,false_alarms_per_hour=false*3600/seconds if seconds else None,clips=results)
 (out/'results.json').write_text(json.dumps(report,indent=2));print('Smoke check saved',out)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('manifest',type=Path);ap.add_argument('output',type=Path);args=ap.parse_args();evaluate(args.manifest,args.output)
