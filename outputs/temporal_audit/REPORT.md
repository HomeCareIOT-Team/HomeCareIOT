# Temporal forest evaluation

**Decision** — keep v4 as the existing default and restrict this model to experiments. Neither version is reliable enough for unattended safety monitoring.

## What was measured

The audit reproduced all ten original misses, including the count and maximum of scored windows for each clip. See [visual review and per-clip diagnosis](MISSES.md). Most losses involved missing or fragmented pose tracks, a score below threshold, or insufficient time for confirmation. A single cause cannot be assigned to the user's live miss without footage or a trace of the incident.

All 160 merged GMDCSA24 clips matched unique subject-source files by SHA-256. Four outer folds held out one person at a time. The inner folds selected a cutoff using only the three training subjects, prioritizing precision at 90% recall or F2 if that goal was unreachable. Each video had equal total training weight among its eligible windows, with balanced class weights. No frames from the held-out person entered fitting or cutoff selection. Previous development used some of these same videos. A new participant cohort would give stronger evidence.

NCNN pose inference used 320 input size and the same sampling procedure as the v4 holdout, targeting 2.7 FPS. Rounding up to a source frame makes the effective rate slightly lower. A trailing two-second window holds about five or six observations at this speed. Features use elapsed time, including hip and head speeds, torso and box geometry changes, posture transition time and tracking gaps. Training used clip labels for motion candidates. These weak labels may include unrelated motion. Missing head observations are represented by a visibility feature and a zero speed when no pairs are visible.

The alert policy uses two motion-positive votes among three recent scores, a corroborating temporal trigger with a qualifying score, or a rapid descent followed by at least two seconds of low, stable posture within five seconds. Stability uses hip position and torso angle as proxies. A post-drop stillness signal occurred in 15 fall clips and zero normal clips. That count includes overlap with other triggers.

## Results

| Held-out person | Fall clips alerted | Normal clips alerted |
|---|---:|---:|
| 1 | 14/16 | 8/16 |
| 2 | 18/25 | 13/23 |
| 3 | 9/21 | 10/22 |
| 4 | 10/17 | 4/20 |
| Total | 51/79 | 35/81 |

Clip recall was 64.6%, with an approximate 95% Wilson interval of 53.6–74.2%. This interval treats clips as independent and understates uncertainty from clustering within only four people. Precision was 59.3%. Three clips had no scored windows. The same input tracks produced 32 fall-clip alerts and 11 normal-clip alerts with the temporal rule alone. The historical 40-clip v4 result used a different split and cannot quantify improvement over v4 here.

There were 37 false events in 747 seconds of short normal clips. Resets between clips and the small duration prevent a credible estimate of continuous false alarms per hour. The 10 visually reviewed misses had approximate onsets. Four had alerts after those estimates (31, 34, 48 and 51), with delays of 1.25–3.13 seconds. Clip 34 also had an earlier alert. Clip 53 triggered slightly before the estimate, within sampling uncertainty. Other fall clips lack event timing. Any-alert accuracy can count early false positives as hits.

The [development sweep](precision_recall.png) combines out-of-fold scores with one shared threshold. At 0.50 it caught 47/79 falls and flagged 20/81 normal clips. At 0.30 it caught 56/79 and flagged 38/81. The maximum was 70.9% recall. These are exploratory choices on pooled results. The main table uses separate inner-fold cutoffs. The exported all-subject experiment uses 0.30. NumPy inference matched the trained forest on 2,812 feature rows to within 1e-12.

## Next evidence needed

Prioritize independently timed fall intervals and additional people and camera angles, including seated collapses and hard negatives. Compare pose coverage at different resolutions before using augmentation. Horizontal mirroring leaves most current features unchanged. No additional external datasets, room recordings or Pi hardware measurements were included. Use the separate benchmark and event evaluator described in the root TEMPORAL_TEST.md. Do not deliberately fall to test the camera.
