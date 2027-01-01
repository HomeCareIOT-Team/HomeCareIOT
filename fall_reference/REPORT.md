# Fall detector reference experiment

**Development baseline only.** All 11 training folds chose two-stage association. The 320 reference recovered 84/105 events, with 21 missed and 35 false alerts in 18/116 normal clips. Median matched delay was 1.13 s. CAUCAFall recall was 21/35 versus 63/70 on GMDCSA-24. Neither deployment nor a final held-out evaluation is justified by this comparison.

**Perception.** Night accounts for 23/212 missing skeletons during falling and 100/739 during fallen. Only one development person represents night. At 640 and 0.10, 498/663 localization misses had interior boxes without an occlusion mark. Of those 498, 228 had no predicted person and 270 had insufficient overlap. Median model inference on this laptop was approximately 23, 34, 42 and 65 ms per frame at 320, 416, 480 and 640. These times exclude capture and postprocessing. Larger inputs improved localization, but their effect on event detection was not tested.

## Reserve and corrected labels

Only split and metadata bookkeeping covers the reserve. No new image, box, pose, classifier or tuning run on these subjects. Prior Part 1 data-quality review included them. They cannot serve as a completely unseen external source. All reserve views are CAUCAFall, one camera. No confirmed bed, elevated or chair falls are represented.

| split | group | ADL | from_bed | from_elevated_standing | from_sitting_chair | from_sitting_unspecified | other/unknown | standing_backward | standing_forward | standing_sideways |
|---|---|---|---|---|---|---|---|---|---|---||
| reserve | CAUCAFall/2 | 5 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 2 |
| reserve | CAUCAFall/6 | 5 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 2 |
| reserve | CAUCAFall/9 | 5 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 2 |

The 10 sitting clips use start_posture sitting, direction unknown, surface unspecified and their own weighting category. Fold groups use the dataset plus subject. The nine disputed GMDCSA-24 clips and UP-Fall pilot remain excluded. See [corrected manifest](manifest.csv) and [split](split.csv).

| split | dataset | category | clips | subjects |
|---|---|---|---|---||
| development | CAUCAFall | ADL | 35 | 7 |
| development | CAUCAFall | from_sitting_unspecified | 7 | 7 |
| development | CAUCAFall | standing_backward | 7 | 7 |
| development | CAUCAFall | standing_forward | 7 | 7 |
| development | CAUCAFall | standing_sideways | 14 | 7 |
| development | GMDCSA24 | ADL | 81 | 4 |
| development | GMDCSA24 | from_bed | 10 | 2 |
| development | GMDCSA24 | from_elevated_standing | 1 | 1 |
| development | GMDCSA24 | from_sitting_chair | 2 | 2 |
| development | GMDCSA24 | other/unknown | 10 | 3 |
| development | GMDCSA24 | standing_backward | 18 | 3 |
| development | GMDCSA24 | standing_forward | 16 | 4 |
| development | GMDCSA24 | standing_sideways | 13 | 4 |
| reserve | CAUCAFall | ADL | 15 | 3 |
| reserve | CAUCAFall | from_sitting_unspecified | 3 | 3 |
| reserve | CAUCAFall | standing_backward | 3 | 3 |
| reserve | CAUCAFall | standing_forward | 3 | 3 |
| reserve | CAUCAFall | standing_sideways | 6 | 3 |

The [dataset paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC9508401/) and supplied posture convention inform the categories. The workbook inside the supplied ZIP is named Dataset details.xlsx. Worksheet rows supply light, distance in metres, angle in degrees and the occlusion check (Wingdings tick). Zero lux is grouped as night. No measured brightness threshold or inference of IR hardware. Use the new manifest for these experiments. Original reports remain intact.

## Pose availability at 8 Hz

Part 1 selection on development only, per phase. No IoU condition here. share_of_loss is the fraction of unusable skeletons in that phase attributable by count to each lighting group. Lighting is fixed per participant, so comparisons are descriptive. Night contains only subject 8.

