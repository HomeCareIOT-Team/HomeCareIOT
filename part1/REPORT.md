# Part 1 · Offline fall data audit

**Scope** — Preparation and evaluator checks only. No fitting, cross-validation scoring, mirroring, live changes or integration. No activity prediction can gate a fall alert. These are data coverage statistics, not fall detector performance.

## 1A · Prior activity probe and hard negatives

A4 used a small Toyota Smarthome subset. Six random eligible clips per class per development subject (3, 9, 12, 15, 17, 25), 216 attempted. Two Laydown clips lacked enough COCO input, leaving **214 training examples** for the primary six-way balanced ExtraTrees model (250 trees, minimum leaf 2, seed 42). It used hip-relative, torso-scaled COCO-17 coordinates and motion summaries over normalized time, with a joint mask. A4 refitted on the usable subset after the A5 leave-one-subject-out check. No fall clips trained this classifier. The larger A6a comparison is pending approval.

A5 counts abstentions as errors. Native 3D and 2D use Smarthome joints. Mapped 2D tests the native 2D classifier on converted YOLO joints. Exact Clopper–Pearson intervals assume independent clips. Only six people contributed, so repeated recordings make those intervals optimistic for new people.

| activity | coco | mapped2d | native2d | native3d |
|---|---|---|---|---|
| Enter | 27/36 75.0% [57.8%, 87.9%] | 25/36 69.4% [51.9%, 83.7%] | 30/36 83.3% [67.2%, 93.6%] | 30/36 83.3% [67.2%, 93.6%] |
| Getup | 29/36 80.6% [64.0%, 91.8%] | 29/36 80.6% [64.0%, 91.8%] | 29/36 80.6% [64.0%, 91.8%] | 29/36 80.6% [64.0%, 91.8%] |
| Laydown | 32/36 88.9% [73.9%, 96.9%] | 33/36 91.7% [77.5%, 98.2%] | 33/36 91.7% [77.5%, 98.2%] | 32/36 88.9% [73.9%, 96.9%] |
| Leave | 27/36 75.0% [57.8%, 87.9%] | 24/36 66.7% [49.0%, 81.4%] | 24/36 66.7% [49.0%, 81.4%] | 25/36 69.4% [51.9%, 83.7%] |
| Sitdown | 30/36 83.3% [67.2%, 93.6%] | 33/36 91.7% [77.5%, 98.2%] | 31/36 86.1% [70.5%, 95.3%] | 25/36 69.4% [51.9%, 83.7%] |
| Walk | 25/36 69.4% [51.9%, 83.7%] | 14/36 38.9% [23.1%, 56.5%] | 28/36 77.8% [60.8%, 89.9%] | 24/36 66.7% [49.0%, 81.4%] |
| all | 170/216 78.7% [72.6%, 84.0%] | 158/216 73.1% [66.7%, 78.9%] | 175/216 81.0% [75.1%, 86.0%] | 165/216 76.4% [70.2%, 81.9%] |

The original GMDCSA-24 challenge measured clips with at least one alert. These are the previous observations on 32 clips across four people, with the same independence limitation. New CAUCAFall kneeling and hopping clips appear in the inventory only for this dry run.

| tag | clips | subjects | clips_with_alerts | low95 | high95 |
|---|---|---|---|---|---|
| all | 32 | 4 | 3 | 0.0198 | 0.2502 |
| bending | 2 | 2 | 0 | 0.0 | 0.8419 |
| picking_up | 12 | 4 | 0 | 0.0 | 0.2646 |
| sleeping | 14 | 4 | 1 | 0.0018 | 0.3387 |
| push_ups | 4 | 2 | 2 | 0.0676 | 0.9324 |
| kneeling | 0 | 0 | 0 | — | — |
| hopping | 0 | 0 | 0 | — | — |

**Why windows disappeared.** Of 117 lost positives, 112 had no retained endpoint, two had fewer than three observations and three covered less than 0.55 s. All 332 fallen losses lacked an endpoint, compared with 139 of 151 lost negatives. The earlier tracker filtered incomplete skeletons before caching. Its missing endpoints cannot distinguish failed person detection from rejected poses. [Loss details](old_loss.csv).

The new causal feature vector adds box aspect, height/image height, center x and y normalized by frame dimensions, peak downward center speed in image heights/s, and flags for unavailable pose vector and endpoint. When the pose vector is unavailable its channels are zero placeholders with an explicit mask. Box recovery requires a measured endpoint, at least three same-segment observations spanning 0.55 s, and excludes interpolations using later frames. The 15 temporal pose features keep their existing definition. The table pairs identical clip and endpoint times. Only fallback_gain isolates the additional windows from boxes under the new selector. The change from original to new_pose also includes selection changes.

| label | n | original | new_pose | new_total | fallback_gain | old_lost_now_pose | old_lost_now_box | old_retained_now_lost |
|---|---|---|---|---|---|---|---|---|
| fallen | 1476 | 1144 | 896 | 965 | 69 | 7 | 48 | 234 |
| ignored | 229 | 227 | 225 | 225 | 0 | 0 | 0 | 2 |
| negative | 5061 | 4910 | 4801 | 4816 | 15 | 6 | 13 | 113 |
| positive | 640 | 523 | 451 | 463 | 12 | 8 | 12 | 80 |

