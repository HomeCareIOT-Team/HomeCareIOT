# Resolution and operating-point study

**Main finding.** At the reference settings, 640 caught two more falls than 480 and raised alarms on five fewer normal clips. Median processing increased from 64.6 to 91.7 ms. At 640, 4.1% of measured frames exceeded the 125 ms budget. The two additional detections are a small difference on a shared development sample.

**Sitting-down constraint.** Of 108 policies without confirmation, 37 met the observed limit. The most sensitive passing 480 policy missed five more events than its reference. At 640 the cost was eleven events. A two-second continuous confirmation retained at most 17/105 detections. Three seconds retained at most 4/105 and five retained none. Short remaining footage, score interruptions and the unchanged deadline can all prevent a match. Treat the confirmation results as specific to this rule.

Development only. 221 clips from 11 people, 105 falls and 116 ADL clips. No reserve 2, 6 or 9 from CAUCAFall. No UP-Fall pilot, disputed clips or mirroring. Resolution is the NCNN model's square input size. All three runs use candidate confidence ≥0.10, new-track confidence ≥0.20 and the same two-stage association. Old 0.07 runs are outside this comparison. All 15,492 frames per size use identical timestamp indices.

## Event recall and delay

Reference operating point is score ≥0.50 on two consecutive windows, no confirmation. One alert per above-threshold run. Missing scores, a different segment or a gap over 0.25 s reset the run. Each clip has at most one target. Match the first alert in [onset − 1 s, impact + 3 s]. Delays in seconds relative to onset cover matched events only. p25 and p75 show spread. Unknown is included in aggregate recall and shown for auditing. Types with fewer than four people remain untested regardless of point estimate.