| phase | lighting | metric | clips | subjects | lost | share_of_loss | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| fall | artificial | usable | 15 | 3 | 74 | 0.349 | 211/285 | 74.0 | 68.5–79.0 | 67.4–84.6 |
| fall | natural | usable | 15 | 3 | 115 | 0.542 | 164/279 | 58.8 | 52.8–64.6 | 41.2–67.6 |
| fall | night | usable | 5 | 1 | 23 | 0.108 | 78/101 | 77.2 | 67.8–85.0 | — |
| fallen | artificial | usable | 15 | 3 | 372 | 0.503 | 467/839 | 55.7 | 52.2–59.1 | 46.0–66.4 |
| fallen | natural | usable | 13 | 3 | 267 | 0.361 | 140/407 | 34.4 | 29.8–39.2 | 13.0–66.0 |
| fallen | night | usable | 5 | 1 | 100 | 0.135 | 141/241 | 58.5 | 52.0–64.8 | — |

## Annotated detection at native 20 Hz

For the 35 development fall clips, match same-stem annotation TXT to PNG and align ordered PNGs against AVI timestamps by minimum mean absolute grayscale thumbnail error across possible constant offsets. All 35 favored offset zero with one extra trailing PNG. [Alignment](alignment.csv). 5,380 valid annotated frames. Use both annotation classes as person boxes and OmniFall alone for timing. Score half-open fall and fallen intervals. Each development frame counted once. Each static NCNN export used the same pose checkpoint and square input. A hit means any retained person box with IoU ≥0.50. Threshold at 0.10 once then filter the same post-NMS predictions at 0.25. No tracking. These are localization rates and do not measure unmatched false detections. no_box counts empty predictions, poor_overlap includes wrong people or insufficient localization.

Exact intervals use Clopper–Pearson treating observations as independent. Nearby frames and repeated recordings are correlated. Cluster intervals resample contributing subjects 5,000 times with seed 42 and are omitted for a single subject. Very few subjects make intervals unstable or degenerate, including all-hit and all-miss cells.

| size | conf | name | clips | subjects | no_box | poor_overlap | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| 320 | 0.1 | all | 35 | 7 | 957 | 1095 | 3328/5380 | 61.9 | 60.5–63.2 | 49.4–70.9 |
| 320 | 0.25 | all | 35 | 7 | 2579 | 326 | 2475/5380 | 46.0 | 44.7–47.3 | 34.4–56.0 |
| 416 | 0.1 | all | 35 | 7 | 585 | 614 | 4181/5380 | 77.7 | 76.6–78.8 | 66.7–85.8 |
| 416 | 0.25 | all | 35 | 7 | 1641 | 274 | 3465/5380 | 64.4 | 63.1–65.7 | 51.0–75.9 |
| 480 | 0.1 | all | 35 | 7 | 520 | 500 | 4360/5380 | 81.0 | 80.0–82.1 | 70.9–89.0 |
| 480 | 0.25 | all | 35 | 7 | 1322 | 260 | 3798/5380 | 70.6 | 69.4–71.8 | 58.8–79.8 |
| 640 | 0.1 | all | 35 | 7 | 334 | 329 | 4717/5380 | 87.7 | 86.8–88.5 | 79.9–93.5 |
| 640 | 0.25 | all | 35 | 7 | 823 | 225 | 4332/5380 | 80.5 | 79.4–81.6 | 70.6–87.8 |

### Lighting