**Coverage regression.** The new selector plus box features retains 463/640 positives versus 523/640 before, and 965/1,476 fallen versus 1,144/1,476. Of the 80 previously usable positives now lost, 58 have a best candidate below 0.20 and 22 lack sufficient same-segment history. For the 234 fallen losses the split is 182 and 52. The prior tracker could use a candidate down to 0.07 near a recently confirmed person. The offline selector logs these candidates but requires 0.20 for selection. Do not replace the live tracker on this evidence. Check continuity of weak candidates against independently verified identities first.

offline_review/ contains 422 files, 19,254,062 bytes at audit time. Suggested .gitignore additions only, retaining scripts and summary reports. The old fall_prep.py writer remains unchanged and would regenerate the obsolete challenge column if run directly.

```gitignore
/offline_review/poses/
/offline_review/*.npz
/offline_review/oof.csv
/offline_review/fall_windows.csv
/part1/poses/
/part1/features.npz
/part1/windows.csv
```

## 1B · Inputs

| Source | Present views | Included | Counted subjects | Fall views included | ADL | Camera IDs |
|---|---:|---:|---:|---:|---:|---|
| GMDCSA-24 |160|151|4|70 of 79|81|1|
| CAUCAFall |100|100|10|50|50|1|
| UP-Fall pilot |2|2 pilot only|0|2 views of one trial|0|1 and 2|
| Pool |260|251|14|120|131| |

Nine held GMDCSA-24 clips stay out. The two UP-Fall archives each passed CRC, with 195 timestamped frames spanning 9.880677 s. 1,116 other pinned paths lack local media. Neither pilot camera contributes to pooled counts, weights, or folds.

The 8,326,349,365-byte CAUCAFall archive passed CRC. 100 AVI, 20,001 PNG, 20,099 TXT, 8 JPEG, one XLSX. All 100 AVI streams decoded at 720 × 480 and 20 fps by presentation time, 4.30–14.60 s each, 993.85 s total. No corrupt streams or unmatched paths in either direction. Matching uses unique video stems across the archive and OmniFall layouts. [Folders](folders.csv) · [Streams and workbook lighting](inventory.csv) · [Pinned revision and checksums](../omnifall_labels/PROVENANCE.md).

## 1C · Tags and timing

The [manifest](manifest.csv) preserves original paths and descriptions. Forward, backwards and both side folders use the approved standing convention. Left and right share sideways. Fall sitting stays separate for audit, with both fields unknown and ordinary positive mass outside type balancing. GMDCSA uses the existing reviewed tags. Only pinned OmniFall times are used.

The first 0.625 s needs five usable poses spanning at least 0.49 s in one segment. Reject a baseline spanning over 10° or 5% of median body height. After baseline, require ≥15° torso change or ≥10% of baseline box height in hip displacement for at least 0.5 s, same segment, no missing poses and gaps ≤0.20 s. Time is first deviation, not confirmation. Pre-fall walking or bending can trigger earlier than falling. A missing estimate is never replaced by a label.

Positive offset means the label precedes measured motion. CAUCAFall has 12/50 estimates. Mean -0.15 s, SD 0.72 s, median +0.04 s, subject bootstrap interval [-0.36, +0.14] s. GMDCSA24 has 44/70 estimates. Mean +0.17 s, SD 0.92 s, median +0.28 s, subject bootstrap interval [+0.05, +0.31] s. Subject-cluster percentile intervals use 5,000 resamples and seed 42. No interval with fewer than two contributing subjects. Selection of stable baselines can bias these estimates. See [all outcomes](motion.csv), [histogram](histogram.png) and [bins](histogram.csv).