| size | name | clips | subjects | median | mean | p25 | p75 | count | % | 95% exact | 95% by subject |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 320 | CAUCAFall | 35 | 7 | 0.95 | 1.112 | 0.888 | 1.348 | 18/35 | 51.429 | 34.0–68.6 | 42.9–57.1 |
| 480 | CAUCAFall | 35 | 7 | 1.1 | 1.322 | 0.91 | 1.4 | 29/35 | 82.857 | 66.4–93.4 | 71.4–94.3 |
| 640 | CAUCAFall | 35 | 7 | 1.075 | 1.349 | 0.812 | 1.4 | 30/35 | 85.714 | 69.7–95.2 | 68.6–97.1 |
| 320 | GMDCSA24 | 70 | 4 | 1.132 | 1.19 | 0.792 | 1.58 | 61/70 | 87.143 | 77.0–93.9 | 81.1–93.9 |
| 480 | GMDCSA24 | 70 | 4 | 1.144 | 1.325 | 0.855 | 1.695 | 64/70 | 91.429 | 82.3–96.8 | 81.2–98.1 |
| 640 | GMDCSA24 | 70 | 4 | 1.092 | 1.209 | 0.747 | 1.504 | 65/70 | 92.857 | 84.1–97.6 | 84.7–100.0 |
| 320 | from_bed | 10 | 2 | 1.232 | 1.541 | 1.216 | 1.882 | 7/10 | 70.0 | 34.8–93.3 | 0.0–77.8 |
| 480 | from_bed | 10 | 2 | 1.85 | 2.079 | 1.332 | 2.447 | 8/10 | 80.0 | 44.4–97.5 | 77.8–100.0 |
| 640 | from_bed | 10 | 2 | 1.62 | 2.063 | 1.456 | 2.797 | 7/10 | 70.0 | 34.8–93.3 | 66.7–100.0 |
| 320 | from_elevated_standing | 1 | 1 | 1.004 | 1.004 | 1.004 | 1.004 | 1/1 | 100.0 | 2.5–100.0 | — |
| 480 | from_elevated_standing | 1 | 1 | 1.004 | 1.004 | 1.004 | 1.004 | 1/1 | 100.0 | 2.5–100.0 | — |
| 640 | from_elevated_standing | 1 | 1 | 1.004 | 1.004 | 1.004 | 1.004 | 1/1 | 100.0 | 2.5–100.0 | — |
| 320 | from_sitting_chair | 2 | 2 | 1.132 | 1.132 | 1.132 | 1.132 | 1/2 | 50.0 | 1.3–98.7 | 0.0–100.0 |
| 480 | from_sitting_chair | 2 | 2 | 1.132 | 1.132 | 1.132 | 1.132 | 1/2 | 50.0 | 1.3–98.7 | 0.0–100.0 |
| 640 | from_sitting_chair | 2 | 2 | 1.266 | 1.266 | 1.199 | 1.333 | 2/2 | 100.0 | 15.8–100.0 | 100.0–100.0 |
| 320 | from_sitting_unspecified | 7 | 7 | 1.4 | 1.613 | 1.21 | 1.91 | 3/7 | 42.857 | 9.9–81.6 | 14.3–85.7 |
| 480 | from_sitting_unspecified | 7 | 7 | 1.86 | 2.06 | 1.268 | 2.652 | 4/7 | 57.143 | 18.4–90.1 | 14.3–85.7 |
| 640 | from_sitting_unspecified | 7 | 7 | 2.17 | 2.408 | 1.4 | 2.3 | 5/7 | 71.429 | 29.0–96.3 | 42.9–100.0 |
| 320 | other/unknown | 10 | 3 | 1.177 | 1.374 | 0.862 | 1.955 | 8/10 | 80.0 | 44.4–97.5 | 71.4–100.0 |
| 480 | other/unknown | 10 | 3 | 0.963 | 1.282 | 0.869 | 1.657 | 10/10 | 100.0 | 69.2–100.0 | 100.0–100.0 |
| 640 | other/unknown | 10 | 3 | 0.9 | 1.105 | 0.744 | 1.384 | 9/10 | 90.0 | 55.5–99.7 | 85.7–100.0 |
| 320 | overall | 105 | 11 | 1.12 | 1.172 | 0.798 | 1.412 | 79/105 | 75.238 | 65.9–83.1 | 59.2–84.3 |
| 480 | overall | 105 | 11 | 1.132 | 1.324 | 0.88 | 1.68 | 93/105 | 88.571 | 80.9–94.0 | 79.3–95.2 |
| 640 | overall | 105 | 11 | 1.08 | 1.253 | 0.78 | 1.464 | 95/105 | 90.476 | 83.2–95.3 | 81.7–97.0 |
| 320 | standing_backward | 25 | 10 | 0.962 | 1.14 | 0.751 | 1.598 | 22/25 | 88.0 | 68.8–97.5 | 68.8–100.0 |
| 480 | standing_backward | 25 | 10 | 1.095 | 1.266 | 0.921 | 1.662 | 24/25 | 96.0 | 79.6–99.9 | 90.3–100.0 |
| 640 | standing_backward | 25 | 10 | 1.04 | 1.197 | 0.852 | 1.4 | 25/25 | 100.0 | 86.3–100.0 | 100.0–100.0 |
| 320 | standing_forward | 23 | 11 | 1.118 | 1.059 | 0.777 | 1.256 | 16/23 | 69.565 | 47.1–86.8 | 25.0–88.6 |
| 480 | standing_forward | 23 | 11 | 1.152 | 1.273 | 0.804 | 1.68 | 21/23 | 91.304 | 72.0–98.9 | 76.5–100.0 |
| 640 | standing_forward | 23 | 11 | 1.144 | 1.178 | 0.78 | 1.424 | 21/23 | 91.304 | 72.0–98.9 | 70.6–100.0 |
| 320 | standing_sideways | 27 | 11 | 0.97 | 1.038 | 0.68 | 1.28 | 21/27 | 77.778 | 57.7–91.4 | 60.9–91.4 |
| 480 | standing_sideways | 27 | 11 | 1.07 | 1.092 | 0.677 | 1.247 | 24/27 | 88.889 | 70.8–97.6 | 76.0–100.0 |
| 640 | standing_sideways | 27 | 11 | 0.844 | 0.977 | 0.68 | 1.18 | 25/27 | 92.593 | 75.7–99.1 | 81.8–100.0 |

