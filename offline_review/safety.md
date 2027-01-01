# Independent activity safety assessment and fall preparation

The activity model cannot distinguish a fall from an intentional lie-down. Both the primary and secondary probes force a choice among six familiar activities, with an explicit insufficient-input outcome. Neither has a fall class. Always issue fall alerts independently. Never use activity recognition as a veto, a wait condition or a requirement for alerting. The 31-class model also has no fall training class. The segment results below apply to the six-way models only.

## A5 first, matched posture control

We sampled 216 eligible RGB clips, six per class for each of six development subjects, and held out each subject in turn. The two unusable COCO inputs are Laydown clips p12_r03_v03_c04 and p25_r07_v03_c04. They count as errors. See posture_subset.csv, controls.csv and control_rates.csv.

| Correct out of 36 | YOLO11n-Pose 320 COCO-17 | Native LCRNet 3D | Native pose2d | COCO mapped to pose2d |
|---|---:|---:|---:|---:|
| Walk |25|24|28|14|
| Sitdown |30|25|31|33|
| Getup |29|29|29|29|
| Laydown |32|32|33|33|
| Enter |27|30|30|25|
| Leave |27|25|24|24|
| Overall |170/216 (78.7%)|165/216 (76.4%)|175/216 (81.0%)|158/216 (73.1%)|

There was no observed aggregate COCO accuracy drop against 3D in this subset. The difference was +2.31 percentage points. Three subjects improved, three declined. Enter lost three correct predictions. Two COCO Laydown clips had insufficient poses. The comparison includes detector, sampling and dimensional differences, so it cannot isolate depth or predict Pi performance.

The native skeleton input takes the highest cumulative score per nonempty JSON frame. COCO uses the most confident large detection at 8 Hz. The representation interpolates available observations to 60 relative time points and summarizes relative joint locations, root motion, body shape and motion magnitude. The fixed classifier is ExtraTrees with 250 trees and seed 42. It uses neither scene objects nor fall annotations. Short diagnostic segments require three frames with five visible joints including at least one shoulder and hip. Gaps and camera changes can distort motion. These are separate probes from the 31-class ensemble.

The numbered RGB overlays in joint_order.jpg show ankles 0–1, knees 2–3, hips 4–5, wrists 6–7, elbows 8–9, shoulders 10–11 and head 12. Across all 12 limb positions, median matched displacement (5.3–11.7 pixels) was below the respective side-swapped displacement (20.4–43.1 pixels). See joint_check.csv. The COCO conversion uses right then left in each pair and averages visible face points for the head. This loses face detail, uses different head and joint definitions and has no depth. No depth was imputed.

The four-class gate requires at least half correct in each of Walk, Sitdown, Getup and Laydown. COCO passed. Mapped Walk failed at 14/36 despite 28/36 for native pose2d. The converted model loses 7.87 points overall relative to native 2D. Its transfer results are unreliable.

## A4 external activity outputs

Models fit on the Toyota subset only after the subject-independent controls. Segments use OmniFall intervals, start inclusive and end exclusive. Every available eligible segment is counted. The pilot UP-Fall views share one trial and participant. No CAUCAFall footage was available. Nine GMDCSA24 holds are excluded. FALL_53 has no annotated fallen interval. No fallen segment was invented. The comparison group uses ADL files only.

| Primary COCO probe | Segments | Laydown | Sitdown | Getup | Other | Insufficient |
|---|---:|---:|---:|---:|---|---:|
| GMDCSA24 falling |70|54 (77.1%)|12 (17.1%)|3 (4.3%)|1 Enter|0|
| GMDCSA24 fallen |69|52 (75.4%)|3 (4.3%)|0|2 Walk|12|
| GMDCSA24 intentional lie-down |11|10 (90.9%)|1 (9.1%)|0|0|0|
| GMDCSA24 intentional sit-down |22|0|18 (81.8%)|1 (4.5%)|1 Enter, 2 Leave|0|
| UP-Fall falling, cameras 1 and 2 |2|1|1|0|0|0|
| UP-Fall fallen, cameras 1 and 2 |2|2|0|0|0|0|

The three requested labels cover 69/70 falling and 55/69 fallen segments in GMDCSA24. Twelve fallen segments lack sufficient tracked pose support. That missingness matters for any shared camera design. These frequencies describe model output on preselected intervals. They cannot measure alert recall or delay.