| dataset | category | clips | subjects | estimated | estimated_subjects | mean | sd | median | low | high |
|---|---|---|---|---|---|---|---|---|---|---|
| CAUCAFall | ALL | 50 | 10 | 12 | 8 | -0.153 | 0.723 | 0.045 | -0.362 | 0.145 |
| CAUCAFall | Fall sitting (unknown) | 10 | 10 | 3 | 3 | -0.207 | 1.076 | -0.08 | -1.34 | 0.8 |
| CAUCAFall | standing_backward | 10 | 10 | 2 | 2 | 0.18 | 0.014 | 0.18 | 0.17 | 0.19 |
| CAUCAFall | standing_forward | 10 | 10 | 3 | 3 | -0.907 | 0.243 | -0.86 | -1.17 | -0.69 |
| CAUCAFall | standing_sideways | 20 | 10 | 4 | 4 | 0.285 | 0.451 | 0.3 | -0.122 | 0.678 |
| GMDCSA24 | ALL | 70 | 4 | 44 | 4 | 0.17 | 0.921 | 0.28 | 0.05 | 0.308 |
| GMDCSA24 | from_bed | 10 | 2 | 6 | 2 | 0.369 | 0.582 | 0.286 | -0.262 | 0.495 |
| GMDCSA24 | from_elevated_standing | 1 | 1 | 1 | 1 | 0.236 | — | 0.236 | — | — |
| GMDCSA24 | from_sitting_chair | 2 | 2 | 2 | 2 | 0.202 | 0.229 | 0.202 | 0.04 | 0.364 |
| GMDCSA24 | other/unknown | 10 | 3 | 5 | 3 | -0.446 | 2.13 | 0.264 | -4.188 | 0.565 |
| GMDCSA24 | standing_backward | 18 | 3 | 10 | 3 | 0.375 | 0.593 | 0.276 | 0.22 | 0.678 |
| GMDCSA24 | standing_forward | 16 | 4 | 11 | 4 | 0.242 | 0.816 | 0.476 | 0.014 | 0.367 |
| GMDCSA24 | standing_sideways | 13 | 4 | 9 | 4 | 0.048 | 0.704 | 0.28 | -0.41 | 0.249 |
| UP-Fall | ALL | 2 | 0 | 2 | 0 | 0.642 | 0.178 | 0.642 | — | — |
| UP-Fall | standing_forward | 2 | 0 | 2 | 0 | 0.642 | 0.178 | 0.642 | — | — |
| Combined | ALL | 120 | 14 | 56 | 12 | 0.101 | 0.886 | 0.247 | -0.068 | 0.221 |
| Combined | Fall sitting (unknown) | 10 | 10 | 3 | 3 | -0.207 | 1.076 | -0.08 | -1.34 | 0.8 |
| Combined | from_bed | 10 | 2 | 6 | 2 | 0.369 | 0.582 | 0.286 | -0.262 | 0.495 |
| Combined | from_elevated_standing | 1 | 1 | 1 | 1 | 0.236 | — | 0.236 | — | — |
| Combined | from_sitting_chair | 2 | 2 | 2 | 2 | 0.202 | 0.229 | 0.202 | 0.04 | 0.364 |
| Combined | other/unknown | 10 | 3 | 5 | 3 | -0.446 | 2.13 | 0.264 | -4.188 | 0.565 |
| Combined | standing_backward | 28 | 13 | 12 | 5 | 0.343 | 0.542 | 0.217 | 0.2 | 0.525 |
| Combined | standing_forward | 26 | 14 | 14 | 7 | -0.004 | 0.872 | 0.22 | -0.616 | 0.268 |
| Combined | standing_sideways | 33 | 14 | 13 | 8 | 0.121 | 0.628 | 0.28 | -0.169 | 0.346 |

No consistent early or late CAUCAFall bias is established. Its interval includes zero and only 12/50 estimates survived. Of the other 38, 28 had a moving baseline, seven lacked baseline poses, one changed segment during baseline and two lacked sustained motion. GMDCSA labels precede measured motion by 0.17 s on average among 44 estimated clips, based on only four subjects. Keep original times.

**Review flags** include annotation gaps or overlaps exceeding 50 ms, absent fallen states, onset during baseline and absolute motion offsets over one second. These are review prompts. No relabeling or extra exclusions. Review CAUCAFall backward S1 and S4 especially because following labels 6 and 5 count outside fallen. Forward S2 has a 0.20 s overlap. Phase audits respect each interval independently. End-time counts prioritize ignore, then falling, then fallen.

| key | start | end | offset | review |
|---|---|---|---|---|
| FALL_11 | 0.52 | 2.7 | 0.744 | fall starts inside baseline |
| FALL_13 | 0.0 | 1.92 | — | fall starts inside baseline |
| FALL_14 | 0.014 | 2.274 | — | fall starts inside baseline |
| FALL_17 | 0.58 | 4.04 | 1.052 | fall starts inside baseline / motion difference >1s |
| FALL_20 | 2.88 | 6.4 | 1.376 | motion difference >1s |
| FALL_23 | 1.78 | 3.48 | -1.14 | motion difference >1s |
| FALL_27 | 5.26 | 7.0 | -4.188 | motion difference >1s |
| FALL_32 | 0.44 | 1.92 | 0.696 | fall starts inside baseline |
| FALL_36 | 6.96 | 9.48 | 1.056 | motion difference >1s |
| FALL_37 | 6.2 | 7.4 | 0.312 | label 0 to 1 gap +0.100s |
| FALL_40 | 3.3 | 4.94 | -1.156 | motion difference >1s |
| FALL_42 | 0.0 | 1.737 | — | fall starts inside baseline |
| FALL_43 | 2.6 | 4.362 | 1.288 | label 8 to 1 gap +0.400s / motion difference >1s |
| FALL_46 | 3.2 | 5.216 | 0.176 | label 8 to 1 gap +0.200s |
| FALL_47 | 0.0 | 1.697 | — | fall starts inside baseline |
| FALL_49 | 0.0 | 2.612 | — | fall starts inside baseline |
| FALL_50 | 3.3 | 4.883 | 1.084 | label 4 to 1 gap -0.100s / motion difference >1s |
| FALL_52 | 4.7 | 7.133 | -1.308 | motion difference >1s |
| FALL_53 | 1.653 | 4.256 | — | no fallen interval, following labels [] |
| FALL_56 | 1.9 | 4.258 | 0.244 | label 8 to 1 gap +0.100s |
| FALL_60 | 2.0 | 4.028 | — | label 8 to 1 gap +0.100s |
| FALL_61 | 2.3 | 4.018 | -0.028 | label 0 to 1 gap +0.100s |
| FALL_69 | 2.06 | 3.38 | -1.052 | motion difference >1s |
| FALL_71 | 1.42 | 2.7 | 1.46 | motion difference >1s |
| FALL_75 | 0.0 | 1.08 | — | fall starts inside baseline |
| FALL_76 | 0.0 | 3.26 | — | fall starts inside baseline |
| FallBackwardsS1 | 1.93 | 3.77 | — | no fallen interval, following labels [6] |
| FallForwardS1 | 5.32 | 7.64 | -1.17 | motion difference >1s |
| FallRightS1 | 0.53 | 3.43 | — | fall starts inside baseline |
| FallForwardS2 | 0.0 | 1.88 | — | fall starts inside baseline / label 1 to 2 gap -0.200s / noncontiguous |
| FallLeftS2 | 0.61 | 3.23 | — | fall starts inside baseline |
| FallSittingS2 | 2.24 | 5.62 | -1.34 | motion difference >1s |
| FallBackwardsS4 | 2.15 | 5.21 | — | no fallen interval, following labels [5] |
| FallForwardS4 | 0.0 | 2.0 | — | fall starts inside baseline |