95% intervals use exact binomial limits and a separate subject bootstrap with 5,000 resamples. The first treats clips or frames as independent. The second is unavailable for one contributor and can collapse with tiny samples. These are exploratory development comparisons with repeated views and overlapping training sets.

## Usable skeletons after association

A measured selection must pass the existing torso and keypoint confidence checks. No box fallback or interpolation counts toward this measure. Phases use half-open pinned intervals, and only clips with that phase contribute. Frame counts do not verify identity.

| size | name | phase | clips | subjects | count | % | 95% exact | 95% by subject |
|---|---|---|---|---|---|---|---|---|
| 320 | CAUCAFall | fall | 35 | 7 | 488/665 | 73.383 | 69.9–76.7 | 65.7–80.2 |
| 480 | CAUCAFall | fall | 35 | 7 | 597/665 | 89.774 | 87.2–92.0 | 83.6–94.4 |
| 640 | CAUCAFall | fall | 35 | 7 | 623/665 | 93.684 | 91.6–95.4 | 88.6–97.3 |
| 320 | GMDCSA24 | fall | 70 | 4 | 973/1078 | 90.26 | 88.3–92.0 | 85.0–96.4 |
| 480 | GMDCSA24 | fall | 70 | 4 | 1001/1078 | 92.857 | 91.2–94.3 | 91.0–96.6 |
| 640 | GMDCSA24 | fall | 70 | 4 | 1009/1078 | 93.599 | 92.0–95.0 | 91.8–97.2 |
| 320 | from_bed | fall | 10 | 2 | 125/145 | 86.207 | 79.5–91.4 | 22.7–97.6 |
| 480 | from_bed | fall | 10 | 2 | 141/145 | 97.241 | 93.1–99.2 | 95.5–97.6 |
| 640 | from_bed | fall | 10 | 2 | 134/145 | 92.414 | 86.8–96.2 | 68.2–96.7 |
| 320 | from_elevated_standing | fall | 1 | 1 | 11/11 | 100.0 | 71.5–100.0 | — |
| 480 | from_elevated_standing | fall | 1 | 1 | 11/11 | 100.0 | 71.5–100.0 | — |
| 640 | from_elevated_standing | fall | 1 | 1 | 11/11 | 100.0 | 71.5–100.0 | — |
| 320 | from_sitting_chair | fall | 2 | 2 | 22/24 | 91.667 | 73.0–99.0 | 81.8–100.0 |
| 480 | from_sitting_chair | fall | 2 | 2 | 23/24 | 95.833 | 78.9–99.9 | 90.9–100.0 |
| 640 | from_sitting_chair | fall | 2 | 2 | 23/24 | 95.833 | 78.9–99.9 | 92.3–100.0 |
| 320 | from_sitting_unspecified | fall | 7 | 7 | 123/156 | 78.846 | 71.6–85.0 | 52.3–98.8 |
| 480 | from_sitting_unspecified | fall | 7 | 7 | 145/156 | 92.949 | 87.7–96.4 | 87.7–98.2 |
| 640 | from_sitting_unspecified | fall | 7 | 7 | 153/156 | 98.077 | 94.5–99.6 | 96.3–99.4 |
| 320 | other/unknown | fall | 10 | 3 | 121/131 | 92.366 | 86.4–96.3 | 90.5–100.0 |
| 480 | other/unknown | fall | 10 | 3 | 124/131 | 94.656 | 89.3–97.8 | 82.6–100.0 |
| 640 | other/unknown | fall | 10 | 3 | 127/131 | 96.947 | 92.4–99.2 | 95.7–100.0 |
| 320 | overall | fall | 105 | 11 | 1461/1743 | 83.821 | 82.0–85.5 | 76.0–89.2 |
| 480 | overall | fall | 105 | 11 | 1598/1743 | 91.681 | 90.3–92.9 | 88.6–94.3 |
| 640 | overall | fall | 105 | 11 | 1632/1743 | 93.632 | 92.4–94.7 | 91.4–96.3 |
| 320 | standing_backward | fall | 25 | 10 | 415/495 | 83.838 | 80.3–87.0 | 73.8–91.4 |
| 480 | standing_backward | fall | 25 | 10 | 445/495 | 89.899 | 86.9–92.4 | 85.0–97.1 |
| 640 | standing_backward | fall | 25 | 10 | 463/495 | 93.535 | 91.0–95.5 | 90.0–99.6 |
| 320 | standing_forward | fall | 23 | 11 | 268/324 | 82.716 | 78.2–86.7 | 64.1–92.6 |
| 480 | standing_forward | fall | 23 | 11 | 292/324 | 90.123 | 86.3–93.1 | 77.3–96.5 |
| 640 | standing_forward | fall | 23 | 11 | 300/324 | 92.593 | 89.2–95.2 | 83.7–97.1 |
| 320 | standing_sideways | fall | 27 | 11 | 376/457 | 82.276 | 78.5–85.7 | 71.8–89.9 |
| 480 | standing_sideways | fall | 27 | 11 | 417/457 | 91.247 | 88.3–93.7 | 86.8–95.5 |
| 640 | standing_sideways | fall | 27 | 11 | 421/457 | 92.123 | 89.3–94.4 | 87.2–96.7 |
| 320 | CAUCAFall | fallen | 33 | 7 | 897/1487 | 60.323 | 57.8–62.8 | 47.8–70.9 |
| 480 | CAUCAFall | fallen | 33 | 7 | 1246/1487 | 83.793 | 81.8–85.6 | 74.6–90.0 |
| 640 | CAUCAFall | fallen | 33 | 7 | 1356/1487 | 91.19 | 89.6–92.6 | 83.8–96.2 |
| 320 | GMDCSA24 | fallen | 69 | 4 | 1140/1487 | 76.664 | 74.4–78.8 | 69.6–81.7 |
| 480 | GMDCSA24 | fallen | 69 | 4 | 1261/1487 | 84.802 | 82.9–86.6 | 80.9–89.8 |
| 640 | GMDCSA24 | fallen | 69 | 4 | 1312/1487 | 88.231 | 86.5–89.8 | 84.4–91.9 |
| 320 | from_bed | fallen | 10 | 2 | 174/240 | 72.5 | 66.4–78.0 | 0.0–87.0 |
| 480 | from_bed | fallen | 10 | 2 | 208/240 | 86.667 | 81.7–90.7 | 65.0–91.0 |
| 640 | from_bed | fallen | 10 | 2 | 208/240 | 86.667 | 81.7–90.7 | 85.5–92.5 |
| 320 | from_elevated_standing | fallen | 1 | 1 | 2/17 | 11.765 | 1.5–36.4 | — |
| 480 | from_elevated_standing | fallen | 1 | 1 | 16/17 | 94.118 | 71.3–99.9 | — |
| 640 | from_elevated_standing | fallen | 1 | 1 | 17/17 | 100.0 | 80.5–100.0 | — |
| 320 | from_sitting_chair | fallen | 2 | 2 | 3/46 | 6.522 | 1.4–17.9 | 0.0–16.7 |
| 480 | from_sitting_chair | fallen | 2 | 2 | 13/46 | 28.261 | 16.0–43.5 | 0.0–72.2 |
| 640 | from_sitting_chair | fallen | 2 | 2 | 11/46 | 23.913 | 12.6–38.8 | 21.4–27.8 |
| 320 | from_sitting_unspecified | fallen | 7 | 7 | 232/358 | 64.804 | 59.6–69.8 | 39.4–91.1 |
| 480 | from_sitting_unspecified | fallen | 7 | 7 | 308/358 | 86.034 | 82.0–89.5 | 65.0–98.6 |
| 640 | from_sitting_unspecified | fallen | 7 | 7 | 321/358 | 89.665 | 86.0–92.6 | 74.9–99.1 |
| 320 | other/unknown | fallen | 9 | 3 | 156/189 | 82.54 | 76.4–87.7 | 31.2–88.8 |
| 480 | other/unknown | fallen | 9 | 3 | 173/189 | 91.534 | 86.6–95.1 | 88.0–100.0 |
| 640 | other/unknown | fallen | 9 | 3 | 180/189 | 95.238 | 91.2–97.8 | 92.8–100.0 |
| 320 | overall | fallen | 102 | 11 | 2037/2974 | 68.494 | 66.8–70.2 | 58.7–75.6 |
| 480 | overall | fallen | 102 | 11 | 2507/2974 | 84.297 | 82.9–85.6 | 79.5–88.6 |
| 640 | overall | fallen | 102 | 11 | 2668/2974 | 89.711 | 88.6–90.8 | 85.6–93.4 |
| 320 | standing_backward | fallen | 23 | 8 | 502/696 | 72.126 | 68.6–75.4 | 56.4–89.9 |
| 480 | standing_backward | fallen | 23 | 8 | 602/696 | 86.494 | 83.7–88.9 | 77.6–96.8 |
| 640 | standing_backward | fallen | 23 | 8 | 622/696 | 89.368 | 86.8–91.6 | 81.5–97.1 |
| 320 | standing_forward | fallen | 23 | 11 | 378/589 | 64.177 | 60.2–68.1 | 34.0–83.6 |
| 480 | standing_forward | fallen | 23 | 11 | 482/589 | 81.834 | 78.5–84.9 | 61.6–93.7 |
| 640 | standing_forward | fallen | 23 | 11 | 572/589 | 97.114 | 95.4–98.3 | 93.3–99.5 |
| 320 | standing_sideways | fallen | 27 | 11 | 590/839 | 70.322 | 67.1–73.4 | 56.0–82.5 |
| 480 | standing_sideways | fallen | 27 | 11 | 705/839 | 84.029 | 81.4–86.4 | 75.8–92.5 |
| 640 | standing_sideways | fallen | 27 | 11 | 737/839 | 87.843 | 85.4–90.0 | 80.6–95.2 |

