"""Verify runtime dispatch and isolate degradations on the two pilot archives."""
from itertools import combinations
from time import perf_counter_ns
import argparse
import ncnn
from upfall_batch import (MODELS, OUT, REGIONS, TRIAL, YOLO, Path, cv2, torch, np,
                          infer, sequence, save, degrade)
from upfall_trial import read_zip

EFFECTS=('brightness','noise','blur','jpeg')
JOINTS='nose left_eye right_eye left_ear right_ear left_shoulder right_shoulder left_elbow right_elbow left_wrist right_wrist left_hip right_hip left_knee right_knee left_ankle right_ankle'.split()


def transform(im,seed,effects):
    rng=np.random.default_rng(seed)
    quality=int(rng.integers(50,91))
    if 'brightness' in effects:
        im=im.astype(np.float32)*.70
    if 'noise' in effects:
        im=im+rng.normal(0,6,im.shape)
    if im.dtype!=np.uint8:
        im=np.clip(im,0,255).astype(np.uint8)
    if 'blur' in effects:
        im=cv2.blur(im,(3,1))
    if 'jpeg' in effects:
        ok,data=cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,quality])
        if not ok: raise ValueError('JPEG failed')
        im=cv2.imdecode(data,1)
    return im


def metrics(d,mask):
    seen=(d['confidence']>0)&mask
    kp=d['keypoints'][:,:,2]
    detected=seen&(kp>=.25).any(1)
    n=int(mask.sum())
    if not n: raise ValueError('No samples in requested interval')
    means=kp[seen].mean(0) if seen.any() else [None]*17
    return dict(frames=n,boxes=int(seen.sum()),detected=int(detected.sum()),
                usable=int((~d['pose_missing']&mask).sum()),detected_pct=100*detected.sum()/n,
                usable_pct=100*(~d['pose_missing']&mask).sum()/n,
                mean_conf=float(kp[seen].mean()) if seen.any() else None,**dict(zip(JOINTS,means)))


def instrument(key,model,im):
    for _ in range(5): infer(model,im)
    auto=model.predictor.model
    backend=auto.backend
    native=backend.net if key=='ncnn' else backend.model
    assert isinstance(native,ncnn.Net if key=='ncnn' else torch.nn.Module)
    info=dict(path=str(MODELS[key].resolve()),backend=type(backend).__name__,
              runtime=type(native).__module__+'.'+type(native).__name__,device=str(backend.device))
    print(info,flush=True)
    forward=backend.forward
    times=[]
    def measured(x,*args,**kwargs):
        assert tuple(x.shape)==(1,3,320,320)
        start=perf_counter_ns()
        out=forward(x,*args,**kwargs)
        times.append((perf_counter_ns()-start)/1e6)
        return out
    backend.forward=measured
    return info,times


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    dest=OUT/'audit'
    folder=ap.parse_args().folder
    dest.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    models={k:YOLO(str(p),task='pose') for k,p in MODELS.items()}
    timings=[]
    results=[]
    diffs=[]
    data={}
    for cam in (1,2):
        name=TRIAL+str(cam)
        meta,frames=read_zip(folder/(name+'.zip'),8)
        t=meta['time']
        idx=np.arange(len(t))
        shape=frames[0].shape
        data[cam]=(name,meta,frames)
        if cam==1:
            probes={k:instrument(k,m,frames[0]) for k,m in models.items()}
        clean={}
        for k,m in models.items():
            info,ms=probes[k]
            raw=[]
            for j,im in enumerate(frames):
                count=len(ms)
                raw.append(infer(m,im))
                assert len(ms)==count+1
                timings.append(dict(camera=cam,source_index=meta['index'][j],time=t[j],
                                    model=k,**info,forward_ms=ms[-1]))
            clean[k]=sequence(t,idx,raw,shape,REGIONS[name])
            print(cam,k,'ms/image mean median p95',np.mean(ms[-len(t):]),np.percentile(ms[-len(t):],[50,95]),flush=True)
        a,b=clean.values()
        x,y=a['keypoints'],b['keypoints']
        joint=(~a['pose_missing']&~b['pose_missing'])[:,None]&(x[:,:,2]>=.25)&(y[:,:,2]>=.25)
        dist=np.linalg.norm(x[joint,:2]-y[joint,:2],axis=1)
        row=dict(camera=cam,joints=len(dist),median=np.median(dist),p95=np.percentile(dist,95),
                 max_px=dist.max(),pt_boxes=int((a['confidence']>0).sum()),ncnn_boxes=int((b['confidence']>0).sum()))
        print(row,flush=True)
        diffs.append(row)
        data[cam]+=(b,)
    save(dest/'forward.csv',timings)
    save(dest/'differences.csv',diffs)
    for size in (0,1,4,2,3):
        for effects in combinations(EFFECTS,size):
            for cam,(name,meta,frames,clean) in data.items():
                t=meta['time']
                mask=(t>=4.994)&(t<9.874)
                d=clean
                if effects:
                    raw=[]
                    for i,im in zip(meta['index'],frames):
                        seed=42+int(i)
                        inp=transform(im,seed,effects)
                        if size==4: assert np.array_equal(inp,degrade(im,seed)[0])
                        raw.append(infer(models['ncnn'],inp))
                    d=sequence(t,np.arange(len(t)),raw,frames[0].shape,REGIONS[name])
                label='+'.join(effects) or 'original'
                for phase,keep in [('lying',mask),('all',np.ones(len(t),bool))]:
                    row=metrics(d,keep)
                    results.append(dict(camera=cam,effects=label,phase=phase,**row))
                    if phase=='lying': print(cam,label,row['boxes'],row['usable'],flush=True)
                save(dest/'ablation.csv',results)


if __name__=='__main__': main()