| size | conf | name | clips | subjects | no_box | poor_overlap | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| 320 | 0.1 | artificial | 15 | 3 | 166 | 633 | 2010/2809 | 71.6 | 69.8–73.2 | 69.2–76.7 |
| 320 | 0.1 | natural | 15 | 3 | 679 | 184 | 856/1719 | 49.8 | 47.4–52.2 | 28.1–71.6 |
| 320 | 0.1 | night | 5 | 1 | 112 | 278 | 462/852 | 54.2 | 50.8–57.6 | — |
| 320 | 0.25 | artificial | 15 | 3 | 1157 | 169 | 1483/2809 | 52.8 | 50.9–54.7 | 44.8–64.7 |
| 320 | 0.25 | natural | 15 | 3 | 1017 | 43 | 659/1719 | 38.3 | 36.0–40.7 | 14.1–60.2 |
| 320 | 0.25 | night | 5 | 1 | 405 | 114 | 333/852 | 39.1 | 35.8–42.5 | — |
| 416 | 0.1 | artificial | 15 | 3 | 171 | 184 | 2454/2809 | 87.4 | 86.1–88.6 | 83.2–89.9 |
| 416 | 0.1 | natural | 15 | 3 | 295 | 300 | 1124/1719 | 65.4 | 63.1–67.6 | 48.0–78.2 |
| 416 | 0.1 | night | 5 | 1 | 119 | 130 | 603/852 | 70.8 | 67.6–73.8 | — |
| 416 | 0.25 | artificial | 15 | 3 | 579 | 85 | 2145/2809 | 76.4 | 74.7–77.9 | 64.2–84.8 |
| 416 | 0.25 | natural | 15 | 3 | 732 | 113 | 874/1719 | 50.8 | 48.5–53.2 | 30.0–64.3 |
| 416 | 0.25 | night | 5 | 1 | 330 | 76 | 446/852 | 52.3 | 48.9–55.7 | — |
| 480 | 0.1 | artificial | 15 | 3 | 136 | 141 | 2532/2809 | 90.1 | 89.0–91.2 | 83.7–94.2 |
| 480 | 0.1 | natural | 15 | 3 | 306 | 212 | 1201/1719 | 69.9 | 67.6–72.0 | 54.9–79.2 |
| 480 | 0.1 | night | 5 | 1 | 78 | 147 | 627/852 | 73.6 | 70.5–76.5 | — |
| 480 | 0.25 | artificial | 15 | 3 | 416 | 99 | 2294/2809 | 81.7 | 80.2–83.1 | 75.2–85.0 |
| 480 | 0.25 | natural | 15 | 3 | 691 | 66 | 962/1719 | 56.0 | 53.6–58.3 | 39.9–66.9 |
| 480 | 0.25 | night | 5 | 1 | 215 | 95 | 542/852 | 63.6 | 60.3–66.9 | — |
| 640 | 0.1 | artificial | 15 | 3 | 129 | 85 | 2595/2809 | 92.4 | 91.3–93.3 | 89.1–97.2 |
| 640 | 0.1 | natural | 15 | 3 | 188 | 130 | 1401/1719 | 81.5 | 79.6–83.3 | 65.4–97.5 |
| 640 | 0.1 | night | 5 | 1 | 17 | 114 | 721/852 | 84.6 | 82.0–87.0 | — |
| 640 | 0.25 | artificial | 15 | 3 | 303 | 79 | 2427/2809 | 86.4 | 85.1–87.6 | 81.8–92.0 |
| 640 | 0.25 | natural | 15 | 3 | 437 | 34 | 1248/1719 | 72.6 | 70.4–74.7 | 52.1–92.2 |
| 640 | 0.25 | night | 5 | 1 | 83 | 112 | 657/852 | 77.1 | 74.1–79.9 | — |

### Type