## False alarms on normal activity

Count is clips with ≥1 alarm / all clips of the type. alerts is total alert runs. per_clip counts repeats. Whole-clip activity tags and labeled transitions can overlap. All 116 clips stay in the denominator.

| size | name | clips | subjects | alerts | per_clip | count | % | 95% exact | 95% by subject |
|---|---|---|---|---|---|---|---|---|---|
| 320 | all | 116 | 11 | 24 | 0.207 | 19/116 | 16.379 | 10.2–24.4 | 9.1–21.0 |
| 480 | all | 116 | 11 | 27 | 0.233 | 18/116 | 15.517 | 9.5–23.4 | 7.4–23.6 |
| 640 | all | 116 | 11 | 21 | 0.181 | 13/116 | 11.207 | 6.1–18.4 | 6.0–16.7 |
| 320 | bending | 2 | 2 | 1 | 0.5 | 1/2 | 50.0 | 1.3–98.7 | 0.0–100.0 |
| 480 | bending | 2 | 2 | 0 | 0.0 | 0/2 | 0.0 | 0.0–84.2 | 0.0–0.0 |
| 640 | bending | 2 | 2 | 0 | 0.0 | 0/2 | 0.0 | 0.0–84.2 | 0.0–0.0 |
| 320 | hopping | 7 | 7 | 0 | 0.0 | 0/7 | 0.0 | 0.0–41.0 | 0.0–0.0 |
| 480 | hopping | 7 | 7 | 0 | 0.0 | 0/7 | 0.0 | 0.0–41.0 | 0.0–0.0 |
| 640 | hopping | 7 | 7 | 0 | 0.0 | 0/7 | 0.0 | 0.0–41.0 | 0.0–0.0 |
| 320 | kneeling | 7 | 7 | 4 | 0.571 | 2/7 | 28.571 | 3.7–71.0 | 0.0–57.1 |
| 480 | kneeling | 7 | 7 | 7 | 1.0 | 4/7 | 57.143 | 18.4–90.1 | 14.3–85.7 |
| 640 | kneeling | 7 | 7 | 6 | 0.857 | 4/7 | 57.143 | 18.4–90.1 | 14.3–85.7 |
| 320 | lie_down | 11 | 4 | 3 | 0.273 | 3/11 | 27.273 | 6.0–61.0 | 8.3–57.1 |
| 480 | lie_down | 11 | 4 | 3 | 0.273 | 3/11 | 27.273 | 6.0–61.0 | 6.7–66.7 |
| 640 | lie_down | 11 | 4 | 1 | 0.091 | 1/11 | 9.091 | 0.2–41.3 | 0.0–50.0 |
| 320 | other | 40 | 11 | 2 | 0.05 | 2/40 | 5.0 | 0.6–16.9 | 0.0–8.5 |
| 480 | other | 40 | 11 | 3 | 0.075 | 2/40 | 5.0 | 0.6–16.9 | 0.0–13.8 |
| 640 | other | 40 | 11 | 2 | 0.05 | 1/40 | 2.5 | 0.1–13.2 | 0.0–6.9 |
| 320 | picking_up | 19 | 11 | 2 | 0.105 | 2/19 | 10.526 | 1.3–33.1 | 0.0–25.0 |
| 480 | picking_up | 19 | 11 | 2 | 0.105 | 2/19 | 10.526 | 1.3–33.1 | 0.0–25.0 |
| 640 | picking_up | 19 | 11 | 1 | 0.053 | 1/19 | 5.263 | 0.1–26.0 | 0.0–20.0 |
| 320 | push_ups | 4 | 2 | 6 | 1.5 | 4/4 | 100.0 | 39.8–100.0 | 100.0–100.0 |
| 480 | push_ups | 4 | 2 | 7 | 1.75 | 4/4 | 100.0 | 39.8–100.0 | 100.0–100.0 |
| 640 | push_ups | 4 | 2 | 6 | 1.5 | 3/4 | 75.0 | 19.4–99.4 | 66.7–100.0 |
| 320 | sit_down | 29 | 11 | 7 | 0.241 | 6/29 | 20.69 | 8.0–39.7 | 0.0–33.3 |
| 480 | sit_down | 29 | 11 | 6 | 0.207 | 4/29 | 13.793 | 3.9–31.7 | 0.0–23.8 |
| 640 | sit_down | 29 | 11 | 5 | 0.172 | 3/29 | 10.345 | 2.2–27.4 | 0.0–17.8 |
| 320 | sleeping | 14 | 4 | 3 | 0.214 | 3/14 | 21.429 | 4.7–50.8 | 7.7–30.8 |
| 480 | sleeping | 14 | 4 | 3 | 0.214 | 3/14 | 21.429 | 4.7–50.8 | 6.7–33.3 |
| 640 | sleeping | 14 | 4 | 1 | 0.071 | 1/14 | 7.143 | 0.2–33.9 | 0.0–23.1 |