CAUCAFall has one upper-corner view. Workbook entries specify natural light for 1–4, artificial for 5, 7, 9, 10 and zero lux for 6, 8. Lighting is confounded with subject. GMDCSA uses one labeled view ID across scenarios, which does not establish one camera geometry. UP-Fall has paired views of the same motion. Perspective changes apparent tilt, drop and box aspect. Check coverage by source and reserve unseen views before claiming transfer. Mean sampled grayscale intensity in quality.csv is descriptive, not a lux estimate.

## 1D · Pose coverage

One NPZ per clip, indexed in [files.txt](files.txt). NCNN YOLO11n-Pose 320 used the first frame at or after each target timestamp. Each rate has independent selection on its own sequence. Each NPZ stores source seconds (t), xyxy pixel boxes (b), COCO-17 pixel x/y/confidence (k), confidence (c), pose_missing, interpolated, segment, jump, candidate, best_conf and count with suffix 8 or 5, plus subject, dimensions and mean intensity. The subject field is the source participant ID, not verified frame identity.

Candidates down to 0.07 are logged. Selection requires 0.20 and ranks confidence times square root of area penalized by center distance and scale change relative to the preceding selection. No tracker ID or fixed region is used. Bracketed gaps up to 0.75 s allow box interpolation only. An apparent jump beyond 0.6 prior box diagonals starts another segment. A usable pose requires five joints at confidence 0.25 or better including a shoulder and hip and valid torso geometry under live_fall.pose_sample.

**True identity switches are unmeasured.** There are no verified frame-level person identities in these timing labels. Jump flags can be fast motion, and reacquisition can select a bystander. [Quality per clip](quality.csv) counts the proxies. [All missing timestamps](lost.csv) lists the highest-confidence candidate and box, or explicitly indicates none at the logging floor. Missing during fall at 8 Hz by affected clip count is {'CAUCAFall': 48, 'GMDCSA24': 40, 'UP-Fall': 1}. Interpolation never counts as detection. Frames with a measured person but unusable skeleton are box_only. Rates pool frames within half-open intervals. Intervals in brackets resample subjects, not frames. Pilot rates are descriptive only.

| dataset | clips | frames | box_only | interpolated | jump_flags | reacquired_clips |
|---|---|---|---|---|---|---|
| CAUCAFall | 100 | 7976 | 260 | 463 | 96 | 49 |
| GMDCSA24 | 151 | 9822 | 139 | 256 | 56 | 35 |
| UP-Fall | 2 | 160 | 0 | 1 | 1 | 1 |

### 8 Hz by phase

