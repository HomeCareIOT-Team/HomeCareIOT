# Definition-aware GMDCSA24 review

This revision supersedes the previous interval holds. The original inventory is retained for audit. No training or deployed code changes were made. The 69 previous holds become 60 definition-only releases, six start-disagreement holds and three missing/unmatched holds. Together with ten previously clear clips, 70 of 79 clips are now interval-clear. Unknown-type clips remain positives but excluded from per-type balancing and performance reporting.

## Interval convention

Paired intervals are matched in time order only when counts agree. OmniFall label 1 is fall and label 2 is fallen. The immediately adjoining fallen interval is linked with a 0.001-second tolerance for source rounding (observed discrepancies below 0.0005 s). Its end is also the combined fall-plus-fallen end. If no adjoining fallen interval exists, combined end is fall end and fallen end stays blank. Local end comparisons never overwrite OmniFall times.

The previous 66 was the number of clips with either a start or end discrepancy. There were 65 comparable end discrepancies, all 65 now resolved. Subject 1/Fall/04 was a start-only discrepancy. Across all 76 comparable clips, mapped end offsets (OmniFall minus local) have mean +0.432 s, population SD 0.319 s, median +0.470 s, IQR +0.220 to +0.645 s and range -0.938 to +0.984 s. Zero exceed one second.

## Start disagreements

|Clip|Local start|OmniFall start|Offset|Plot|
|---|---:|---:|---:|---|
|Subject_1/Fall/01|3.4|2.28|-1.12|[Plot](FALL_01.png)|
|Subject_1/Fall/03|2.5|0.8|-1.7|[Plot](FALL_03.png)|
|Subject_1/Fall/04|2.3|0.72|-1.58|[Plot](FALL_04.png)|
|Subject_1/Fall/15|1.8|0.26|-1.54|[Plot](FALL_15.png)|
|Subject_1/Fall/16|2.8|1.52|-1.28|[Plot](FALL_16.png)|
|Subject_2/Fall/15|7.7|6.14|-1.56|[Plot](FALL_31.png)|

There are six start-disagreement clips, so all six are plotted. A distinct random sample of ten is impossible. Plots use the saved pipeline pose traces in outputs/temporal_audit, sampled at approximately 2.7 Hz, with the current pose_sample geometry function. The original extraction requested 320 from the old NCNN export subsequently found to force 512. These are historical traces, not a new 320 or 8 Hz inference run. When multiple usable detections exist, the largest area times confidence is plotted. Missing observations remain gaps. The plotted y coordinate increases downward. Tracks and exact values are saved in plot_pose_values.csv. Pose signals support review but cannot independently establish the correct annotation boundaries.

## Revised coverage

|Type|Clips|Subjects|Interval-clear clips|Interval-clear subjects|Status|
|---|---:|---:|---:|---:|---|
|standing_forward|16|4|16|4|coverage_only_not_validated|
|standing_backward|18|3|18|3|untested|
|standing_sideways|13|4|13|4|coverage_only_not_validated|
|from_sitting_chair|7|2|2|2|untested|
|from_bed|12|3|10|2|untested|
|from_elevated_standing|1|1|1|1|untested|
|other/unknown|12|3|10|3|excluded_unknown|

## Missing or unmatched

- Subject 2/Fall/03 has no OmniFall fall or fallen interval despite the local whole-clip fall interval.
- Subject 2/Fall/10 has two local fall segments and one OmniFall fall segment. This remains held without assuming the events are equivalent.
- Subject 4/Fall/15 has an OmniFall event but lacks local fall bounds.

Use definition_review/clips.csv and counts.csv as the revised inventory. training_status marks all released rows INTERVAL_CLEAR_NOT_TRAINED_WAITING_FOR_DATASETS. The nine remaining clips retain HOLD_INTERVAL_REVIEW. Training waits for additional CAUCAFall and UP-Fall data.
