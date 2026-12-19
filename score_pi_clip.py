"""Score a short single-subject MP4 using the same NCNN 320 replay metrics."""
import argparse
from audit_upfall320 import JOINTS, metrics
from upfall_batch import MODELS, OUT, Path, YOLO, cv2, infer, np, save, schedule, sequence, torch


def frames(path):
    cap=cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError(f'Cannot open {path}')
    try:
        while True:
            ok,im=cap.read()
            if not ok: break
            yield cap.get(cv2.CAP_PROP_POS_MSEC)/1000,im
    finally:
        cap.release()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('clip',type=Path)
    ap.add_argument('--fps',type=float,default=8,help='Target Hz, 0 for every frame')
    ap.add_argument('--lying',nargs=2,type=float,metavar=('START','END'),help='Seconds from first frame')
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    if not 0<=args.fps<=240: ap.error('Choose 0 to 240 Hz')
    t=np.array([s for s,_ in frames(args.clip)])
    if len(t)<2 or not np.isfinite(t).all() or np.any(np.diff(t)<=0):
        ap.error('Cannot read increasing frame timestamps. Check MP4 encoding.')
    t-=t[0]
    idx=schedule(t,args.fps,0,42) if args.fps else np.arange(len(t))
    masks={'all':np.ones(len(idx),bool)}
    if args.lying:
        start,end=args.lying
        if not 0<=start<end<=t[-1]+np.median(np.diff(t))+1e-3:
            ap.error(f'Check lying interval. Last frame at {t[-1]:.3f}s.')
        masks['lying']=(t[idx]>=start)&(t[idx]<end)
        if not masks['lying'].any(): ap.error('No sampled frames in interval')
    torch.set_num_threads(2)
    cv2.setNumThreads(1)
    model=YOLO(str(MODELS['ncnn']),task='pose')
    wanted=set(idx)
    raw={}
    for i,(_,im) in enumerate(frames(args.clip)):
        if i not in wanted: continue
        if i==0: shape=im.shape
        if shape!=im.shape: raise ValueError('Video dimensions changed')
        raw[i]=infer(model,im)
    if len(raw)!=len(idx): raise ValueError('Incomplete second decode')
    d=sequence(t,idx,raw,shape,None)
    dest=args.out or OUT/'clips'/args.clip.stem
    dest.mkdir(parents=True,exist_ok=True)
    rows=[]
    for phase,mask in masks.items():
        r=metrics(d,mask)
        rows.append(dict(clip=args.clip.name,phase=phase,target_fps=args.fps,
                         first_s=t[idx][mask][0],last_s=t[idx][mask][-1],**r))
        print(f"{phase}: {r['frames']} samples, {r['boxes']} boxes, pose detected {r['detected_pct']:.2f}%, usable {r['usable_pct']:.2f}%, mean keypoint confidence {r['mean_conf']}")
        print(' '.join(f'{j}={r[j]:.3f}' for j in JOINTS if r[j] is not None))
    save(dest/'summary.csv',rows)
    save(dest/'frames.csv',[dict(index=i,time_s=t[i],box_conf=d['confidence'][j],
        interpolated=d['interpolated'][j],pose_missing=d['pose_missing'][j],
        **dict(zip(JOINTS,d['keypoints'][j,:,2]))) for j,i in enumerate(idx)])
    print(dest)


if __name__=='__main__': main()