| dataset | category | phase | clips | subjects | frames | Person % [95%] | Skeleton % [95%] | box_only | interpolated | jump |
|---|---|---|---|---|---|---|---|---|---|---|
| CAUCAFall | ALL | fall | 50 | 10 | 993 | 72.0% [65.1%, 78.1%] | 69.3% [62.0%, 75.6%] | 27 | 113 | 26 |
| CAUCAFall | Fall sitting (unknown) | fall | 10 | 10 | 235 | 78.3% [68.8%, 88.0%] | 75.7% [62.7%, 87.7%] | 6 | 23 | 8 |
| CAUCAFall | standing_backward | fall | 10 | 10 | 228 | 75.4% [61.7%, 87.2%] | 72.8% [59.3%, 84.3%] | 6 | 31 | 5 |
| CAUCAFall | standing_forward | fall | 10 | 10 | 172 | 63.4% [48.3%, 76.4%] | 59.9% [45.4%, 73.2%] | 6 | 17 | 9 |
| CAUCAFall | standing_sideways | fall | 20 | 10 | 358 | 69.8% [60.6%, 78.6%] | 67.3% [57.5%, 76.4%] | 9 | 42 | 4 |
| GMDCSA24 | ALL | fall | 70 | 4 | 1078 | 85.7% [76.9%, 96.1%] | 83.9% [75.0%, 94.1%] | 20 | 75 | 14 |
| GMDCSA24 | from_bed | fall | 10 | 2 | 145 | 89.7% [45.5%, 97.6%] | 84.1% [18.2%, 95.9%] | 8 | 3 | 1 |
| GMDCSA24 | from_elevated_standing | fall | 1 | 1 | 11 | 100.0% | 100.0% | 0 | 0 | 0 |
| GMDCSA24 | from_sitting_chair | fall | 2 | 2 | 24 | 91.7% [81.8%, 100.0%] | 91.7% [81.8%, 100.0%] | 0 | 0 | 0 |
| GMDCSA24 | other/unknown | fall | 10 | 3 | 131 | 77.1% [65.2%, 92.3%] | 77.1% [65.2%, 92.3%] | 0 | 15 | 1 |
| GMDCSA24 | standing_backward | fall | 18 | 3 | 345 | 81.4% [72.1%, 100.0%] | 80.9% [72.1%, 100.0%] | 2 | 27 | 3 |
| GMDCSA24 | standing_forward | fall | 16 | 4 | 208 | 91.8% [80.6%, 97.8%] | 89.9% [75.0%, 97.8%] | 4 | 14 | 2 |
| GMDCSA24 | standing_sideways | fall | 13 | 4 | 214 | 87.9% [77.6%, 94.8%] | 85.0% [77.6%, 91.4%] | 6 | 16 | 7 |
| UP-Fall | ALL | fall | 2 | 0 | 32 | 96.9% | 96.9% | 0 | 1 | 0 |
| UP-Fall | standing_forward | fall | 2 | 0 | 32 | 96.9% | 96.9% | 0 | 1 | 0 |
| Combined | ALL | fall | 120 | 14 | 2071 | 79.1% [72.1%, 85.4%] | 76.9% [69.5%, 83.2%] | 47 | 188 | 40 |
| Combined | Fall sitting (unknown) | fall | 10 | 10 | 235 | 78.3% [68.8%, 88.0%] | 75.7% [62.7%, 87.7%] | 6 | 23 | 8 |
| Combined | from_bed | fall | 10 | 2 | 145 | 89.7% [45.5%, 97.6%] | 84.1% [18.2%, 95.9%] | 8 | 3 | 1 |
| Combined | from_elevated_standing | fall | 1 | 1 | 11 | 100.0% | 100.0% | 0 | 0 | 0 |
| Combined | from_sitting_chair | fall | 2 | 2 | 24 | 91.7% [81.8%, 100.0%] | 91.7% [81.8%, 100.0%] | 0 | 0 | 0 |
| Combined | other/unknown | fall | 10 | 3 | 131 | 77.1% [65.2%, 92.3%] | 77.1% [65.2%, 92.3%] | 0 | 15 | 1 |
| Combined | standing_backward | fall | 28 | 13 | 573 | 79.1% [70.2%, 87.6%] | 77.7% [68.5%, 86.1%] | 8 | 58 | 8 |
| Combined | standing_forward | fall | 26 | 14 | 380 | 78.9% [62.9%, 89.1%] | 76.3% [59.2%, 87.6%] | 10 | 31 | 11 |
| Combined | standing_sideways | fall | 33 | 14 | 572 | 76.6% [67.1%, 84.3%] | 74.0% [64.3%, 81.3%] | 15 | 58 | 11 |
| CAUCAFall | ALL | fallen | 48 | 10 | 2082 | 53.8% [39.3%, 65.3%] | 48.7% [34.8%, 60.3%] | 108 | 164 | 37 |
| CAUCAFall | Fall sitting (unknown) | fallen | 10 | 10 | 473 | 61.3% [38.6%, 81.6%] | 59.2% [36.7%, 79.6%] | 10 | 43 | 2 |
| CAUCAFall | standing_backward | fallen | 8 | 8 | 376 | 70.5% [52.7%, 85.8%] | 63.3% [44.0%, 82.4%] | 27 | 44 | 18 |
| CAUCAFall | standing_forward | fallen | 10 | 10 | 374 | 36.6% [23.0%, 53.7%] | 28.9% [16.3%, 49.1%] | 29 | 23 | 3 |
| CAUCAFall | standing_sideways | fallen | 20 | 10 | 859 | 49.9% [33.2%, 65.0%] | 45.1% [29.9%, 58.3%] | 42 | 54 | 14 |
| GMDCSA24 | ALL | fallen | 69 | 4 | 1487 | 70.5% [64.0%, 79.1%] | 65.0% [58.2%, 74.7%] | 82 | 113 | 16 |
| GMDCSA24 | from_bed | fallen | 10 | 2 | 240 | 83.3% [62.5%, 87.5%] | 68.3% [0.0%, 82.0%] | 36 | 22 | 0 |
| GMDCSA24 | from_elevated_standing | fallen | 1 | 1 | 17 | 5.9% | 5.9% | 0 | 0 | 0 |
| GMDCSA24 | from_sitting_chair | fallen | 2 | 2 | 46 | 4.3% [3.6%, 5.6%] | 2.2% [0.0%, 5.6%] | 1 | 0 | 0 |
| GMDCSA24 | other/unknown | fallen | 9 | 3 | 189 | 46.6% [31.2%, 62.5%] | 45.5% [18.8%, 62.5%] | 2 | 21 | 6 |
| GMDCSA24 | standing_backward | fallen | 18 | 3 | 436 | 64.7% [47.1%, 100.0%] | 57.8% [31.0%, 100.0%] | 30 | 29 | 1 |
| GMDCSA24 | standing_forward | fallen | 16 | 4 | 314 | 86.9% [57.9%, 97.4%] | 85.0% [49.0%, 97.4%] | 6 | 15 | 0 |
| GMDCSA24 | standing_sideways | fallen | 13 | 4 | 245 | 82.4% [79.9%, 90.9%] | 79.6% [75.2%, 90.9%] | 7 | 26 | 9 |
| UP-Fall | ALL | fallen | 2 | 0 | 78 | 100.0% | 100.0% | 0 | 0 | 1 |
| UP-Fall | standing_forward | fallen | 2 | 0 | 78 | 100.0% | 100.0% | 0 | 0 | 1 |
| Combined | ALL | fallen | 117 | 14 | 3569 | 60.8% [49.5%, 68.9%] | 55.4% [44.5%, 63.8%] | 190 | 277 | 53 |
| Combined | Fall sitting (unknown) | fallen | 10 | 10 | 473 | 61.3% [38.6%, 81.6%] | 59.2% [36.7%, 79.6%] | 10 | 43 | 2 |
| Combined | from_bed | fallen | 10 | 2 | 240 | 83.3% [62.5%, 87.5%] | 68.3% [0.0%, 82.0%] | 36 | 22 | 0 |
| Combined | from_elevated_standing | fallen | 1 | 1 | 17 | 5.9% | 5.9% | 0 | 0 | 0 |
| Combined | from_sitting_chair | fallen | 2 | 2 | 46 | 4.3% [3.6%, 5.6%] | 2.2% [0.0%, 5.6%] | 1 | 0 | 0 |
| Combined | other/unknown | fallen | 9 | 3 | 189 | 46.6% [31.2%, 62.5%] | 45.5% [18.8%, 62.5%] | 2 | 21 | 6 |
| Combined | standing_backward | fallen | 26 | 11 | 812 | 67.4% [55.0%, 83.2%] | 60.3% [44.1%, 80.2%] | 57 | 73 | 19 |
| Combined | standing_forward | fallen | 26 | 14 | 688 | 59.6% [34.7%, 77.5%] | 54.5% [25.8%, 75.5%] | 35 | 38 | 3 |
| Combined | standing_sideways | fallen | 33 | 14 | 1104 | 57.2% [42.6%, 70.5%] | 52.7% [38.9%, 65.2%] | 49 | 80 | 23 |

