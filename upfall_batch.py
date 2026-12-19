"""Run from HomeCareIOT. Inputs may be directories or individual UP-Fall ZIPs."""
import argparse
import csv
import re
from pathlib import Path
from datetime import datetime
from zipfile import ZipFile
from collections import defaultdict
import cv2
import torch
import numpy as np
from ultralytics import YOLO
from upfall_trial import ROOT, REGIONS, TRIAL

MODELS={'pt':ROOT/'routine_notebooks/yolo11n-pose.pt',
        'ncnn':ROOT/'routine_notebooks/yolo11n-pose320_ncnn_model'}
PAT=re.compile(r'Subject(\d+)Activity(\d+)Trial(\d+)Camera([12])')
OUT=ROOT/'outputs/upfall320'


def schedule(t,fps,jitter,seed):
    rng=np.random.default_rng(seed)
    target=np.r_[0.,np.cumsum(rng.uniform(1-jitter,1+jitter,int(t[-1]*fps/(1-jitter))+2)/fps)]
    target=target[target<=t[-1]]
    right=np.searchsorted(t,target)
    left=np.maximum(right-1,0)
    idx=np.where(t[right]-target<target-t[left],right,left)
    return np.unique(idx)


def degrade(frame,seed):
    rng=np.random.default_rng(seed)
    quality=int(rng.integers(50,91))
    dark=frame.astype(np.float32)*.70+rng.normal(0,6,frame.shape)
    blurred=cv2.blur(np.clip(dark,0,255).astype(np.uint8),(3,1))
    ok,buf=cv2.imencode('.jpg',blurred,[cv2.IMWRITE_JPEG_QUALITY,quality])
    if not ok: raise ValueError('JPEG failed')
    return cv2.imdecode(buf,1),quality


def infer(model,im):
    r=model.predict(im,classes=[0],conf=.20,iou=.55,imgsz=320,rect=False,device='cpu',verbose=False)[0]
    if tuple(model.predictor.imgsz)!=(320,320): raise ValueError('Expected 320 square')
    return [(b,float(c),p) for b,c,p in zip(r.boxes.xyxy.numpy(),r.boxes.conf.numpy(),r.keypoints.data.numpy())]


def select(dets,prev,shape,region=None):
    h,w=shape[:2]
    ranked=[]
    for b,c,p in dets:
        center=(b[:2]+b[2:])/2
        if region and not (region[0]<=center[0]/w<=region[1] and b[3]>=region[2]*h): continue
        score=c*np.sqrt(np.prod(b[2:]-b[:2]))
        if prev is not None:
            scale=max(np.linalg.norm(prev[2:]-prev[:2]),1)
            dist=np.linalg.norm(center-(prev[:2]+prev[2:])/2)/scale
            if dist>1.1: continue
            score/=1+2*dist
        ranked.append((score,b,c,p))
    return max(ranked,key=lambda r:r[0])[1:] if ranked else None


def sequence(t,idx,raw,shape,region):
    n=len(idx)
    box=np.full((n,4),np.nan,np.float32)
    kp=np.full((n,17,3),np.nan,np.float32)
    conf=np.zeros(n,np.float32)
    segment=np.full(n,-1,int)
    last=None
    group=0
    for j,i in enumerate(idx):
        near=last is not None and t[i]-t[idx[last]]<=.75
        choice=select(raw[i],box[last] if near else None,shape,region)
        if choice is None: continue
        box[j],conf[j],kp[j]=choice
        if not near: group+=1
        segment[j]=group
        if near and j>last+1:
            for k in range(last+1,j):
                a=(t[idx[k]]-t[idx[last]])/(t[i]-t[idx[last]])
                box[k]=box[last]*(1-a)+box[j]*a
                segment[k]=group
        last=j
    torso=kp[:,[5,6,11,12]]
    good=(torso[:,:,2]>=.25).all(1)&((kp[:,:,2]>=.25).sum(1)>=5)
    good &= np.linalg.norm(torso[:,2:,:2].mean(1)-torso[:,:2,:2].mean(1),axis=1)>=3
    return dict(time=t[idx],index=idx,box=box,keypoints=kp,confidence=conf,segment=segment,
                pose_missing=~good,interpolated=(conf==0)&np.isfinite(box[:,0]))


