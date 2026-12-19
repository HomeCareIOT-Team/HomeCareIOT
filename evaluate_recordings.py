"""Measure alert delays and false alerts on annotated single-person recordings."""
import argparse
import csv
import math
from pathlib import Path
from statistics import median


def match_events(events, alerts, duration):
    """Match one alert per labelled interval and count all unmatched alerts."""
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Expected positive duration")
    last = -1
    for start, stop in events:
        if not last < start <= stop <= duration or start < 0:
            raise ValueError("Use sorted, non-overlapping intervals inside recording")
        last = stop
    remaining = sorted(alerts)
    if any(not 0 <= t <= duration for t in alerts):
        raise ValueError("Alert outside recording")
    delays = []
    for start, stop in events:
        match = next((t for t in remaining if start <= t <= stop), None)
        if match is not None:
            delays.append(match-start)
            remaining.remove(match)
    return delays, len(remaining)


def main():
    import cv2
    from live_fall import detect_live_frames
    from temporal_forest import TemporalForest
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('model', type=Path)
    parser.add_argument('--fps', type=float, default=2.7)
    parser.add_argument('--imgsz', type=int, default=320)
    args = parser.parse_args()
    if args.fps<=0:
        parser.error('Choose a positive sample rate')
    with args.manifest.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    if not rows or len({r['video'] for r in rows})!=len(rows):
        parser.error('Use one row per video')
    total=unmatched=false_normal=0
    seconds=0.
    delays=[]
    for row in rows:
        path=args.manifest.parent/row['video']
        events=[] if row['intervals']=='NORMAL' else [
            tuple(map(float,p.split('-'))) for p in row['intervals'].split('|') if p]
        if not events and row['intervals']!='NORMAL':
            raise ValueError("Explicitly label normal-only videos NORMAL")
        cap=cv2.VideoCapture(str(path))
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not 0<fps<1000:
            cap.release()
            raise ValueError(path)
        index=0
        stamp=0.
        def frames():
            nonlocal index,stamp
            due=0.
            while cap.grab():
                t=index/fps
                index+=1
                if t+1e-6<due:
                    continue
                ok,frame=cap.retrieve()
                if not ok: raise ValueError(path)
                stamp=t
                due=t+1/args.fps
                yield frame
        alerts=[]
        try:
            detect_live_frames(frames(),weights=Path(__file__).resolve().parent/'routine_notebooks/yolo11n-pose_ncnn_model',
                imgsz=args.imgsz,forest=TemporalForest(args.model),clock=lambda:stamp,
                on_event=lambda e:alerts.append(e['seconds']))
        finally:
            cap.release()
        found,extra=match_events(events,alerts,index/fps)
        total+=len(events)
        delays.extend(found)
        unmatched+=extra
        if not events:
            seconds+=index/fps
            false_normal+=extra
        print(path.name,'alerts (s)',alerts,'matched delays (s)',found)
    print('Matched',len(delays),'of',total,'unmatched alerts',unmatched)
    print('Median matched delay (s)',median(delays) if delays else 'unavailable')
    print('Normal-only hours',seconds/3600,'false alerts/hour',false_normal*3600/seconds if seconds else 'unavailable')


if __name__=='__main__':
    main()
