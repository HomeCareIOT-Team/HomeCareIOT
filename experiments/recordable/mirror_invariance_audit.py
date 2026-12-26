"""Read-only feature comparison on cached raw poses; never fits a model."""
import csv
import hashlib
import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import sys

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.recordable.endtime_coverage import label_at
from experiments.recordable.mirror_training import Window, mirror_pose, derive
from window_fall import FEATURE_NAMES
from temporal_forest import NAMES

OUT = ROOT/'outputs/mirror_invariance_audit'


def save(name, rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    inventory=list(csv.DictReader((ROOT/'outputs/fall_type_inventory/definition_review/clips.csv').open(encoding='utf-8-sig')))
    cache_subjects={r['clip']:r for r in csv.DictReader((ROOT/'outputs/temporal_audit/subjects.csv').open())}
    candidates={2.:defaultdict(list),2.5:defaultdict(list)}
    gaps=[];checked=[];rejected=defaultdict(int)
    for row in inventory:
        if row['interval_review_required']=='True' or row['subject'] not in {'1','2','3'}:
            continue
        cache_row=cache_subjects[row['merged_id']]
        assert cache_row['subject']=='Subject '+row['subject']
        video=ROOT/'fall detection data1/FALL MERGED'/(row['merged_id'].split('_')[1]+'.mp4')
        assert hashlib.sha256(video.read_bytes()).hexdigest()==row['sha256']==cache_row['sha256']
        data=json.loads((ROOT/'outputs/temporal_audit'/(row['merged_id']+'.json')).read_text())
        cap=cv2.VideoCapture(str(video))
        if not cap.isOpened():raise RuntimeError(video)
        width=cap.get(cv2.CAP_PROP_FRAME_WIDTH);height=cap.get(cv2.CAP_PROP_FRAME_HEIGHT);cap.release()
        assert height==data['height'] and width>0
        times=np.array([frame[1] for frame in data['frames']])
        assert len(times)>1 and np.all(np.diff(times)>0)
        gaps.extend(np.diff(times).tolist())
        checked.append(dict(video_id=row['video_id'],subject=row['subject'],frames=len(times),
            duration_s=float(times[-1]-times[0]),effective_sample_fps=float((len(times)-1)/(times[-1]-times[0])),
            width=width,height=height))
        tracks=defaultdict(list)
        for _,t,people in data['frames']:
            for track,confidence,box,xy,pc in people:
                if track is None:continue
                kp=np.column_stack([np.asarray(xy,float),np.asarray(pc,float)])
                assert kp.shape==(17,3)
                tracks[track].append((t,np.asarray(box,float),kp))
        falls=json.loads(row['fall_intervals']);fallen=json.loads(row['fallen_intervals'])
        for length in candidates:
            for track,observations in tracks.items():
                for end,_,_ in observations:
                    if end-times[0]<length:continue
                    label=label_at(end,falls,fallen,.5)
                    if label=='ignored':continue
                    history=[o for o in observations if end-length-1e-9<=o[0]<=end+1e-9]
                    kp=np.stack([o[2] for o in history]);boxes=np.stack([o[1] for o in history])
                    missing=~np.isfinite(kp).all(axis=-1)|(kp[...,2]<=0)|np.all(kp[...,:2]==0,axis=-1)
                    w=Window(window_id=f"{row['merged_id']}:{track}:{end:.9f}:{length}",
                        video_id=row['video_id'],dataset=row['dataset'],subject=row['subject'],camera=row['camera'],
                        label=label,held=False,times=np.array([o[0] for o in history]),keypoints=kp,boxes=boxes,
                        missing=missing,pose_missing=np.zeros(len(history),bool),width=width,height=height)
                    original={kind:derive(w,kind) for kind in ('rolling10','temporal15')}
                    if any(x is None or not np.isfinite(x).all() for x in original.values()):
                        rejected[str(length)]+=1;continue
                    candidates[length][row['video_id']].append((w,original))
    rng=np.random.default_rng(42)
    differences=[];manifest=[];aggregate=[]
    for length,by_clip in candidates.items():
        # Round-robin clips so long recordings do not dominate this numerical audit.
        for bucket in by_clip.values():rng.shuffle(bucket)
        chosen=[]
        keys=list(by_clip);rng.shuffle(keys)
        while len(chosen)<300 and any(by_clip.values()):
            for key in keys:
                if by_clip[key] and len(chosen)<300:chosen.append(by_clip[key].pop())
        if len(chosen)<300:raise RuntimeError(f'Only {len(chosen)} usable windows at {length}s; need 300')
        values={kind:[] for kind in ('rolling10','temporal15')}
        for w,original in chosen:
            kp,boxes,missing,_=mirror_pose(w.keypoints,w.boxes,width=w.width,missing=w.missing)
            mirrored=replace(w,keypoints=kp,boxes=boxes,missing=missing)
            for kind,names in (('rolling10',FEATURE_NAMES),('temporal15',NAMES)):
                other=derive(mirrored,kind)
                if other is None or not np.isfinite(other).all():raise AssertionError('Mirror changed feature availability')
                delta=np.abs(original[kind].astype(float)-other.astype(float));values[kind].append(delta)
                for name,a,b,d in zip(names,original[kind],other,delta):
                    differences.append(dict(window_id=w.window_id,window_s=length,feature_set=kind,feature=name,
                        original=float(a),mirrored=float(b),absolute_difference=float(d)))
            manifest.append(dict(window_id=w.window_id,video_id=w.video_id,dataset=w.dataset,subject=w.subject,
                camera=w.camera,split='train (existing fold holding out Subject 4)',label=w.label,
                window_s=length,end_s=float(w.times[-1]),observed_span_s=float(w.times[-1]-w.times[0]),
                observations=len(w.times),missing_joints=int(w.missing.sum())))
        for kind,names in (('rolling10',FEATURE_NAMES),('temporal15',NAMES)):
            array=np.asarray(values[kind])
            for i,name in enumerate(names):
                aggregate.append(dict(window_s=length,feature_set=kind,feature=name,windows=len(chosen),
                    max_abs_difference=float(array[:,i].max()),mean_abs_difference=float(array[:,i].mean()),
                    exact_equal_windows=int(np.count_nonzero(array[:,i]==0))))
    save('feature_differences.csv',aggregate);save('per_window_features.csv',differences)
    save('sampled_windows.csv',manifest);save('source_cadence.csv',checked)
    summary=dict(windows=len(manifest),clips=len({r['video_id'] for r in manifest}),
        subjects=sorted({r['subject'] for r in manifest}),all_exactly_equal=all(r['max_abs_difference']==0 for r in aggregate),
        maximum_difference=max(r['max_abs_difference'] for r in aggregate),cache_gap_median_s=float(np.median(gaps)),
        cache_gap_min_s=min(gaps),cache_gap_max_s=max(gaps),unusable_candidates=dict(rejected),
        labels={label:sum(r['label']==label for r in manifest) for label in sorted({r['label'] for r in manifest})})
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    report=['# Mirror-invariance audit — no training','',
        '600 real cached windows: 300 trailing 2 s and 300 trailing 2.5 s. Subject 4 is excluded; subjects 1–3 are the training side of an existing leave-one-subject-out fold in train_temporal.py. This is an audit fold, not a newly selected final deployment split. Only interval-clear GMDCSA24 fall-containing clips are sampled. Ignored endpoints (±0.5 s) and all nine held clips are excluded. Labels are copied from OmniFall end-time rules. Unknown-type clips may remain as audit inputs.',
        '',f"Unique source clips: {summary['clips']}; subjects: {', '.join(summary['subjects'])}. Windows overlap and are not independent examples. No augmented clips or subjects are counted.",
        '',f"Source is the existing raw temporal_audit JSON cache, not the reduced fresh 8 FPS traces. Median source sampling gap is {summary['cache_gap_median_s']:.6f} s (range {summary['cache_gap_min_s']:.6f}–{summary['cache_gap_max_s']:.6f} s). No interpolation, duplication or 8 FPS claim is made for this mirror check. See source_cadence.csv for per-video rates. The separate retention audit uses the fresh 8 Hz timestamps.",
        '', 'The raw cache has per-person tracks rather than an explicit absent-person row. Windows retain available observations from one track without filling gaps. This checks numerical symmetry, not pose quality, classifier accuracy or identity correctness. Require both feature vectors to be finite; rejected candidates are recorded in summary.json. Seed 42 and round-robin clip selection limit domination by long clips.',
        '', 'Image dimensions come from the actual video; source video SHA-256 must match both the inventory and raw-cache subject manifest. Mirror x, box and COCO pairs before the unmodified feature functions. Existing missing masks are preserved. The temporal15 function still applies its existing internal two-second support even to a 2.5 s input.',
        '',f"All sampled features exactly equal: {summary['all_exactly_equal']}. Largest absolute difference: {summary['maximum_difference']:.12g}. Differences are computed after the feature functions return their normal float32 vectors. Exact equality here is empirical, not a proof for every possible input or model.",
        '', 'The production augmentation flag remains off. No fitting, model loading for inference, deployment, threshold changes or live/window configuration edits occurred.',
        '', '| Window (s) | Feature set | Feature | Max absolute difference | Mean absolute difference | Exact equal / tested |',
        '|---:|---|---|---:|---:|---:|']
    for r in aggregate:
        report.append(f"| {r['window_s']} | {r['feature_set']} | {r['feature']} | {r['max_abs_difference']:.12g} | {r['mean_abs_difference']:.12g} | {r['exact_equal_windows']} / {r['windows']} |")
    (OUT/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