The secondary mapped probe assigned 45 Laydown, 21 Sitdown and 4 Getup during GMDCSA24 falls. Fallen outputs were 53 Laydown, 3 Sitdown, 1 Getup and 12 insufficient. Intentional lie-downs were 10 Laydown and 1 Sitdown. Intentional sit-downs were 17 Sitdown, 2 Getup and 3 Leave. UP-Fall outputs matched the primary probe. The failed Walk control limits interpretation. Full results are in segments.csv, coco_segments.csv and mapped2d_segments.csv.

## Separate hard-negative challenge

The existing RollingForest and adaptive tracking were replayed at 8 Hz on the original ADL clips. Every alert anywhere in a description-tagged clip counted. The test uses the existing fitted model, whose earlier development involved this dataset. This is descriptive and cannot establish unseen-subject performance. The supervised challenge was separate from the dry run. Durations use video frame counts divided by source frame rate.

| Group | Clips | Subjects | Seconds | Alerted clips | Alerts | Alerts per clip | Exact 95% interval for alerted clips |
|---|---:|---:|---:|---:|---:|---:|---:|
| All |32|4|276.76|3|3|0.094|1.98–25.02%|
| Bending |2|2|13.01|0|0|0|0–84.19%|
| Picking up |12|4|113.95|0|0|0|0–26.46%|
| Sleeping |14|4|118.74|1|1|0.071|0.18–33.87%|
| Push-ups |4|2|31.06|2|2|0.50|6.76–93.24%|
| Kneeling |0|0|0|—|—|—|—|
| Hopping |0|0|0|—|—|—|—|

The three alerts were Subject 3 ADL 08 at 3.008 s (sitting to sleeping on floor), Subject 4 ADL 05 at 5.520 s and ADL 06 at 3.888 s (two push-up views). Intervals use Clopper–Pearson at clip level and do not account for subject clustering. No home false-alarm rate can be inferred. Review challenge_clips.csv for the descriptions, alert times and annotation queue.

## B dry run

Run from the project root with Python 3.13 and the project dependencies. Run offline_review/poses.py to populate the pose cache, then offline_review/fall_prep.py without flags. The default path does no model fitting. The optional --keypoint-dropout independently masks 5% of joint observations only in eligible training windows and retains the original if augmentation makes the vector unusable. Mirroring stays off. The separate --fit branch is unexecuted. It writes only research forests. Future data must be inventoried and poses cached before use. The optional --include-up currently covers only the reviewed pilot pair.

The GMDCSA24 dry run covered 151 clips in four rotations, two subjects training, one validation and one test. Grouping by dataset and subject keeps all cameras together. Trailing 2 s windows end at actual sampled timestamps. Inclusive ±0.5 s ignore takes precedence over positive through the fall end, then fallen separately, then negative. The ignore mask applies only when constructing training batches. All validation and test endpoints remain available for event scoring. Missing poses cannot be mistaken for evidence of normal activity.

| Window label | All | Finite temporal features |
|---|---:|---:|
| Falling positive |640|523|
| Fallen state |1476|1144|
| Ignored for training |229|227|
| Negative |5061|4910|

From 7,406 endpoints, 117 of 640 positive endpoints lacked a usable 15-feature vector. The features depend on a current observed track and sufficient same-track history. Intervals alone overstate usable training coverage. Negative endpoints include 242 sit_down, 210 lie_down and 4,609 ordinary. No timestamps were invented for description-only actions. The latter remain ordinary where no explicit interval applies. Use fall_windows.csv and dry_folds.csv for details.

The default preparation assigns equal total positive and negative mass. Known positive types receive equal shares, with equal weighting across available datasets, then subjects, then clips and finally windows. A sole contributor remains a limitation. Unknown types keep their positive share by unique clip count outside type balancing. Negative categories are balanced independently. Fallen and ignored rows receive no binary training weight. The fall model, evaluator and recorder are unchanged. No fall-model performance is reported from the dry run.

| Usable falling positives | Windows | Clips | People |
|---|---:|---:|---:|
| Standing forward |108|14|4|
| Standing backward |183|17|3|
| Standing sideways |105|13|4|
| From chair |12|2|2|
| From bed |57|8|1|
| Elevated standing |4|1|1|
| Unknown, audit only |54|8|3|

Bed, chair, elevated and backward remain untested for subject coverage. In particular the bed category loses one of two subjects after requiring usable features. Weighting cannot restore that diversity. Further UP-Fall and CAUCAFall downloads will need label and subject checks, and bed and elevated examples require additional targeted data.

For live activity context with too few usable frames, display insufficient pose or unknown, expire stale labels and allow the fall detector to proceed immediately. The offline 10-frame filter is a minimum coverage rule. Deployment still needs validation at actual capture cadence and on untrimmed windows.
