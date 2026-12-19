"""Timestamp-based UP-Fall ZIP replay. No source frames are extracted."""
import argparse
import re
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
import torch
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
SIZES = (320, 416)
TRIAL = "Subject1Activity1Trial1Camera"
# Normalized box center bounds and minimum bottom edge, verified on this trial.
REGIONS = {TRIAL+'1':(0,1,.90),TRIAL+'2':(.23,.68,.50)}


def read_zip(path, rate):
    if not re.fullmatch(r"Subject\d+Activity\d+Trial\d+Camera[12]", path.stem):
        raise ValueError(f"Unexpected trial name: {path}")
    with ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if not n.endswith('/'))
        if len(names)<2 or any(Path(n).suffix.lower()!='.png' for n in names):
            raise ValueError("Expected timestamped PNG files")
        stamps = [datetime.strptime(Path(n).stem,"%Y-%m-%dT%H_%M_%S.%f") for n in names]
        order = np.argsort(stamps)
        t = np.array([(stamps[i]-stamps[order[0]]).total_seconds() for i in order])
        gaps = np.diff(t)
        if gaps.min()<=0:
            raise ValueError("Duplicate frame timestamps")
        target = np.arange(int(t[-1]*rate)+1)/rate
        ix = np.array([np.argmin(abs(t-s)) for s in target])
        if len(set(ix))!=len(ix):
            raise ValueError("Requested sampling would duplicate frames. Check gaps or reduce rate.")
        frames=[]
        for j,i in enumerate(order):
            im=cv2.imdecode(np.frombuffer(z.read(names[i]),np.uint8),cv2.IMREAD_COLOR)
            if im is None or (frames and im.shape!=frames[0].shape):
                raise ValueError(f"Invalid or changing frame size in {names[i]}")
            if j in ix: frames.append(im)
    print(path.stem, len(t),frames[0].shape, t[-1],1/gaps.mean(),
          'gap ms min,median,p95,max',1000*np.percentile(gaps,[0,50,95,100]),
          'over 100 ms',[(float(t[i]),float(t[i+1])) for i in np.where(gaps>.1)[0]],flush=True)
    return dict(source_time=t,time=t[ix],target=target,index=ix,origin=stamps[order[0]].isoformat(),
                sizes=SIZES,rate=rate),frames


def measure(data,frames,roi):
    n=len(frames)
    box=np.full((2,n,4),np.nan,np.float32)
    kp=np.full((2,n,17,3),np.nan,np.float32)
    ids=np.full((2,n),-1,np.int32)
    conf=np.zeros((2,n),np.float32)
    counts=np.zeros((2,n),np.int16)
    raw=[]
    for j,size in enumerate(SIZES):
        model=YOLO(str(ROOT/'routine_notebooks/yolo11n-pose.pt'))
        for i,im in enumerate(frames):
            r=model.track(im,persist=True,tracker='bytetrack.yaml',classes=[0],
                          conf=.20,iou=.55,imgsz=size,rect=False,verbose=False,device='cpu')[0]
            if tuple(model.predictor.imgsz)!=(size,size):
                raise ValueError(f"Unexpected inference size {model.predictor.imgsz}")
            counts[j,i]=len(r.boxes)
            if not counts[j,i]: continue
            h,w=im.shape[:2]
            candidates=[]
            for k,b in enumerate(r.boxes.xyxy.tolist()):
                tid=int(r.boxes.id[k]) if r.boxes.id is not None else -1
                raw.append([size,i,tid,float(r.boxes.conf[k]),*b,*r.keypoints.data[k].flatten().tolist()])
                if roi is None or (roi[0] <= (b[0]+b[2])/(2*w) <= roi[1] and b[3]>=roi[2]*h):
                    candidates.append(k)
            if not candidates: continue
            if roi is None and len(candidates)>1:
                raise ValueError("Multiple people: supply --roi xmin xmax min_bottom as image fractions")
            k=max(candidates,key=lambda a:float(r.boxes.conf[a]))
            box[j,i]=r.boxes.xyxy[k].numpy()
            conf[j,i]=float(r.boxes.conf[k])
            kp[j,i]=r.keypoints.data[k].numpy()
            if r.boxes.id is not None: ids[j,i]=int(r.boxes.id[k])
        print(size,'boxes',np.sum(counts[j]>0),'multiple',np.sum(counts[j]>1),flush=True)
    torso=kp[:,:,[5,6,11,12]]
    valid=(torso[...,2]>=.25).all(axis=2)&(np.sum(kp[...,2]>=.25,axis=2)>=5)
    hips=torso[:,:,2:,:2].mean(axis=2)
    delta=hips-torso[:,:,:2,:2].mean(axis=2)
    valid &= np.linalg.norm(delta,axis=2)>=3
    angle=np.degrees(np.arctan2(abs(delta[...,0]),abs(delta[...,1])))
    data.update(box=box,keypoints=kp,track_id=ids,pose_missing=~valid,confidence=conf,
                count=counts,angle=np.where(valid,angle,np.nan),
                hip_height=np.where(valid,1-hips[...,1]/frames[0].shape[0],np.nan),
                image_hw=frames[0].shape[:2],detections=np.asarray(raw,np.float32).reshape(-1,59),
                roi=np.asarray(roi if roi else []))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('zips',nargs='+',type=Path)
    ap.add_argument('--fps',type=float,default=8)
    ap.add_argument('--out',type=Path,default=ROOT/'outputs/upfall')
    ap.add_argument('--render-only',action='store_true')
    ap.add_argument('--roi',type=float,nargs=3)
    ap.add_argument('--fallen',type=float,nargs=2,help='Start and end seconds relative to first PNG')
    args=ap.parse_args()
    if not np.isfinite(args.fps) or args.fps<=0: ap.error('Expected positive FPS')
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    args.out.mkdir(exist_ok=True,parents=True)
    for path in args.zips:
        data,frames=read_zip(path,args.fps)
        dest=args.out/(path.stem+'.npz')
        if args.render_only:
            with np.load(dest,allow_pickle=False) as saved:
                for key in data: np.testing.assert_array_equal(saved[key],data[key])
                data=dict(saved)
        else:
            measure(data,frames,args.roi or REGIONS.get(path.stem))
            np.savez_compressed(dest,**data)
        render(data,frames,dest,args.fallen)