[5 Hz and 8 Hz with raw counts and uncertainty](coverage.csv)

## 1E · Window retention and dry run

Trailing 2 s at nominal 8 Hz, measured endpoint ≥2 s, no padding. Ignore takes precedence within the inclusive band. Positive requires end ≥ onset + 0.5 s and ≤ fall end. Fallen uses label 2. Remaining endpoints are negative. These are training labels only. Validation and reserved timelines retain all windows. W/C/S means windows, contributing clips and distinct people. The final column applies feature eligibility. Fewer than four subjects means UNTESTED. These are exhaustive inventory counts, not independent samples.

### ±0.5 s

| dataset | category | fallen | ignored | negative | positive | Positive with features |
|---|---|---|---|---|---|---|
| CAUCAFall | ADL | 0/0/0 | 0/0/0 | 3326/50/10 | 0/0/0 | 0/0/0 UNTESTED |
| CAUCAFall | ALL | 2076/48/10 | 161/32/10 | 3438/59/10 | 701/49/10 | 380/43/10 |
| CAUCAFall | Fall sitting (unknown) | 472/10/10 | 39/9/9 | 4/1/1 | 191/10/10 | 119/10/10 |
| CAUCAFall | standing_backward | 375/8/8 | 43/9/9 | 59/3/3 | 182/10/10 | 112/10/10 |
| CAUCAFall | standing_forward | 371/10/10 | 27/4/4 | 28/2/2 | 92/9/9 | 30/4/4 |
| CAUCAFall | standing_sideways | 858/20/10 | 52/10/8 | 21/3/3 | 236/20/10 | 119/19/10 |
| Combined | ADL | 0/0/0 | 0/0/0 | 8030/131/14 | 0/0/0 | 0/0/0 UNTESTED |
| Combined | ALL | 3552/117/14 | 390/72/14 | 8499/161/14 | 1341/114/14 | 843/104/14 |
| Combined | Fall sitting (unknown) | 472/10/10 | 39/9/9 | 4/1/1 | 191/10/10 | 119/10/10 |
| Combined | from_bed | 233/10/2 | 18/4/2 | 13/1/1 | 78/9/2 | 59/9/2 UNTESTED |
| Combined | from_elevated_standing | 17/1/1 | 0/0/0 | 0/0/0 | 4/1/1 | 4/1/1 UNTESTED |
| Combined | from_sitting_chair | 46/2/2 | 0/0/0 | 0/0/0 | 14/2/2 | 12/2/2 UNTESTED |
| Combined | other/unknown | 185/9/3 | 28/5/2 | 30/3/2 | 62/8/3 | 32/6/3 UNTESTED |
| Combined | standing_backward | 811/26/11 | 109/21/12 | 151/9/5 | 414/27/13 | 269/27/13 |
| Combined | standing_forward | 685/26/14 | 89/14/7 | 184/8/5 | 208/24/13 | 129/17/7 |
| Combined | standing_sideways | 1103/33/14 | 107/19/12 | 87/8/5 | 370/33/14 | 219/32/14 |
| GMDCSA24 | ADL | 0/0/0 | 0/0/0 | 4704/81/4 | 0/0/0 | 0/0/0 UNTESTED |
| GMDCSA24 | ALL | 1476/69/4 | 229/40/4 | 5061/102/4 | 640/65/4 | 463/61/4 |
| GMDCSA24 | from_bed | 233/10/2 | 18/4/2 | 13/1/1 | 78/9/2 | 59/9/2 UNTESTED |
| GMDCSA24 | from_elevated_standing | 17/1/1 | 0/0/0 | 0/0/0 | 4/1/1 | 4/1/1 UNTESTED |
| GMDCSA24 | from_sitting_chair | 46/2/2 | 0/0/0 | 0/0/0 | 14/2/2 | 12/2/2 UNTESTED |
| GMDCSA24 | other/unknown | 185/9/3 | 28/5/2 | 30/3/2 | 62/8/3 | 32/6/3 UNTESTED |
| GMDCSA24 | standing_backward | 436/18/3 | 66/12/3 | 92/6/2 | 232/17/3 | 157/17/3 UNTESTED |
| GMDCSA24 | standing_forward | 314/16/4 | 62/10/3 | 156/6/3 | 116/15/4 | 99/13/3 UNTESTED |
| GMDCSA24 | standing_sideways | 245/13/4 | 55/9/4 | 66/5/2 | 134/13/4 | 100/13/4 |