| size | conf | name | clips | subjects | no_box | poor_overlap | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| 320 | 0.1 | from_sitting_unspecified | 7 | 7 | 193 | 199 | 893/1285 | 69.5 | 66.9–72.0 | 49.1–87.8 |
| 320 | 0.1 | standing_backward | 7 | 7 | 88 | 213 | 719/1020 | 70.5 | 67.6–73.3 | 48.6–86.1 |
| 320 | 0.1 | standing_forward | 7 | 7 | 331 | 291 | 360/982 | 36.7 | 33.6–39.8 | 27.5–49.5 |
| 320 | 0.1 | standing_sideways | 14 | 7 | 345 | 392 | 1356/2093 | 64.8 | 62.7–66.8 | 47.8–80.8 |
| 320 | 0.25 | from_sitting_unspecified | 7 | 7 | 481 | 59 | 745/1285 | 58.0 | 55.2–60.7 | 39.3–75.9 |
| 320 | 0.25 | standing_backward | 7 | 7 | 384 | 70 | 566/1020 | 55.5 | 52.4–58.6 | 34.2–72.2 |
| 320 | 0.25 | standing_forward | 7 | 7 | 701 | 59 | 222/982 | 22.6 | 20.0–25.4 | 16.8–32.8 |
| 320 | 0.25 | standing_sideways | 14 | 7 | 1013 | 138 | 942/2093 | 45.0 | 42.9–47.2 | 28.3–62.8 |
| 416 | 0.1 | from_sitting_unspecified | 7 | 7 | 177 | 154 | 954/1285 | 74.2 | 71.8–76.6 | 54.6–90.5 |
| 416 | 0.1 | standing_backward | 7 | 7 | 50 | 138 | 832/1020 | 81.6 | 79.1–83.9 | 62.9–95.1 |
| 416 | 0.1 | standing_forward | 7 | 7 | 221 | 121 | 640/982 | 65.2 | 62.1–68.2 | 45.8–82.5 |
| 416 | 0.1 | standing_sideways | 14 | 7 | 137 | 201 | 1755/2093 | 83.9 | 82.2–85.4 | 73.5–94.3 |
| 416 | 0.25 | from_sitting_unspecified | 7 | 7 | 384 | 59 | 842/1285 | 65.5 | 62.9–68.1 | 43.7–85.2 |
| 416 | 0.25 | standing_backward | 7 | 7 | 192 | 95 | 733/1020 | 71.9 | 69.0–74.6 | 47.1–91.0 |
| 416 | 0.25 | standing_forward | 7 | 7 | 451 | 42 | 489/982 | 49.8 | 46.6–53.0 | 28.7–68.6 |
| 416 | 0.25 | standing_sideways | 14 | 7 | 614 | 78 | 1401/2093 | 66.9 | 64.9–69.0 | 53.0–81.5 |
| 480 | 0.1 | from_sitting_unspecified | 7 | 7 | 136 | 89 | 1060/1285 | 82.5 | 80.3–84.5 | 67.7–94.8 |
| 480 | 0.1 | standing_backward | 7 | 7 | 47 | 144 | 829/1020 | 81.3 | 78.7–83.6 | 60.2–95.5 |
| 480 | 0.1 | standing_forward | 7 | 7 | 180 | 90 | 712/982 | 72.5 | 69.6–75.3 | 54.7–86.3 |
| 480 | 0.1 | standing_sideways | 14 | 7 | 157 | 177 | 1759/2093 | 84.0 | 82.4–85.6 | 76.3–92.1 |
| 480 | 0.25 | from_sitting_unspecified | 7 | 7 | 272 | 40 | 973/1285 | 75.7 | 73.3–78.0 | 55.4–91.6 |
| 480 | 0.25 | standing_backward | 7 | 7 | 144 | 100 | 776/1020 | 76.1 | 73.3–78.7 | 52.7–92.6 |
| 480 | 0.25 | standing_forward | 7 | 7 | 391 | 26 | 565/982 | 57.5 | 54.4–60.7 | 32.0–77.4 |
| 480 | 0.25 | standing_sideways | 14 | 7 | 515 | 94 | 1484/2093 | 70.9 | 68.9–72.8 | 63.2–78.4 |
| 640 | 0.1 | from_sitting_unspecified | 7 | 7 | 106 | 83 | 1096/1285 | 85.3 | 83.2–87.2 | 71.5–96.8 |
| 640 | 0.1 | standing_backward | 7 | 7 | 20 | 64 | 936/1020 | 91.8 | 89.9–93.4 | 83.4–98.1 |
| 640 | 0.1 | standing_forward | 7 | 7 | 48 | 59 | 875/982 | 89.1 | 87.0–91.0 | 77.7–96.3 |
| 640 | 0.1 | standing_sideways | 14 | 7 | 160 | 123 | 1810/2093 | 86.5 | 84.9–87.9 | 80.7–93.1 |
| 640 | 0.25 | from_sitting_unspecified | 7 | 7 | 241 | 41 | 1003/1285 | 78.1 | 75.7–80.3 | 58.6–93.2 |
| 640 | 0.25 | standing_backward | 7 | 7 | 122 | 41 | 857/1020 | 84.0 | 81.6–86.2 | 68.2–95.3 |
| 640 | 0.25 | standing_forward | 7 | 7 | 151 | 38 | 793/982 | 80.8 | 78.1–83.2 | 62.8–92.7 |
| 640 | 0.25 | standing_sideways | 14 | 7 | 309 | 105 | 1679/2093 | 80.2 | 78.4–81.9 | 74.8–86.6 |