## CPU latency

Intel Core i7-12800H, NCNN CPU, no GPU. Same 13 development clips cover all subjects and fall types. Timed during single-frame replay after 2 s warm-up, including advancing and decoding the video, model inference, association, rolling features, forest scoring when available and the alert decision. Excludes model loading, camera capture, display, archive setup, saving and any optional second forest. Replayed scores were checked against cached predictions. Values are milliseconds, over125 is the fraction above the 8 Hz processing budget. Small type samples are timing examples only.

| size | name | n | clips | mean | median | p95 | over125 |
|---|---|---|---|---|---|---|---|
| 320 | ADL | 253 | 4 | 46.622 | 44.608 | 63.001 | 0.0 |
| 480 | ADL | 253 | 4 | 69.125 | 66.971 | 93.97 | 0.0 |
| 640 | ADL | 253 | 4 | 96.061 | 92.608 | 123.721 | 0.047 |
| 320 | CAUCAFall | 453 | 7 | 39.8 | 40.296 | 57.864 | 0.0 |
| 480 | CAUCAFall | 453 | 7 | 65.028 | 63.883 | 89.644 | 0.0 |
| 640 | CAUCAFall | 453 | 7 | 94.595 | 92.404 | 123.65 | 0.042 |
| 320 | GMDCSA24 | 263 | 6 | 41.799 | 42.024 | 59.841 | 0.0 |
| 480 | GMDCSA24 | 263 | 6 | 67.618 | 65.888 | 91.668 | 0.0 |
| 640 | GMDCSA24 | 263 | 6 | 92.743 | 89.685 | 122.732 | 0.038 |
| 320 | from_bed | 79 | 1 | 42.059 | 41.366 | 57.655 | 0.0 |
| 480 | from_bed | 79 | 1 | 66.724 | 65.409 | 88.852 | 0.0 |
| 640 | from_bed | 79 | 1 | 91.468 | 88.754 | 117.722 | 0.051 |
| 320 | from_elevated_standing | 21 | 1 | 32.545 | 27.624 | 50.641 | 0.0 |
| 480 | from_elevated_standing | 21 | 1 | 62.777 | 62.344 | 84.128 | 0.0 |
| 640 | from_elevated_standing | 21 | 1 | 89.844 | 83.321 | 114.43 | 0.048 |
| 320 | from_sitting_chair | 35 | 1 | 32.908 | 30.165 | 49.287 | 0.0 |
| 480 | from_sitting_chair | 35 | 1 | 64.682 | 62.357 | 84.949 | 0.0 |
| 640 | from_sitting_chair | 35 | 1 | 91.383 | 87.911 | 130.819 | 0.086 |
| 320 | from_sitting_unspecified | 65 | 1 | 36.804 | 37.802 | 51.434 | 0.0 |
| 480 | from_sitting_unspecified | 65 | 1 | 59.303 | 58.553 | 80.806 | 0.0 |
| 640 | from_sitting_unspecified | 65 | 1 | 85.808 | 83.215 | 114.625 | 0.0 |
| 320 | other/unknown | 19 | 1 | 36.178 | 34.97 | 53.215 | 0.0 |
| 480 | other/unknown | 19 | 1 | 73.52 | 68.694 | 93.762 | 0.0 |
| 640 | other/unknown | 19 | 1 | 89.029 | 86.768 | 107.137 | 0.0 |
| 320 | overall | 716 | 13 | 40.534 | 41.043 | 58.551 | 0.0 |
| 480 | overall | 716 | 13 | 65.979 | 64.552 | 90.504 | 0.0 |
| 640 | overall | 716 | 13 | 93.914 | 91.671 | 123.414 | 0.041 |
| 320 | standing_backward | 34 | 1 | 43.298 | 42.459 | 58.428 | 0.0 |
| 480 | standing_backward | 34 | 1 | 68.431 | 65.525 | 82.793 | 0.0 |
| 640 | standing_backward | 34 | 1 | 99.037 | 96.887 | 124.921 | 0.059 |
| 320 | standing_forward | 51 | 1 | 32.442 | 29.308 | 49.077 | 0.0 |
| 480 | standing_forward | 51 | 1 | 54.384 | 52.393 | 71.787 | 0.0 |
| 640 | standing_forward | 51 | 1 | 93.304 | 90.852 | 116.795 | 0.0 |
| 320 | standing_sideways | 159 | 2 | 36.873 | 37.766 | 52.74 | 0.0 |
| 480 | standing_sideways | 159 | 2 | 66.336 | 64.376 | 90.62 | 0.0 |
| 640 | standing_sideways | 159 | 2 | 95.808 | 94.994 | 121.468 | 0.044 |