def save(path,rows):
    if not rows: return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def run(path,args,models,labels):
    subject,act,trial,cam=map(int,PAT.fullmatch(path.stem).groups())
    meta=dict(subject=subject,activity=act,trial=trial,camera=cam)
    phases=labels.get(path.stem,{})
    region=REGIONS.get(path.stem)
    with ZipFile(path) as z:
        names=[s for s in z.namelist() if not s.endswith('/')]
        if not names or any(not s.endswith('.png') for s in names): raise ValueError(path)
        parse=lambda s:datetime.strptime(Path(s).stem,'%Y-%m-%dT%H_%M_%S.%f')
        names.sort(key=parse)
        t=np.asarray([(parse(s)-parse(names[0])).total_seconds() for s in names])
        if len(t)<2 or min(np.diff(t))<=0: raise ValueError(path)
        grids={'base8':schedule(t,8,0,args.seed)}
        timing=[]
        for rate in (3,5,8):
            grids[str(rate)]=idx=schedule(t,rate,.2,args.seed)
            fall=phases.get(1,[])
            def count(ii):
                return sum(any(a<=t[i]<b for a,b in fall) for i in ii)
            counts=[count(schedule(t,rate,.2,args.seed+j)) for j in range(100)] if phases else []
            timing.append(dict(**meta,fps=rate,sampled=len(idx),falling=count(idx) if phases else '',
                               min100=min(counts,default=''),max100=max(counts,default=''),
                               mean100=np.mean(counts) if counts else ''))
        union=np.unique(np.concatenate(list(grids.values())))
        raw={k:{} for k in ('pt','ncnn','pt_dark','ncnn_dark')}
        quality={}
        for i in union:
            im=cv2.imdecode(np.frombuffer(z.read(names[i]),np.uint8),1)
            if im is None: raise ValueError(names[i])
            if i==0: shape=im.shape
            if im.shape!=shape: raise ValueError('Frame dimensions changed')
            dark,quality[i]=degrade(im,args.seed+int(i))
            for key,model in models.items():
                raw[key][i]=infer(model,im)
                raw[key+'_dark'][i]=infer(model,dark)
    results=[]
    diff=[]
    packed=dict(source_time=t,origin=parse(names[0]).isoformat(),seed=args.seed)
    for grid,idx in grids.items():
        modes={key:sequence(t,idx,values,shape,region) for key,values in raw.items()}
        packed['quality_'+grid]=np.array([quality[i] for i in idx])
        for key,d in modes.items():
            packed.update({key+'_'+grid+'_'+k:v for k,v in d.items()})
        for phase,label in [('all',None),('falling',1),('fallen',2)]:
            if label and label not in phases: continue
            mask=np.ones(len(idx),bool) if not label else np.array([any(a<=s<b for a,b in phases[label]) for s in t[idx]])
            for key,d in modes.items():
                results.append(dict(**meta,grid=grid,phase=phase,mode=key,n=int(mask.sum()),
                    detected=int((d['confidence'][mask]>0).sum()),poses=int((~d['pose_missing'][mask]).sum()),
                    bridged=int(d['interpolated'][mask].sum())))
            a,b=modes['pt'],modes['ncnn']
            x,y=a['keypoints'],b['keypoints']
            good=mask&~a['pose_missing']&~b['pose_missing']
            joint=good[:,None]&(x[:,:,2]>=.25)&(y[:,:,2]>=.25)
            dist=np.linalg.norm(x[joint,:2]-y[joint,:2],axis=1)
            diff.append(dict(**meta,grid=grid,phase=phase,paired=int(good.sum()),joints=len(dist),
                median_px=np.median(dist) if len(dist) else '',p95_px=np.percentile(dist,95) if len(dist) else ''))
    np.savez_compressed(args.out/(path.stem+'.npz'),**packed)
    return timing,results,diff


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs',nargs='+',type=Path)
    ap.add_argument('--subject',type=int,default=1)
    ap.add_argument('--seed',type=int,default=42)
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--labels',type=Path,help='OmniFall up_fall.csv')
    args=ap.parse_args()
    labels=defaultdict(lambda:defaultdict(list))
    if args.labels:
        with args.labels.open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                labels[Path(r['path']).stem][int(r['label'])].append((float(r['start']),float(r['end'])))
    else:
        for camera in ('1','2'):
            labels[TRIAL+camera]={1:[(2.894,4.994)],2:[(4.994,9.874)]}
    paths={}
    for folder in args.inputs:
        for p in (folder.rglob('*.zip') if folder.is_dir() else [folder]):
            m=PAT.fullmatch(p.stem)
            if m and int(m[1])==args.subject:
                if p.stem in paths and p.resolve()!=paths[p.stem].resolve(): raise ValueError('Duplicate '+p.stem)
                paths[p.stem]=p
    if not paths: ap.error('No matching trial ZIP files')
    for name in sorted(paths):
        if name not in labels:
            print(f'{name}: no labels, skipping phase counts. Provide --labels up_fall.csv.')
        if name[:-1]+('2' if name.endswith('1') else '1') not in paths:
            print(f'{name}: other camera missing.')
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    models={k:YOLO(str(p),task='pose') for k,p in MODELS.items()}
    tables=[[],[],[]]
    for name,path in sorted(paths.items()):
        print(name,flush=True)
        for table,rows,file in zip(tables,run(path,args,models,labels),['timing','rates','comparison']):
            table.extend(rows)
            save(args.out/(file+'.csv'),table)
        print('Done',name,flush=True)
    groups=defaultdict(lambda:np.zeros(4,int))
    for r in tables[1]:
        groups[tuple(r[k] for k in ('activity','camera','grid','phase','mode'))]+=np.array([1,r['n'],r['detected'],r['poses']])
    save(args.out/'activities.csv',[dict(activity=a,camera=c,grid=g,phase=p,mode=m,trials=n,
        frames=f,boxes=b,poses=k,pose_rate=k/f if f else '') for (a,c,g,p,m),(n,f,b,k) in groups.items()])

if __name__=='__main__': main()
