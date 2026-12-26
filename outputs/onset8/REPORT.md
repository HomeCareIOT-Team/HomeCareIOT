# Fresh 8 FPS motion-onset audit

**Read-only analysis.** No training, label replacement, deployment edits or threshold changes. The nine existing held clips stay excluded from training and testing. Six of them were processed solely for annotation review. Outputs cover all 70 interval-clear clips plus those six review clips.

## Extraction and onset definition

Each original merged MP4 was SHA-256 checked against the inventory and decoded afresh. Sampling chooses the first frame at or after each 0.125-second target, using OpenCV source presentation timestamps relative to the first frame. No old traces were used. The verified NCNN 320 export runs with the adaptive live tracker and unchanged pose_sample checks. Each clip starts with new tracking state. The first selected person becomes the fixed target; identity changes cannot silently replace that person. Raw normalized hip y, torso angle, box height, sample times, source indices and track IDs are in the per-clip NPZ files.

The baseline is the first 0.625 s of each clip, without consulting labels. It needs at least five usable poses spanning at least 0.49 s with one identity. Median hip y, angle and box height define the reference. If baseline angle range exceeds 10 degrees or hip range exceeds 5% of baseline box height, onset is unresolved. This is an initial-baseline proxy; it cannot guarantee the clip begins before the fall. In particular, Subject 1/Fall/15 has OmniFall onset 0.26 s inside that baseline, making its label comparison less dependable.

After the baseline, the first sample whose absolute angle change is at least 15 degrees OR absolute hip-y change is at least 10% of baseline box height is a candidate. All samples through at least 0.5 s later must remain usable, on the same track, and outside at least one margin. A missing pose breaks the candidate and is never interpolated. A sample gap above 0.20 s also rejects it. The output onset is the first candidate timestamp; confirmed_at records when persistence was established. Actual sampling quantization and the fixed margins affect the estimate.

## Overall interpretation

Of 70 interval-clear clips, 45 yielded an estimate. Seventeen had moving baselines, five had insufficient baselines and three had no sustained valid deviation. All 70 have fresh extracted data and an explicit status; missing onsets do not enter statistics. Overall mean offset is +0.136 s, population SD 0.876 s and median +0.264 s. Thirty-seven of 45 estimates are later than OmniFall and eight are earlier.

Positive offsets mean OmniFall labels begin earlier than this sustained pose-change rule. The median lag is about 0.26 s among estimable clips. This does not establish that OmniFall is systematically mislabelled or justify shifting its starts. The rule detects ordinary posture changes as well as falls, and it omits 25 clips non-randomly. For example Subject 2/Fall/11 has a first sustained deviation at 1.072 s versus OmniFall 5.260 s. Subject 2/Fall/15 changes torso angle before both labels. These early motions cannot automatically be called the fall onset. No outliers were removed.

![Histograms](histograms.png)

|Type|Estimates / clear clips|Represented subjects|Mean offset s|SD s|
|---|---:|---:|---:|---:|
|overall|45 / 70|4|+0.136|0.876|
|from_sitting_chair|2 / 2|2|+0.202|0.162|
|standing_sideways|9 / 13|4|+0.048|0.664|
|other/unknown|5 / 10|3|-0.545|1.851|
|standing_forward|11 / 16|4|+0.230|0.764|
|standing_backward|11 / 18|3|+0.276|0.453|
|from_bed|6 / 10|2|+0.369|0.532|
|from_elevated_standing|1 / 1|1|+0.236|N/A (one estimate)|

Unknown types are displayed only as an audit bucket, not a per-type training or performance category. SD uses divisor N. Four subjects support the entire analysis; this is descriptive, not an independent-subject significance test.

## Six held start disagreements

|Clip|Pose onset|Local start|OmniFall start|Closer source|Plot|
|---|---:|---:|---:|---|---|
|Subject_1/Fall/01|1.904|3.4|2.28|OmniFall|[plot](FALL_01.png)|
|Subject_1/Fall/03|1.904|2.5|0.8|local|[plot](FALL_03.png)|
|Subject_1/Fall/04|1.904|2.3|0.72|local|[plot](FALL_04.png)|
|Subject_1/Fall/15|1.280|1.8|0.26|local|[plot](FALL_15.png)|
|Subject_1/Fall/16|1.888|2.8|1.52|OmniFall|[plot](FALL_16.png)|
|Subject_2/Fall/15|4.528|7.7|6.14|OmniFall|[plot](FALL_31.png)|

Closer is numerical distance to the pose proxy, not a verdict on label correctness. None of these six holds was released. The plots show fresh poses, baseline, local falling, OmniFall fall/fallen and derived onset.

## Nine holds

|Clip|Subject|Type|Reason|
|---|---:|---|---|
|Subject_1/Fall/01|1|from_sitting_chair|Local and OmniFall starts differ by more than 1 s|
|Subject_1/Fall/03|1|from_sitting_chair|Local and OmniFall starts differ by more than 1 s|
|Subject_1/Fall/04|1|from_sitting_chair|Local and OmniFall starts differ by more than 1 s|
|Subject_1/Fall/15|1|from_sitting_chair|Local and OmniFall starts differ by more than 1 s|
|Subject_1/Fall/16|1|from_sitting_chair|Local and OmniFall starts differ by more than 1 s|
|Subject_2/Fall/03|2|other/unknown|OmniFall contains no fall/fallen interval despite the local fall label; start posture also unspecified|
|Subject_2/Fall/10|2|other/unknown|Two local fall intervals versus one OmniFall event; conflicting direction order|
|Subject_2/Fall/15|2|from_bed|Local and OmniFall starts differ by more than 1 s|
|Subject_4/Fall/15|4|from_bed|Local fall interval absent|

## Proposed future training-label rule — not applied

1. Continue excluding all nine held clips from training and testing. Split the remaining data by dataset-qualified subject and keep all views of a trial together before constructing windows.
2. Retain OmniFall intervals. For each fall start s, define a provisional ignore band [s−1,s+1]. A training window whose feature-support interval intersects the band receives no label and zero weight. Apply this to the full input window, not just its endpoint, so onset uncertainty cannot leak into assigned labels.
3. Use positive windows wholly inside the core of a verified fall/fallen episode, after s+1 and with a provisional 0.25 s margin before the episode end. Preserve fall and fallen subtype flags and limit static fallen windows so long lying phases do not dominate. Ordinary intentional lying remains a hard negative. This labeling alone does not validate temporal alert behavior.
4. If a short episode has no eligible full window, skip it for window supervision and record why. Do not squeeze windows, duplicate clips or force an uncertain label to fill quotas. The current four-second feature window may exclude many short falls; quantify that coverage before adoption.
5. Negative training windows must lie wholly inside verified non-fall intervals, outside event uncertainty bands, retaining sitting, bending, intentional lying, kneeling and object pickup. Unknown-type positives remain positives after timing clearance, without per-type balancing.
6. Keep validation and test event intervals natural and unchanged. Evaluate the fixed deployed threshold and event matching against OmniFall, including difficult boundary cases. Any future choice of band or margins must use training-only analysis, not a held-out test.

Wait for CAUCAFall and additional UP-Fall data before training. An onset proxy and an ignore band cannot replace visual review or recover missing perception.
