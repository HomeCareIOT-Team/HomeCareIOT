"""Offline, split-aware feature preparation. No model fitting or deployment.

Input windows are already selected/labeled; this module never changes their times.
Use --help for the manifest interface. Missing masks are authoritative when supplied.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from live_fall import pose_sample
from temporal_forest import features as temporal_features
from window_fall import window_features

# COCO: nose; L/R eyes, ears, shoulders, elbows, wrists, hips, knees, ankles.
SWAP = np.array([0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15])


def mirror_pose(keypoints, boxes, *, width, normalized=False, missing=None,
                velocities=None):
    """Return mirrored (T,17,3) x/y/conf, boxes, missing mask and optional vx/vy.

    No confidence threshold is applied. Without an explicit mask, NaN/Inf,
    zero confidence and (0,0) sentinel joints are missing. Missing tuples are
    swapped intact, never reflected or filled. Keep the returned mask downstream.
    """
    kp = np.asarray(keypoints)
    bb = np.asarray(boxes)
    if kp.ndim != 3 or kp.shape[1:] != (17, 3) or bb.shape != (len(kp), 4):
        raise ValueError('Expected keypoints (T,17,3) and boxes (T,4)')
    if not np.issubdtype(kp.dtype, np.floating) or not np.issubdtype(bb.dtype, np.floating):
        raise ValueError('Coordinates must be floating point')
    if not np.isfinite(width) or width <= 0:
        raise ValueError('A positive frame width is required')
    bad = ~np.isfinite(kp).all(axis=-1) | (kp[..., 2] <= 0)
    if missing is None:
        bad |= np.all(kp[..., :2] == 0, axis=-1)
    else:
        mask = np.asarray(missing)
        if mask.shape != kp.shape[:2] or mask.dtype != np.bool_:
            raise ValueError('missing must be a boolean (T,17) mask')
        bad |= mask
    out = kp[:, SWAP].copy()
    out_missing = bad[:, SWAP].copy()
    extent = 1. if normalized else float(width)
    out[..., 0] = np.where(out_missing, out[..., 0], extent - out[..., 0])
    out_boxes = bb.copy()
    valid_boxes = np.isfinite(bb).all(axis=1) & (bb[:, 2] > bb[:, 0]) & (bb[:, 3] > bb[:, 1])
    out_boxes[valid_boxes, 0] = extent - bb[valid_boxes, 2]
    out_boxes[valid_boxes, 2] = extent - bb[valid_boxes, 0]
    out_velocity = None
    if velocities is not None:
        vel = np.asarray(velocities)
        if vel.shape != kp.shape[:2] + (2,):
            raise ValueError('velocities must be (T,17,2), ordered vx,vy')
        out_velocity = vel[:, SWAP].copy()
        out_velocity[..., 0] = np.where(out_missing, out_velocity[..., 0], -out_velocity[..., 0])
    return out, out_boxes, out_missing, out_velocity


@dataclass(frozen=True)
class Config:
    mirror_training: bool = False
    feature_set: str = 'rolling10'


@dataclass(frozen=True)
class Window:
    window_id: str
    video_id: str
    dataset: str
    subject: str
    camera: str
    label: str
    held: bool
    times: np.ndarray
    keypoints: np.ndarray
    boxes: np.ndarray
    missing: np.ndarray
    pose_missing: np.ndarray
    width: float
    height: float
    normalized: bool = False
    weight: float = 1.


def derive(window, feature_set):
    """Use existing feature functions after augmentation; no live-code edits."""
    kp, boxes = window.keypoints.copy(), window.boxes.copy()
    if window.normalized:
        kp[..., 0] *= window.width
        kp[..., 1] *= window.height
        boxes *= np.array([window.width, window.height, window.width, window.height])
    # The live extractor consumes confidences, not an explicit missing mask.
    # Mask only on a copy; preserve the original raw confidence values.
    invalid = window.missing | ~np.isfinite(kp).all(axis=-1) | (kp[..., 2] <= 0)
    kp[..., 2][invalid] = 0
    samples = []
    for t, k, box, absent in zip(window.times, kp, boxes, window.pose_missing):
        if absent or not np.isfinite(box).all():
            continue
        sample = pose_sample(box, k[:, :2], k[:, 2], window.height, float(t))
        if sample is not None:
            samples.append(sample)
    if not samples:
        return None
    if feature_set == 'rolling10':
        return window_features(samples)
    if feature_set == 'temporal15':
        # Existing temporal extractor keeps its own two-second support unchanged.
        return temporal_features(samples)
    raise ValueError('feature_set must be rolling10 or temporal15')


def validate(window):
    n = len(window.times)
    if window.keypoints.shape != (n, 17, 3) or window.boxes.shape != (n, 4):
        raise ValueError('Raw COCO-17 coordinates required; aggregate traces cannot be mirrored')
    if not np.issubdtype(window.keypoints.dtype,np.floating) or not np.issubdtype(window.boxes.dtype,np.floating):
        raise ValueError('Coordinates must be floating point')
    if window.missing.shape != (n, 17) or window.pose_missing.shape != (n,):
        raise ValueError('Missing masks do not match the window')
    if window.missing.dtype != np.bool_ or window.pose_missing.dtype != np.bool_:
        raise ValueError('Missing masks must be boolean')
    if n == 0 or not np.isfinite(window.times).all() or np.any(np.diff(window.times) <= 0):
        raise ValueError('Window timestamps must be finite and strictly increasing')
    if not np.isfinite([window.width, window.height, window.weight]).all() or min(window.width, window.height) <= 0 or window.weight < 0:
        raise ValueError('Invalid image dimensions or sample weight')
    if window.label not in {'positive','fallen','ignored','negative'}:
        raise ValueError('Preserve explicit positive/fallen/ignored/negative labels')
    if type(window.held) is not bool:
        raise ValueError('held must be explicitly reviewed true or false')


def prepare(windows, subject_splits, config=Config()):
    """Augment only after an explicit dataset/subject split; never split copies.

    Returns feature rows and a provenance summary. Ignored training windows are
    retained with zero weight, never mirrored. Held windows yield no feature rows.
    Mirrored and original copies share the original sample's total weight.
    """
    if config.feature_set not in {'rolling10','temporal15'}:
        raise ValueError('Unknown feature set')
    result, ids, held = [], set(), []
    for window in windows:
        validate(window)
        identity = (window.dataset, window.window_id)
        if identity in ids:
            raise ValueError('Duplicate source window ID')
        ids.add(identity)
        if window.held:
            held.append(identity)
            continue
        split = subject_splits.get((window.dataset, window.subject))
        if split not in {'train','validation','test'}:
            raise ValueError('Each eligible subject needs one explicit split')
        ignored = split == 'train' and window.label == 'ignored'
        augment = config.mirror_training and split == 'train' and not ignored
        variants = [(window, False)]
        if augment:
            kp, box, missing, _ = mirror_pose(window.keypoints, window.boxes,
                width=window.width, normalized=window.normalized, missing=window.missing)
            variants.append((replace(window, keypoints=kp, boxes=box, missing=missing), True))
        for variant, mirrored in variants:
            result.append(dict(window=variant, split=split, mirrored=mirrored,
                weight=0. if ignored else window.weight/len(variants),
                features=None if ignored else derive(variant, config.feature_set)))
    summary = {'held_windows_excluded': len(held), 'mirror_training': config.mirror_training}
    for split in ('train','validation','test'):
        rr = [r for r in result if r['split'] == split]
        summary[split] = dict(rows=len(rr), mirrored_rows=sum(r['mirrored'] for r in rr),
            source_windows=len({(r['window'].dataset,r['window'].window_id) for r in rr}),
            clips=len({(r['window'].dataset,r['window'].video_id) for r in rr}),
            subjects=len({(r['window'].dataset,r['window'].subject) for r in rr}))
    return result, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--windows', type=Path, required=True, help='JSON list of labeled windows with raw NPZ paths')
    parser.add_argument('--splits', type=Path, required=True, help='CSV dataset,subject,split; one row per subject')
    parser.add_argument('--output', type=Path, required=True, help='New preparation directory; existing paths refused')
    parser.add_argument('--mirror-training', action='store_true', help='Off by default; train partition only')
    parser.add_argument('--feature-set', choices=['rolling10','temporal15'], default='rolling10')
    args = parser.parse_args()
    splits = {}
    with args.splits.open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            key = (row['dataset'],row['subject'])
            if key in splits:
                raise ValueError('Duplicate subject split; both cameras must stay together')
            splits[key] = row['split']
    windows = []
    inventory_path = ROOT/'outputs/fall_type_inventory/definition_review/clips.csv'
    inventory = {}
    if inventory_path.exists():
        with inventory_path.open(encoding='utf-8-sig') as f:
            inventory = {(r['dataset'],r['video_id']):r for r in csv.DictReader(f)}
    for row in json.loads(args.windows.read_text(encoding='utf-8')):
        row = dict(row)
        reviewed = inventory.get((row['dataset'],row['video_id']))
        if reviewed is not None:
            if str(row['subject']) != reviewed['subject']:
                raise ValueError('Subject conflicts with reviewed inventory')
            if row['held'] != (reviewed['interval_review_required']=='True'):
                raise ValueError('Held status conflicts with reviewed inventory')
        elif row['dataset']=='GMDCSA24' and '/Fall/' in row['video_id']:
            raise ValueError('GMDCSA24 fall clip missing from reviewed inventory')
        path = args.windows.parent / row.pop('npz')
        with np.load(path, allow_pickle=False) as data:
            for name in ('times','keypoints','boxes','missing','pose_missing'):
                row[name] = data[name].copy()
        windows.append(Window(**row))
    records, summary = prepare(windows, splits, Config(args.mirror_training,args.feature_set))
    args.output.mkdir(parents=True, exist_ok=False)
    size = 10 if args.feature_set == 'rolling10' else 15
    np.savez_compressed(args.output/'features.npz',
        features=np.array([r['features'] if r['features'] is not None else np.full(size,np.nan) for r in records], dtype=np.float32).reshape(-1,size),
        usable=np.array([r['features'] is not None for r in records]))
    provenance = [dict(dataset=r['window'].dataset,video_id=r['window'].video_id,
        subject=r['window'].subject,camera=r['window'].camera,window_id=r['window'].window_id,
        label=r['window'].label,split=r['split'],mirrored=r['mirrored'],weight=r['weight']) for r in records]
    (args.output/'rows.json').write_text(json.dumps(provenance,indent=2))
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
