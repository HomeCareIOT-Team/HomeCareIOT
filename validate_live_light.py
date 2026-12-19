"""Replay recorded images through the same screening function as the CSI camera."""
import argparse
import csv
import cv2
import numpy as np
from pathlib import Path
from live_fall import detect_live_frames
from window_fall import RollingForest
from upfall_trial import read_zip, ROOT, TRIAL

OUT=ROOT/'outputs/live_low_light'
WEIGHTS=ROOT/'routine_notebooks/yolo11n-pose320_ncnn_model'


def clip(path,rate):
    cap=cv2.VideoCapture(str(path))
    images=[]
    times=[]
    while True:
        ok,im=cap.read()
        if not ok: break
        t=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
        if t>=len(times)/rate:
            images.append(cv2.resize(im,(640,480),interpolation=cv2.INTER_AREA))
            times.append(t)
    cap.release()
    if len(times)<8: raise ValueError(path)
    return times,images


def trials(folder,rate):
    for cam in (1,2):
        meta,frames=read_zip(folder/(TRIAL+str(cam)+'.zip'),rate)
        for mode in ['original','multiply','noisy']:
            from brightness_upfall320 import dim
            yield 'camera'+str(cam),mode,meta['time'],[dim(im,mode,1 if mode=='original' else .7,42+int(i)) for im,i in zip(frames,meta['index'])]
    for cat,num in [('ADL','03'),('ADL','01'),('FALL','01')]:
        times,frames=clip(ROOT/'fall detection data1'/(cat+' MERGED')/(num+'.mp4'),rate)
        for level in [1,.7]:
            yield cat+num,str(level),times,[(im.astype(np.float32)*level).astype(np.uint8) for im in frames]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--folder',type=Path,default=Path.home()/'Downloads')
    ap.add_argument('--baseline',action='store_true')
    ap.add_argument('--rate',type=int,default=8,choices=(3,5,8))
    args=ap.parse_args()
    tag='baseline' if args.baseline else 'adaptive'
    if args.rate!=8: tag+=str(args.rate)
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/(tag+'.csv')).open('w',newline='') as f,(OUT/(tag+'_tracks.csv')).open('w',newline='') as g:
        totals=csv.writer(f)
        detail=csv.writer(g)
        totals.writerow(['clip','lighting','frames','alert_times','peak_score','lying_with_pose','lying_foreground','foreground_ids','other_alerts'])
        detail.writerow(['clip','lighting','seconds','id','x1','y1','x2','y2','confidence','alert'])
        for name,mode,times,frames in trials(args.folder,args.rate):
            forest=RollingForest.load(ROOT/'fall_detection_output/fall_random_forest_live.npz')
            events=[]
            obs=[]
            def observe(t,key,box,conf,alert):
                detail.writerow([name,mode,t,key,*box,conf,int(alert)])
                obs.append((t,key,box,alert))
            detect_live_frames(frames,weights=WEIGHTS,imgsz=320,clock=iter(times).__next__,
                on_event=events.append,on_observation=observe,forest=forest,
                **({} if args.baseline else {'adaptive':True}))
            # Scoring only. The monitored person is at the bottom of Camera 1 while lying.
            lying=[v for v in obs if 4.994<=v[0]<9.874]
            fg=[v for v in lying if v[2][3]>=432]
            row=[name,mode,len(times),' '.join(f"{e['seconds']:.3f}" for e in events),forest.max_score,
                len(set(v[0] for v in lying)) if name.startswith('camera') else '']
            row+=([len(set(v[0] for v in fg)),str(sorted(set(v[1] for v in fg))),sum(v[3] for v in lying if v[2][3]<432)] if name=='camera1' else ['']*3)
            totals.writerow(row)
            print(row,flush=True)
            f.flush()
            g.flush()


if __name__=='__main__': main()