def render(data,frames,dest,fallen):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t=data['time']
    known=dest.stem in REGIONS
    if fallen is None and known: fallen=(4.994,9.874)
    if fallen and not 0<=fallen[0]<fallen[1]<=data['source_time'][-1]:
        raise ValueError("Fallen interval outside source timestamps")
    fig,axes=plt.subplots(2,1,figsize=(10,5),sharex=True,layout='constrained')
    fig.suptitle(dest.stem+'   /   Gaps indicate missing torso measurements')
    for ax,key,label,limit in zip(axes,['angle','hip_height'],
                                  ['Torso from vertical (degrees)','Hip height (% of image)'],[90,100]):
        if known and fallen[0]==4.994:
            ax.axvspan(2.894,4.994,color='#fbad41',alpha=.18,label='OmniFall fall')
        if fallen: ax.axvspan(*fallen,color='#a4bdc3',alpha=.22,label='Fallen')
        for j,color in enumerate(['#007773','#b73e64']):
            ax.plot(t,data[key][j]*(100 if limit==100 else 1),'.-',ms=4,lw=1.5,
                    color=color,label=str(SIZES[j]))
        ax.set(ylabel=label,ylim=(-2,limit+2),xlim=(0,data['source_time'][-1]))
        ax.grid(alpha=.2)
    axes[0].legend(ncol=4,loc='upper left',fontsize=8)
    axes[1].set_xlabel('Seconds from first PNG')
    fig.savefig(dest.with_suffix('.png'),dpi=150)
    plt.close(fig)
    times=[.1,2.89,3.35,3.75,4.1,4.45,4.99,6,8,9.6] if known else np.linspace(0,t[-1],10)
    edges=[(0,1),(0,2),(1,3),(2,4),(5,6),(5,7),(7,9),(6,8),(8,10),
           (5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16)]
    rows=[]
    for group in (times[:5],times[5:]):
        for j,size in enumerate(SIZES):
            tiles=[]
            for value in group:
                i=int(np.argmin(abs(t-value)))
                frame=frames[i].copy()
                pts=data['keypoints'][j,i]
                for a,b in edges:
                    if pts[a,2]>=.25 and pts[b,2]>=.25:
                        cv2.line(frame,tuple(pts[a,:2].astype(int)),tuple(pts[b,:2].astype(int)),(255,80,0),5)
                for x,y,c in pts:
                    if c>=.25: cv2.circle(frame,(int(x),int(y)),5,(0,255,255),-1)
                tid=int(data['track_id'][j,i])
                note=f"ID {tid}" if tid>=0 else "no ID"
                if data['pose_missing'][j,i]: note+=" / missing"
                tile=cv2.copyMakeBorder(cv2.resize(frame,(320,240)),29,0,0,0,0,value=(43,34,22))
                cv2.putText(tile,f"{size}   {t[i]:.3f}s   {note}",(8,20),0,.49,(240,245,245),1,cv2.LINE_AA)
                tiles.append(tile)
            rows.append(np.hstack(tiles))
    cv2.imwrite(str(dest.with_name(dest.stem+'_sheet.jpg')),np.vstack(rows))
    if fallen:
        mask=(t>=fallen[0])&(t<fallen[1])
        for j,size in enumerate(SIZES):
            print(size,'fallen samples, boxes, tracked, torso, tracked torso',
                  mask.sum(),(data['confidence'][j,mask]>0).sum(),(data['track_id'][j,mask]>=0).sum(),
                  (~data['pose_missing'][j,mask]).sum(),
                  ((~data['pose_missing'][j,mask])&(data['track_id'][j,mask]>=0)).sum())


if __name__=='__main__': main()
