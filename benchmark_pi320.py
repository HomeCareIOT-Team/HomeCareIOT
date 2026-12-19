"""Five-minute Pi 4 benchmark of the 320 pipeline. No images are saved."""
import argparse
import csv
import json
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO
from live_fall import pose_sample
from temporal_forest import features
from upfall_batch import MODELS, infer, select

TEMP=Path('/sys/class/thermal/thermal_zone0/temp')
CLOCK=Path('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq')
STAGES=['capture_ms','pose_ms','tracking_ms','features_ms','total_ms']


def sensor(path):
    try:
        return int(path.read_text().strip())/1000
    except (OSError,ValueError):
        return ''


def run(read,model,seconds,dest):
    # Warm up before starting the measurement interval.
    for _ in range(5):
        infer(model,read())
    history=deque()
    previous=None
    seen=-10.
    rows=[]
    start=time.perf_counter()
    with dest.open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['elapsed_s',*STAGES,'box','pose','feature_window','cpu_C','cpu0_MHz'])
        while time.perf_counter()-start<seconds:
            a=time.perf_counter()
            frame=read()
            b=time.perf_counter()
            candidates=infer(model,frame)
            c=time.perf_counter()
            if b-seen>.75:
                previous=None
                history.clear()
            subject=select(candidates,previous,frame.shape)
            if subject is not None:
                previous=subject[0]
                seen=b
            d=time.perf_counter()
            sample=None
            vector=None
            if subject is not None:
                box,conf,points=subject
                sample=pose_sample(box,points[:,:2],points[:,2],frame.shape[0],b)
                if sample:
                    history.append(sample)
                    while history and b-history[0].t>2:
                        history.popleft()
                    vector=features(history)
            e=time.perf_counter()
            elapsed=[1000*v for v in (b-a,c-b,d-c,e-d,e-a)]
            rows.append(elapsed)
            writer.writerow([e-start,*elapsed,int(subject is not None),int(sample is not None),
                             int(vector is not None),sensor(TEMP),sensor(CLOCK)])
            if len(rows)%10==0: f.flush()
    duration=time.perf_counter()-start
    summary=dict(frames=len(rows),duration_s=duration,fps=len(rows)/duration)
    for key,col in zip(STAGES,np.array(rows).T):
        summary[key]=dict(median=float(np.median(col)),p95=float(np.percentile(col,95)))
    print(json.dumps(summary,indent=2))
    dest.with_suffix('.json').write_text(json.dumps(summary,indent=2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seconds',type=float,default=300)
    ap.add_argument('--out',type=Path,default=Path(time.strftime('pi320_%Y%m%d_%H%M%S.csv')))
    ap.add_argument('--weights',type=Path,default=MODELS['ncnn'])
    args=ap.parse_args()
    if not 0<args.seconds<float('inf') or args.out.suffix!='.csv': ap.error('Check duration and CSV path')
    if args.out.exists() or args.out.with_suffix('.json').exists(): ap.error('Choose an unused filename')
    from picamera2 import Picamera2
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    model=YOLO(str(args.weights),task='pose')
    camera=Picamera2()
    camera.configure(camera.create_video_configuration(main={'size':(640,480),'format':'RGB888'},
        controls={'FrameDurationLimits':(125000,125000)},queue=False))
    camera.start()
    try:
        run(lambda:camera.capture_array('main'),model,args.seconds,args.out)
    finally:
        camera.stop()
        camera.close()


if __name__=='__main__': main()
