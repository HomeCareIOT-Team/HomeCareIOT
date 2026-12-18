# Rolling forest validation

## Dataset 1 video holdout replay

The saved holdout-only forest was exported to NumPy and replayed with the live
pipeline at 320 inference size and approximately 2.7 sampled frames per second.
The fixed score threshold was 0.5, with motion evidence and two consecutive
positive windows required. No threshold search was performed in this run.

| Result | Clips |
|---|---:|
| Fall clips alerted | 10 / 20 |
| Fall clips missed | 10 / 20 |
| Normal clips alerted | 0 / 20 |
| Normal clips without an alert | 20 / 20 |

Recall was 50% and clip accuracy was 75%. One clip had no scored windows.
The 0 false alerts in this small set cannot establish a real-world false-alert
rate. Clip labels do not give fall onset times, so detection delay relative to
the actual fall was not measured. The replay uses the holdout forest; the Pi
package contains the full-data deployment forest. The saved holdout has been
used in earlier project experiments, limiting its independence.

The portable export was compared with scikit-learn on 360 rows for each forest.
Maximum probability differences were below 1e-12. Seventeen automated tests
passed. These checks do not verify Pi runtime, camera placement or performance.

## Remaining work

The present detector misses too many falls for safety monitoring. Collect
consented, representative Pi recordings with independently annotated fall
intervals and normal activities, including sitting, lying down and occlusion.
Train and calibrate on window-level features using subject-separated splits.
Evaluate on untouched subjects and measure event recall, false alerts per hour,
coverage and time to alert. Use prerecorded or safely collected footage.

Reproduce the replay with `python evaluate_live_forest.py`. Detailed results
are written to `fall_detection_output/rolling_forest_holdout.csv` and `.json`.
