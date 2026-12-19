"""Paired brightness stress test. Subject 1, Activity 1, Trial 1 only."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from upfall_batch import (MODELS, OUT, REGIONS, TRIAL, YOLO, Path, cv2, torch, np,
                          infer, sequence, save, select)
from upfall_trial import read_zip
from audit_upfall320 import metrics

DEST=OUT/'brightness'
LEVELS=(1.,.9,.8,.7,.5)
JOINTS=['left_shoulder','right_shoulder','left_hip','right_hip']
X=np.arange(256)/255.
LIFT=np.rint(255*X**.65).astype(np.uint8)


def dim(im,method,b,seed):
    if b==1: return im
    if method=='multiply': return (im.astype(np.float32)*b).astype(np.uint8)
    # Match the multiplier at half intensity, then add gain-like noise.
    gamma=1+np.log(b)/np.log(.5)
    signal=(255*X**gamma)[im]
    noise=np.random.default_rng(seed).standard_normal(im.shape,dtype=np.float32)
    return np.clip(np.rint(signal+20*(1-b)*noise),0,255).astype(np.uint8)


def correct(im,kind,clahe):
    if kind=='none': return im
    if kind=='gamma': return cv2.LUT(im,LIFT)
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)
    lab[:,:,0]=clahe.apply(lab[:,:,0])
    return cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)


def passes(kp,threshold):
    torso=kp[:,[5,6,11,12]]
    length=np.linalg.norm(torso[:,2:,:2].mean(1)-torso[:,:2,:2].mean(1),axis=1)
    return ((torso[:,:,2]>=threshold).all(1)&((kp[:,:,2]>=threshold).sum(1)>=5)&(length>=3))


def camera(job):
    folder,cam=job
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    name=TRIAL+str(cam)
    meta,frames=read_zip(folder/(name+'.zip'),8)
    t=meta['time']
    lying=(t>=4.994)&(t<9.874)
    assert lying.sum()==39 and len(t)==80
    model=YOLO(str(MODELS['ncnn']),task='pose')
    clahe=cv2.createCLAHE(clipLimit=2.,tileGridSize=(8,8))
    rows,detail=[],[]
    shape=frames[0].shape
    variants=[('original',1.)]+[(m,b) for b in (.7,.9,.8,.5) for m in ('multiply','gamma_noise')]
    for method,b in variants:
        dark=[dim(im,method,b,42+int(i)) for im,i in zip(frames,meta['index'])]
        for kind in ('none','gamma','clahe'):
            raw=[infer(model,correct(im,kind,clahe)) for im in dark]
            d=sequence(t,np.arange(len(t)),raw,shape,REGIONS[name])
            kp=d['keypoints']
            good={q:passes(kp,q/100) for q in (25,20,15,10,5)}
            assert np.array_equal(good[25],~d['pose_missing'])
            if kind=='none': baseline=good[25]
            info=dict(camera=cam,method=method,level=b,correction=kind)
            for phase,mask in [('lying',lying),('all',np.ones(len(t),bool))]:
                rows.append(dict(**info,phase=phase,**metrics(d,mask),
                    **{'usable_'+str(q):int(g[mask].sum()) for q,g in good.items()},
                    gained=int((mask&good[25]&~baseline).sum()),lost=int((mask&~good[25]&baseline).sum())))
            for j in range(len(t)):
                seen=d['confidence'][j]>0
                reason='usable' if good[25][j] else ('pose_check' if seen else
                    ('no_box' if not raw[j] else ('region' if select(raw[j],None,shape,REGIONS[name]) is None else 'continuity')))
                detail.append(dict(**info,time=t[j],source_index=meta['index'][j],lying=int(lying[j]),
                    outcome=reason,box_conf=d['confidence'][j] if seen else '',
                    **dict(zip(JOINTS,kp[j,[5,6,11,12],2] if seen else ['']*4)),
                    **{'usable_'+str(q):int(g[j]) for q,g in good.items()}))
            print(cam,method,b,kind,rows[-2]['boxes'],rows[-2]['usable'],flush=True)
            save(DEST/f'camera{cam}.csv',rows)
            save(DEST/f'frames{cam}.csv',detail)
    return rows,detail


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    args=ap.parse_args()
    DEST.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        pairs=list(pool.map(camera,[(args.folder,i) for i in (1,2)]))
    save(DEST/'summary.csv',pairs[0][0]+pairs[1][0])
    save(DEST/'frames.csv',pairs[0][1]+pairs[1][1])