### Visibility

| size | conf | name | clips | subjects | no_box | poor_overlap | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| 320 | 0.1 | edge unflagged | 3 | 3 | 26 | 12 | 27/65 | 41.5 | 29.4–54.4 | 0.0–42.9 |
| 320 | 0.1 | interior unflagged | 29 | 7 | 861 | 825 | 2528/4214 | 60.0 | 58.5–61.5 | 49.1–68.9 |
| 320 | 0.1 | occlusion flagged | 6 | 3 | 70 | 258 | 773/1101 | 70.2 | 67.4–72.9 | 23.3–82.4 |
| 320 | 0.25 | edge unflagged | 3 | 3 | 56 | 0 | 9/65 | 13.8 | 6.5–24.7 | 0.0–14.3 |
| 320 | 0.25 | interior unflagged | 29 | 7 | 2054 | 233 | 1927/4214 | 45.7 | 44.2–47.2 | 33.6–55.5 |
| 320 | 0.25 | occlusion flagged | 6 | 3 | 469 | 93 | 539/1101 | 49.0 | 46.0–52.0 | 18.0–67.3 |
| 416 | 0.1 | edge unflagged | 3 | 3 | 2 | 0 | 63/65 | 96.9 | 89.3–99.6 | 0.0–100.0 |
| 416 | 0.1 | interior unflagged | 29 | 7 | 528 | 476 | 3210/4214 | 76.2 | 74.9–77.5 | 69.4–82.2 |
| 416 | 0.1 | occlusion flagged | 6 | 3 | 55 | 138 | 908/1101 | 82.5 | 80.1–84.7 | 25.6–94.8 |
| 416 | 0.25 | edge unflagged | 3 | 3 | 9 | 1 | 55/65 | 84.6 | 73.5–92.4 | 0.0–87.3 |
| 416 | 0.25 | interior unflagged | 29 | 7 | 1410 | 215 | 2589/4214 | 61.4 | 59.9–62.9 | 52.0–71.4 |
| 416 | 0.25 | occlusion flagged | 6 | 3 | 222 | 58 | 821/1101 | 74.6 | 71.9–77.1 | 19.8–91.2 |
| 480 | 0.1 | edge unflagged | 3 | 3 | 4 | 2 | 59/65 | 90.8 | 81.0–96.5 | 0.0–100.0 |
| 480 | 0.1 | interior unflagged | 29 | 7 | 451 | 417 | 3346/4214 | 79.4 | 78.1–80.6 | 71.9–86.5 |
| 480 | 0.1 | occlusion flagged | 6 | 3 | 65 | 81 | 955/1101 | 86.7 | 84.6–88.7 | 47.7–94.5 |
| 480 | 0.25 | edge unflagged | 3 | 3 | 5 | 2 | 58/65 | 89.2 | 79.1–95.6 | 0.0–100.0 |
| 480 | 0.25 | interior unflagged | 29 | 7 | 1074 | 212 | 2928/4214 | 69.5 | 68.1–70.9 | 60.2–78.4 |
| 480 | 0.25 | occlusion flagged | 6 | 3 | 243 | 46 | 812/1101 | 73.8 | 71.0–76.3 | 26.7–84.8 |
| 640 | 0.1 | edge unflagged | 3 | 3 | 2 | 0 | 63/65 | 96.9 | 89.3–99.6 | 0.0–100.0 |
| 640 | 0.1 | interior unflagged | 29 | 7 | 228 | 270 | 3716/4214 | 88.2 | 87.2–89.1 | 81.5–94.0 |
| 640 | 0.1 | occlusion flagged | 6 | 3 | 104 | 59 | 938/1101 | 85.2 | 83.0–87.2 | 55.8–97.3 |
| 640 | 0.25 | edge unflagged | 3 | 3 | 3 | 0 | 62/65 | 95.4 | 87.1–99.0 | 0.0–100.0 |
| 640 | 0.25 | interior unflagged | 29 | 7 | 571 | 198 | 3445/4214 | 81.8 | 80.6–82.9 | 72.9–89.8 |
| 640 | 0.25 | occlusion flagged | 6 | 3 | 249 | 27 | 825/1101 | 74.9 | 72.3–77.5 | 40.7–86.4 |