### ±1.0 s

| dataset | category | fallen | ignored | negative | positive | Positive with features |
|---|---|---|---|---|---|---|
| CAUCAFall | ADL | 0/0/0 | 0/0/0 | 3326/50/10 | 0/0/0 | 0/0/0 UNTESTED |
| CAUCAFall | ALL | 2076/48/10 | 325/39/10 | 3412/56/10 | 563/49/10 | 273/40/10 |
| CAUCAFall | Fall sitting (unknown) | 472/10/10 | 80/10/10 | 0/0/0 | 154/10/10 | 87/9/9 |
| CAUCAFall | standing_backward | 375/8/8 | 83/9/9 | 55/3/3 | 146/10/10 | 80/9/9 |
| CAUCAFall | standing_forward | 371/10/10 | 54/5/5 | 20/2/2 | 73/9/9 | 19/4/4 |
| CAUCAFall | standing_sideways | 858/20/10 | 108/15/9 | 11/1/1 | 190/20/10 | 87/18/10 |
| Combined | ADL | 0/0/0 | 0/0/0 | 8030/131/14 | 0/0/0 | 0/0/0 UNTESTED |
| Combined | ALL | 3550/117/14 | 810/89/14 | 8402/152/14 | 1020/111/14 | 581/96/14 |
| Combined | Fall sitting (unknown) | 472/10/10 | 80/10/10 | 0/0/0 | 154/10/10 | 87/9/9 |
| Combined | from_bed | 231/10/2 | 46/6/2 | 9/1/1 | 56/8/2 | 41/8/2 UNTESTED |
| Combined | from_elevated_standing | 17/1/1 | 1/1/1 | 0/0/0 | 3/1/1 | 3/1/1 UNTESTED |
| Combined | from_sitting_chair | 46/2/2 | 5/2/2 | 0/0/0 | 9/2/2 | 7/2/2 UNTESTED |
| Combined | other/unknown | 185/9/3 | 62/7/2 | 21/2/2 | 37/7/3 | 18/5/3 UNTESTED |
| Combined | standing_backward | 811/26/11 | 220/23/12 | 127/7/5 | 327/27/13 | 191/24/12 |
| Combined | standing_forward | 685/26/14 | 180/16/8 | 155/6/4 | 146/23/13 | 80/16/7 |
| Combined | standing_sideways | 1103/33/14 | 216/24/13 | 60/5/3 | 288/33/14 | 154/31/14 |
| GMDCSA24 | ADL | 0/0/0 | 0/0/0 | 4704/81/4 | 0/0/0 | 0/0/0 UNTESTED |
| GMDCSA24 | ALL | 1474/69/4 | 485/50/4 | 4990/96/4 | 457/62/4 | 308/56/4 |
| GMDCSA24 | from_bed | 231/10/2 | 46/6/2 | 9/1/1 | 56/8/2 | 41/8/2 UNTESTED |
| GMDCSA24 | from_elevated_standing | 17/1/1 | 1/1/1 | 0/0/0 | 3/1/1 | 3/1/1 UNTESTED |
| GMDCSA24 | from_sitting_chair | 46/2/2 | 5/2/2 | 0/0/0 | 9/2/2 | 7/2/2 UNTESTED |
| GMDCSA24 | other/unknown | 185/9/3 | 62/7/2 | 21/2/2 | 37/7/3 | 18/5/3 UNTESTED |
| GMDCSA24 | standing_backward | 436/18/3 | 137/14/3 | 72/4/2 | 181/17/3 | 111/15/3 UNTESTED |
| GMDCSA24 | standing_forward | 314/16/4 | 126/11/3 | 135/4/2 | 73/14/4 | 61/12/3 UNTESTED |
| GMDCSA24 | standing_sideways | 245/13/4 | 108/9/4 | 49/4/2 | 98/13/4 | 67/13/4 |