## Empty-frame diagnostic

| size | boxes | n | per1000 | lo | hi |
|---|---|---|---|---|---|
| 320.0 | 0.0 | 12.0 | 0.0 | 0.0 | 307.407 |
| 480.0 | 3.0 | 12.0 | 250.0 | 51.556 | 730.606 |
| 640.0 | 5.0 | 12.0 | 416.667 | 135.291 | 972.361 |

Count raw post-NMS person boxes at ≥0.10 before tracking. Rate and exact Poisson limits per 1,000 frames. Only 12 manually screened boundary frames from three clips in one GMDCSA-24 room. Zero-based 8 Hz samples 0–6 of FALL_66, 0–1 of FALL_78 and 0–2 of ADL4_17. Correlated frames mean even these limits can be optimistic. No synthetic backgrounds. [Boundary review](boundary.jpg).

## Operating points, no choice applied

Sweep the two highest reference recalls, breaking ties with fewer affected ADLs then smaller size. Fall score 0.10–0.95 by 0.05, 1–3 consecutive windows, confirmation off or 2/3/5 s. For confirmation, the first following fallen score ≥0.50 must arrive within 1 s and stay ≥0.50 for the full duration on the same segment. No backdating. Incomplete clips and alerts outside the match interval can reduce recall. The original reference lacked a fallen score, so a separate 150-tree binary state forest uses fallen vs all other usable nonignored labels with balanced class, subject and clip weights, fitted only on each training fold.