An interior, unflagged annotated person with no predicted box is the strongest available evidence of a visible miss. The workbook identifies clips with some occlusion, without severity or timing. Edge means an unflagged box reaches within one pixel of a frame boundary. Neither proves the person is out of frame. No reliable count of fully out-of-frame or heavily occluded frames can be established. The [detailed table](coverage.csv) includes both phases, lighting by type and usable pose matches.

## Selector experiment

The comparison fixes source timestamps, model at 320, 2 s history, causal features and subject eligibility. part1 uses the prior continuity selector. adaptive replays the legacy AdaptiveTracker and monitor, including recent-confirmation recovery. Neither contains dataset-specific geometry for these sources. Older pilot-only spatial regions are excluded. two_stage initializes immediately from the most confident candidate at or above 0.20. Match compatible strong candidates first. Only extend for ≤0.75 s with a weak candidate ≥0.07 when overlap ≥0.30, relative area ≥0.34 and normalized shift ≤0.35. No weak initialization. Features still require three observations over 0.55 s. Box channels use measured endpoints only.

| dataset | label | selector | n | usable | pose | clips | subjects |
|---|---|---|---|---|---|---|---||
| CAUCAFall | fallen | adaptive | 1484 | 758 | 758 | 33 | 7 |
| CAUCAFall | fallen | part1 | 1484 | 665 | 613 | 33 | 7 |
| CAUCAFall | fallen | two_stage | 1484 | 1064 | 820 | 33 | 7 |
| CAUCAFall | positive | adaptive | 464 | 319 | 319 | 35 | 7 |
| CAUCAFall | positive | part1 | 464 | 246 | 245 | 35 | 7 |
| CAUCAFall | positive | two_stage | 464 | 336 | 299 | 35 | 7 |
| GMDCSA24 | fallen | adaptive | 1476 | 1144 | 1144 | 69 | 4 |
| GMDCSA24 | fallen | part1 | 1476 | 965 | 896 | 69 | 4 |
| GMDCSA24 | fallen | two_stage | 1476 | 1280 | 1140 | 69 | 4 |
| GMDCSA24 | positive | adaptive | 640 | 523 | 523 | 65 | 4 |
| GMDCSA24 | positive | part1 | 640 | 463 | 451 | 65 | 4 |
| GMDCSA24 | positive | two_stage | 640 | 552 | 536 | 65 | 4 |