[All labels with feature availability including pilot separately](counts.csv) · [Every episode at 0.5](episodes_0.5.csv) · [Every episode at 1.0](episodes_1.csv)

Negative interval labels and whole-clip description tags have different meanings. Clip tags do not establish action times and can overlap interval labels. Keep them for challenge evaluation. No timestamps were invented.

| dataset | source | tag | n | clips | subjects |
|---|---|---|---|---|---|
| CAUCAFall | interval | lie_down | 35 | 1 | 1 |
| CAUCAFall | interval | ordinary | 3165 | 58 | 10 |
| CAUCAFall | interval | sit_down | 238 | 10 | 10 |
| CAUCAFall | clip only | hopping | 549 | 10 | 10 |
| CAUCAFall | clip only | kneeling | 689 | 10 | 10 |
| CAUCAFall | clip only | picking_up | 664 | 10 | 10 |
| CAUCAFall | clip only | sit_down | 676 | 10 | 10 |
| GMDCSA24 | interval | lie_down | 210 | 11 | 4 |
| GMDCSA24 | interval | ordinary | 4609 | 102 | 4 |
| GMDCSA24 | interval | sit_down | 242 | 18 | 4 |
| GMDCSA24 | clip only | bending | 73 | 2 | 2 |
| GMDCSA24 | clip only | picking_up | 722 | 12 | 4 |
| GMDCSA24 | clip only | push_ups | 185 | 4 | 2 |
| GMDCSA24 | clip only | sleeping | 730 | 14 | 4 |

### Proposed split only

Reserve CAUCAFall 2, 6 and 9 together as a final group covering three recorded light settings, excluding them from all weighting and tuning. Their data quality was audited here. They are not a blind external dataset. GMDCSA has already been explored extensively. Each development row below would be the validation group once with the other ten used for training. The two pilot cameras stay together outside every split. No model selection or validation scoring was run.

| split | group | ADL | Fall sitting (unknown) | from_bed | from_elevated_standing | from_sitting_chair | other/unknown | standing_backward | standing_forward | standing_sideways |
|---|---|---|---|---|---|---|---|---|---|---|
| development | CAUCAFall/1 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/10 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/3 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/4 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/5 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/7 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | CAUCAFall/8 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| development | GMDCSA24/1 | 16 | 0 | 0 | 0 | 1 | 1 | 4 | 2 | 3 |
| development | GMDCSA24/2 | 23 | 0 | 0 | 0 | 0 | 2 | 7 | 7 | 6 |
| development | GMDCSA24/3 | 22 | 0 | 1 | 0 | 0 | 7 | 7 | 3 | 3 |
| development | GMDCSA24/4 | 20 | 0 | 9 | 1 | 1 | 0 | 0 | 4 | 1 |
| pilot | UP-Fall/1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| reserve | CAUCAFall/2 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| reserve | CAUCAFall/6 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| reserve | CAUCAFall/9 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |

The [dry run](dry_run.csv) uses the existing Job B feature, label and weighting functions in an offline adapter. It checks finite feature matrices, training-only class mass, unknown positive weight, subject separation and untouched validation rows. No fit step exists in the adapter. The live forest and monitor were exercised read-only on cached measured poses using the offline selection policy. The event matching smoke check verifies one-to-one matching in [onset − 1 s, fall end + 3 s], per-type hit fractions and clip/subject counts, signed onset delay and exact 95% intervals for the fraction of ADL clips with an alert. No scores are reported. It does not test the full live tracker or prove real-world reliability.

### Acquisition priorities

CAUCAFall forward is also fragile. Only four of ten subjects contribute usable positives under the narrower band, 30/92 windows. Review visibility and acquisition gaps before treating the directional folders as adequate coverage.

1. Bed has ten clips across two people, nine from one person. Chair has two clips across two people. Elevated standing has one clip for one person. The proposed reserve contains none of these known types. Target at least eight additional distinct people per type with at least two episodes each and reserve at least four independent people per rare type for future testing. Use existing labeled, padded and supervised footage only. Do not attempt falls at home or on stairs.
2. For UP-Fall, prioritize the 48 Activity 5 archives for subjects 2–9, trials 1–3, both cameras. The empty-chair scenario needs its own starting-posture check before pooling it with falls from seated. Then consider Activities 1–4 for those subjects, 192 archives. [Exact candidate filenames](suggested_downloads.csv) come from the pinned path stems, without assuming remote availability. None counted as present. These downloads do not fill bed or elevated gaps.
3. Keep the ten CAUCAFall sitting clips and ten GMDCSA unknowns out of type balancing. Add independent ADL subjects and longer normal sequences in each view, particularly kneeling, hopping, sleep and push-ups.

### Reproduction and boundaries

Run inventory.py, extract.py, audit.py and report.py in order with Python 3.13 and the project dependencies. The archive reader used PyAV 19.1.0 in a temporary dependency directory outside the repository. followups.py reads the prior offline outputs and regenerates the control intervals, loss breakdown and corrected challenge table. Never rerun the historical training jobs to regenerate this report. [File inventory](files.txt) lists project changes. No Git commit, push, training or Part 2.