| size | illustration | threshold | consecutive | confirmation | hits | alarm_clips | sit_down | median | cost_pp |
|---|---|---|---|---|---|---|---|---|---|
| 480 | reference | 0.5 | 2 | 0 | 93 | 18 | 4 | 1.132 | 0.0 |
| 480 | highest recall under sit limit | 0.7 | 1 | 0 | 88 | 10 | 1 | 1.07 | 4.762 |
| 480 | lowest alarm count at ≥70% recall | 0.8 | 1 | 0 | 77 | 5 | 1 | 1.17 | 15.238 |
| 480 | highest recall with confirmation | 0.6 | 3 | 2 | 17 | 0 | 0 | 3.936 | 72.381 |
| 640 | reference | 0.5 | 2 | 0 | 95 | 13 | 3 | 1.08 | 0.0 |
| 640 | highest recall under sit limit | 0.65 | 2 | 0 | 84 | 6 | 1 | 1.138 | 10.476 |
| 640 | lowest alarm count at ≥70% recall | 0.7 | 3 | 0 | 77 | 4 | 1 | 1.368 | 17.143 |
| 640 | highest recall with confirmation | 0.4 | 3 | 2 | 17 | 0 | 0 | 4.18 | 74.286 |

### Observed sitting-down limit

At most 1/29 meets the strict under-5% sample criterion. Even 0/29 has an exact two-sided 95% upper limit of 11.9%. For 1/29 the upper limit is 17.8%. No setting demonstrates a population rate below 5%. The table shows a maximum-recall example per duration, with fewer affected ADLs then shorter median delay breaking ties. Cost in percentage points is relative to the same-size reference. Negative cost means an increase. Testing many policies on the same people creates selection optimism.

