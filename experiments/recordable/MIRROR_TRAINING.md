# Left/right mirroring — offline preparation only

No training or deployment was run. The new entry point is `python -m experiments.recordable.mirror_training`. `--mirror-training` is off by default. This adds a label-aware, split-aware preparation stage for the pending training work. It does not retrofit the old `train_fall_model.py` video-random split or `train_temporal.py` weak clip labels. Those legacy trainers are not the approved end-time labeling workflow and remain unchanged.

## Inspection of the existing code

- YOLO11n-Pose uses COCO-17: nose; left/right eyes, ears, shoulders, elbows, wrists, hips, knees and ankles. Index pairs are (1,2), (3,4), (5,6), (7,8), (9,10), (11,12), (13,14), (15,16). Nose stays index 0.
- Raw `keypoints.xy` is `(people,17,2)` in original-image pixels. Confidence is `(people,17)`. Top-left origin, x rightward, y downward. Boxes are pixel xyxy. These are not 320-pixel model-input coordinates merely because inference uses imgsz=320.
- `outputs/temporal_audit/*.json` stores variable-length frames with per-person ID, box confidence, pixel box, `(17,2)` points and `(17,)` confidence. The inspected cache contains image height but not width. Obtain width from the source video or explicit capture metadata; do not assume 640 or a square image.
- Histories are variable length, with missing detections omitted. There is no existing fixed `(N,T,17,3)` training tensor. The old clip forest trains on `(N,10)` features; the temporal forest on `(N,15)` features. A 2 s interval at 8 Hz is nominally 16 sampling periods, but endpoint-inclusive storage may contain 17 observations. This change does not choose endpoints, resample, pad, crop or change windows.
- The new raw window interface uses `(T,17,3)` ordered x/y/confidence, `(T,4)` boxes, `(T,)` times, `(T,17)` boolean joint-missing mask and `(T,)` pose-missing mask. Variable T is supported. One already-selected person's window is passed per record; identity selection is not changed.
- Existing missing representations vary: absent detection, low-confidence keypoints, zero coordinate sentinels, and NaNs in reduced audit traces. `pose_sample` uses confidence >=0.25, at least five joints and one shoulder plus one hip. It returns None if the pose is insufficient; missing head height is None. The fresh `outputs/onset8` NPZs have reduced hip/angle/height summaries and NaNs, so cannot be used as raw augmentation inputs.
- `PoseSample` normalizes hip/head y and box height by image height. All four box coordinates are also divided by image height for association; they are not x/width normalized. Mirroring happens on raw coordinates before this conversion.

The 10 rolling features are max/mean box aspect, max/mean unsigned torso angle, max/mean hip y, maximum downward step, horizontal fraction, upright-to-horizontal transition and mean pose confidence.

The 15 temporal features are hip speed, head speed, tilt change, aspect change, transition time, hip drop, height ratio, tilt, aspect, pose confidence, head visibility, tilt speed, aspect speed, maximum sample gap and horizontal fraction. Hip/head speeds are vertical. No existing derived feature is a signed horizontal position or velocity. Torso angle uses absolute horizontal displacement. Consequently a left/right mirror normally produces the same existing features; the tests confirm this for both feature sets. No accuracy improvement is claimed, and no new directional features were introduced.

## Transform and split guarantees

Pixel x becomes width-x; explicitly width-normalized x becomes 1-x. Left/right tuples, including confidence and missing masks, swap together. Pixel box [x1,y1,x2,y2] becomes [width-x2,y1,width-x1,y2]. Invalid/empty boxes remain unchanged. Missing joint tuples remain untouched apart from the left/right permutation; they are never imputed. Low confidence alone does not make a finite coordinate disappear. If no mask is supplied to the low-level helper, nonfinite tuples, zero confidence and (0,0) sentinels are treated as missing. An explicit mask disambiguates a genuine origin/border point. Keep the returned mask for subsequent transforms.

The helper also accepts optional `(T,17,2)` vx/vy vectors. It swaps pairs and negates vx only for present joints. The current preparation pipeline has no cached signed horizontal features: it recomputes all derived features after mirroring.

A dataset/subject split is mandatory before augmentation. Camera is not part of the split key, so both cameras of a subject stay together. Duplicate/conflicting subject rows are rejected. Only train rows can receive mirrored companions. Validation/test inputs, features, labels and weights are identical with the flag on or off. Held windows are excluded; ignored training windows remain represented with zero weight and no mirrored companion. The CLI cross-checks known GMDCSA24 fall subjects and held flags against the reviewed inventory. Labels and timestamps are never recomputed. Fallen remains a separate label.

Original and mirrored train rows each receive half the source window's weight, preserving its total influence. Reporting counts unique dataset/video and dataset/subject IDs, never augmented variants as new clips or subjects. Source window IDs are retained on both variants, with a separate mirrored flag. All unavailable feature rows remain flagged unusable rather than silently fabricated or dropped. Any future fitter must respect `usable`, zero weights and the agreed label mapping.

## Input contract and usage

The split CSV must have `dataset,subject,split`, where split is train, validation or test. Use one row per actual subject, not one row per camera. Subject aliases across imported datasets must be resolved upstream if they refer to the same individual.

The windows JSON is a list of already-reviewed/labeled records with these fields:

```json
[
  {
    "window_id": "unique-source-window-id",
    "video_id": "Subject_1/Fall/02",
    "dataset": "GMDCSA24",
    "subject": "1",
    "camera": "1",
    "label": "positive",
    "held": false,
    "width": 1280,
    "height": 720,
    "normalized": false,
    "weight": 1.0,
    "npz": "raw_window.npz"
  }
]
```

Dimensions above illustrate the schema; use the actual dimensions for each clip. NPZ paths are relative to the JSON manifest and must supply `times`, `keypoints`, `boxes`, `missing` and `pose_missing`. Coordinates are floating point, masks boolean. Labels may be positive, fallen, ignored or negative. Raw joint exports must preserve explicit missing masks and per-frame timestamps.

Preparation only, once raw windows and a reviewed subject split are available:

```bash
python -m experiments.recordable.mirror_training --windows windows.json --splits subject_splits.csv --output outputs/mirror_preparation --mirror-training
```

Omit `--mirror-training` to disable. Feature set defaults to rolling10. `--feature-set temporal15` uses the existing temporal feature function, including its unchanged internal two-second support. The destination must be new. Outputs are features.npz, rows.json (labels/provenance/weights) and summary.json. There is no fitting or model-writing code in this entry point.

No production subject split was invented and no raw 8 FPS extraction was rerun. This stage is ready for raw window manifests when the pending dataset/label work is ready. It cannot restore raw joints from reduced summaries.

## Verification

`python -B -m unittest discover -s tests -p test_mirror_training.py`

Tests cover double mirroring in both coordinate systems; all eight pairs plus nose; confidence pairing; zero/NaN/explicit missingness; valid border points; signed vx; training-only application; unchanged validation/test arrays and features; held exclusions; ignored labels; camera grouping; source counts and total weights; mirror-before-features ordering; current feature invariance; invalid input rejection; CLI feature preparation and duplicate-subject split rejection. Synthetic CLI tests write only temporary preparation artifacts and never fit a model.