Old retained GMDCSA endpoints that Part 1 lost, including the 58 weak and 22 short-history positives. Recovery counts refer to feature availability, not confirmed identity. [Endpoint details](loss.csv).

| label | reason | count | two_stage | adaptive |
|---|---|---|---|---||
| fallen | short_span | 15 | 13 | 15 |
| fallen | under_three | 37 | 31 | 37 |
| fallen | weak | 182 | 169 | 182 |
| positive | short_span | 7 | 6 | 7 |
| positive | under_three | 15 | 14 | 15 |
| positive | weak | 58 | 56 | 58 |

## Development reference only

All 11,956 eligible validation endpoints across 221 clips were retained. FallForwardS8 had no scorable windows and counts as a missed event. Every ADL clip had at least one score.

Each fold selected a general method using only its ten training subjects, maximizing mean usable-window fraction across the four dataset by positive/fallen cells. No event labels from the validation subject informed selection. This is a coverage criterion. It does not guarantee the correct person. Choices across 11 folds were {'two_stage': 11}. [Fold ledger](folds.csv).

150 trees, minimum leaf 2, seed 42, 8 Hz, trailing 2 s, zero masked pose channels with box-only fallback, mirroring off. Equal total class mass with known positive types balanced across datasets, people and clips within type. Unknown positives retain ordinary clip mass. Negative interval groups weighted separately. Ignore ±0.5 s around onset in training. Fallen state kept separate. No validation trimming for the band or lack of poses. An unscorable endpoint cannot alert. A new positive run needs two successive scores ≥0.50 in the same segment within 0.25 s. One alert per continuous run. This offline convention was fixed before fitting. The live motion gate is not used.

One-to-one matching within onset − 1 s through impact + 3 s. Delays are signed seconds from onset for detected events only. Quartiles describe spread. Unknown is an audit row. Fewer than four contributors means untested. Counts and intervals are exploratory because development subjects were previously studied.

| category | clips | subjects | median_delay | mean_delay | q25 | q75 | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---|---||
| all | 105 | 11 | 1.132 | 1.231 | 0.81 | 1.406 | 84/105 | 80.0 | 71.1–87.2 | 65.6–87.7 |
| CAUCAFall | 35 | 7 | 1.06 | 1.181 | 0.88 | 1.37 | 21/35 | 60.0 | 42.1–76.1 | 48.6–71.4 |
| GMDCSA24 | 70 | 4 | 1.144 | 1.248 | 0.808 | 1.458 | 63/70 | 90.0 | 80.5–95.9 | 84.1–94.3 |
| from_bed | 10 | 2 | 1.426 | 1.819 | 1.22 | 2.315 | 8/10 | 80.0 | 44.4–97.5 | 77.8–100.0 |
| from_elevated_standing | 1 | 1 | 1.004 | 1.004 | 1.004 | 1.004 | 1/1 | 100.0 | 2.5–100.0 | — |
| from_sitting_chair | 2 | 2 | 1.132 | 1.132 | 1.132 | 1.132 | 1/2 | 50.0 | 1.3–98.7 | 0.0–100.0 |
| from_sitting_unspecified | 7 | 7 | 1.275 | 1.498 | 1.118 | 1.655 | 4/7 | 57.1 | 18.4–90.1 | 14.3–85.7 |
| other/unknown | 10 | 3 | 1.177 | 1.502 | 0.878 | 2.236 | 8/10 | 80.0 | 44.4–97.5 | 71.4–100.0 |
| standing_backward | 25 | 10 | 1.06 | 1.169 | 0.76 | 1.506 | 23/25 | 92.0 | 74.0–99.0 | 78.9–100.0 |
| standing_forward | 23 | 11 | 1.132 | 1.082 | 0.908 | 1.288 | 17/23 | 73.9 | 51.6–89.8 | 35.7–91.2 |
| standing_sideways | 27 | 11 | 0.945 | 1.066 | 0.683 | 1.204 | 22/27 | 81.5 | 61.9–93.7 | 63.6–93.8 |