| size | hold | passing | tried | threshold | windows | sit_clips | hits | cost_pp | median_s |
|---|---|---|---|---|---|---|---|---|---|
| 480 | 0 | 19 | 54 | 0.7 | 1 | 1 | 88 | 4.762 | 1.07 |
| 480 | 2 | 54 | 54 | 0.6 | 3 | 0 | 17 | 72.381 | 3.936 |
| 480 | 3 | 54 | 54 | 0.85 | 1 | 0 | 4 | 84.762 | 4.943 |
| 480 | 5 | 54 | 54 | 0.1 | 1 | 0 | 0 | 88.571 | — |
| 640 | 0 | 18 | 54 | 0.65 | 2 | 1 | 84 | 10.476 | 1.138 |
| 640 | 2 | 54 | 54 | 0.4 | 3 | 0 | 17 | 74.286 | 4.18 |
| 640 | 3 | 54 | 54 | 0.6 | 1 | 0 | 4 | 86.667 | 4.713 |
| 640 | 5 | 54 | 54 | 0.1 | 1 | 0 | 0 | 90.476 | — |

[Every setting](sweep.csv) · [All passing settings](under5.csv) · [Alarms by activity for each setting](sweep_types.csv) · [Toyota proposal](TOYOTA_PROPOSAL.md) · [Unchanged fine-tuning proposal](../fall_reference/REPORT.md)

## Reproduction

Run poses.py, study.py, sweep.py and report.py serially. inventory.py reads Toyota headers for the proposal. review.py and empty_check.py produced contact sheets. The reference requirements and original media are needed. Training uses 150 trees, minimum leaf 2 and seed 42. Leave one subject out, 8 Hz, 2 s trailing windows, ignore ±0.5 s around onset for training only, existing fall-type weights, box fallback and masks. No labels enter inference. No forest is persisted. [File inventory](files.txt).