### Hard negatives

An alarm anywhere in an ADL clip counts. The hit fraction here means clips with at least one false alarm. alerts_per_clip counts all alarm runs. Tags can overlap. Sit-down and lie-down include whole ADLs containing the corresponding labeled transition. [Events](events.csv) and [out-of-fold scores](oof.csv).

| category | clips | subjects | alerts | alerts_per_clip | no_score | hit / n | % | 95% exact | 95% cluster |
|---|---|---|---|---|---|---|---|---|---||
| all | 116 | 11 | 35 | 0.302 | 0 | 18/116 | 15.5 | 9.5–23.4 | 8.3–25.0 |
| bending | 2 | 2 | 0 | 0.0 | 0 | 0/2 | 0.0 | 0.0–84.2 | 0.0–0.0 |
| hopping | 7 | 7 | 0 | 0.0 | 0 | 0/7 | 0.0 | 0.0–41.0 | 0.0–0.0 |
| kneeling | 7 | 7 | 6 | 0.857 | 0 | 2/7 | 28.6 | 3.7–71.0 | 0.0–57.1 |
| lie_down | 11 | 4 | 2 | 0.182 | 0 | 2/11 | 18.2 | 2.3–51.8 | 0.0–50.0 |
| other | 40 | 11 | 3 | 0.075 | 0 | 2/40 | 5.0 | 0.6–16.9 | 0.0–14.8 |
| picking_up | 19 | 11 | 7 | 0.368 | 0 | 3/19 | 15.8 | 3.4–39.6 | 0.0–35.3 |
| push_ups | 4 | 2 | 7 | 1.75 | 0 | 3/4 | 75.0 | 19.4–99.4 | 66.7–100.0 |
| sit_down | 29 | 11 | 11 | 0.379 | 0 | 7/29 | 24.1 | 10.3–43.5 | 5.9–38.1 |
| sleeping | 14 | 4 | 2 | 0.143 | 0 | 2/14 | 14.3 | 1.8–42.8 | 0.0–28.6 |

## Detector fine-tuning proposal only

Freeze the reserve. For every outer fold, start from the same original checkpoint. Use CAUCAFall training subjects only for detector updates and a subject-separated inner split for early stopping and confidence choices. Exclude all views, adjacent frames, derived crops and near duplicates of held people. Never reuse one detector trained on all development subjects across outer folds. Regenerate outer validation poses with the fold-specific detector and use inner cross-fitted poses for classifier training to avoid artificially clean in-sample features.

Audit box alignment, clipping and unlabeled bystanders. Map both action labels to person. Combine sampled lying and transition images with standing, seated, ADL and verified empty-room negatives. Add independent night subjects, camera angles, occlusion severity and frame-level visibility labels. For a pose model the boxes alone cannot supervise the 17 joints. Use a separate detector with a frozen pose estimator, or a verified box-only loss with pose supervision masked and a keypoint regression check. Compare localization, false detections, usable skeletons, event recall, delay and runtime in untouched outer groups before any deployment decision. No detector fine-tuning was run.

## Reproduction

No new package was installed in this run. The existing PyAV 19.1.0 installation was made available through PYTHONPATH for ZIP decoding. The pinned requirements are in this project and no script depends on the temporary path. Workbook parsing uses Python's XML library.

Use Python 3.13 with [requirements](requirements.txt). Run export.py, data.py, infer.py, coverage.py, candidates.py, selector.py, baseline.py and report.py serially from this directory or the project root. Requires the existing prior caches, labels and dataset ZIP. No raw media copied, no trained forest persisted. [Project file inventory](files.txt).
