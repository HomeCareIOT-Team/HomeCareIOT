# Brightness and pose coverage

**One subject, one trial.** UP-Fall Subject 1, Activity 1, Trial 1. The cameras share the same action and differ in view, background and spatial filters. Results cannot establish general camera quality, fall alert accuracy or the response of a real Pi. Confirm on other activities and real Pi clips.

![Usable poses by brightness and correction](sweep.png)

## Lying phase

Each cell shows usable poses out of 39 followed by the rate. For corrected results, + and − count recovered and lost frames compared with the uncorrected version of that same input. The normal 1.0 control is shared.

|Camera|Input|Level|Uncorrected|Gamma lift|CLAHE|
|---|---|---:|---:|---:|---:|
|1|Normal|1.0|34 (87.2%)|35 (89.7%) +3 −2|29 (74.4%) +2 −7|
|1|Multiply|0.9|30 (76.9%)|31 (79.5%) +3 −2|27 (69.2%) +2 −5|
|1|Multiply|0.8|22 (56.4%)|16 (41.0%) +1 −7|34 (87.2%) +13 −1|
|1|Multiply|0.7|9 (23.1%)|6 (15.4%) +1 −4|28 (71.8%) +19 −0|
|1|Multiply|0.5|2 (5.1%)|0 (0.0%) +0 −2|16 (41.0%) +14 −0|
|1|Gamma + noise|0.9|35 (89.7%)|34 (87.2%) +2 −3|33 (84.6%) +2 −4|
|1|Gamma + noise|0.8|32 (82.1%)|32 (82.1%) +1 −1|27 (69.2%) +3 −8|
|1|Gamma + noise|0.7|24 (61.5%)|27 (69.2%) +7 −4|18 (46.2%) +3 −9|
|1|Gamma + noise|0.5|0 (0.0%)|2 (5.1%) +2 −0|0 (0.0%) +0 −0|
|2|Normal|1.0|39 (100.0%)|35 (89.7%) +0 −4|39 (100.0%) +0 −0|
|2|Multiply|0.9|39 (100.0%)|38 (97.4%) +0 −1|39 (100.0%) +0 −0|
|2|Multiply|0.8|39 (100.0%)|39 (100.0%) +0 −0|39 (100.0%) +0 −0|
|2|Multiply|0.7|38 (97.4%)|38 (97.4%) +1 −1|39 (100.0%) +1 −0|
|2|Multiply|0.5|38 (97.4%)|38 (97.4%) +1 −1|39 (100.0%) +1 −0|
|2|Gamma + noise|0.9|39 (100.0%)|38 (97.4%) +0 −1|37 (94.9%) +0 −2|
|2|Gamma + noise|0.8|39 (100.0%)|38 (97.4%) +0 −1|35 (89.7%) +0 −4|
|2|Gamma + noise|0.7|39 (100.0%)|39 (100.0%) +0 −0|36 (92.3%) +0 −3|
|2|Gamma + noise|0.5|39 (100.0%)|39 (100.0%) +0 −0|38 (97.4%) +0 −1|

## Camera 1 confidence checks

The threshold changes apply to the four required torso keypoints and the five-joint count together. The person threshold stays at 0.20. Missing selected boxes have no keypoint confidences. A lower threshold cannot recover them.

|Input|Level|No selected box|Box failed pose check|0.25|0.20|0.15|0.10|0.05|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Normal|1.0|2|3|87.2%|94.9%|94.9%|94.9%|94.9%|
|Multiply|0.9|8|1|76.9%|79.5%|79.5%|79.5%|79.5%|
|Multiply|0.8|15|2|56.4%|61.5%|61.5%|61.5%|61.5%|
|Multiply|0.7|30|0|23.1%|23.1%|23.1%|23.1%|23.1%|
|Multiply|0.5|36|1|5.1%|7.7%|7.7%|7.7%|7.7%|
|Gamma + noise|0.9|2|2|89.7%|92.3%|94.9%|94.9%|94.9%|
|Gamma + noise|0.8|3|4|82.1%|89.7%|92.3%|92.3%|92.3%|
|Gamma + noise|0.7|11|4|61.5%|69.2%|71.8%|71.8%|71.8%|
|Gamma + noise|0.5|38|1|0.0%|0.0%|2.6%|2.6%|2.6%|

### Camera 1 frames lost relative to normal

These counts include only frames that had a usable pose under normal light and failed after dimming. Region means at least one box was returned, but none passed the trial-specific spatial filter. These boxes could belong to bystanders.

|Input|Level|No person box|Region|Continuity|Pose check|Total lost|Newly usable|
|---|---:|---:|---:|---:|---:|---:|---:|
|Multiply|0.9|1|5|0|0|6|2|
|Multiply|0.8|2|10|0|1|13|1|
|Multiply|0.7|11|14|0|0|25|0|
|Multiply|0.5|15|16|0|1|32|0|
|Gamma + noise|0.9|0|0|0|1|1|2|
|Gamma + noise|0.8|0|1|0|1|2|0|
|Gamma + noise|0.7|2|7|0|1|10|0|
|Gamma + noise|0.5|16|17|0|1|34|0|

### Every failed Camera 1 lying pose with a selected box, before correction

Frames absent from this table either passed or lacked a selected box. See [per-frame data](frames.csv) for box filtering, all shoulder and hip scores and the individual threshold checks.

|Input|Level|Second|L shoulder|R shoulder|L hip|R hip|
|---|---:|---:|---:|---:|---:|---:|
|Normal|1.0|6.269|0.221|0.347|0.601|0.666|
|Normal|1.0|6.615|0.417|0.242|0.762|0.653|
|Normal|1.0|6.747|0.465|0.222|0.756|0.620|
|Multiply|0.9|6.747|0.423|0.211|0.745|0.617|
|Multiply|0.8|6.615|0.355|0.219|0.717|0.616|
|Multiply|0.8|7.147|0.249|0.634|0.702|0.848|
|Multiply|0.5|5.235|0.750|0.826|0.246|0.296|
|Gamma + noise|0.9|6.130|0.168|0.348|0.597|0.694|
|Gamma + noise|0.9|6.747|0.448|0.222|0.737|0.605|
|Gamma + noise|0.8|6.130|0.168|0.384|0.593|0.710|
|Gamma + noise|0.8|6.269|0.338|0.228|0.700|0.614|
|Gamma + noise|0.8|6.615|0.396|0.248|0.709|0.610|
|Gamma + noise|0.8|6.747|0.431|0.233|0.714|0.596|
|Gamma + noise|0.7|6.130|0.184|0.390|0.574|0.686|
|Gamma + noise|0.7|6.269|0.330|0.204|0.648|0.558|
|Gamma + noise|0.7|6.615|0.396|0.213|0.653|0.553|
|Gamma + noise|0.7|6.747|0.428|0.227|0.680|0.572|
|Gamma + noise|0.5|5.235|0.851|0.773|0.226|0.187|

## Normal light control

|Camera|Preprocessing|Boxes / 80|Pose detected / 80|Usable / 80|Lying boxes / 39|Lying usable / 39|
|---|---|---:|---:|---:|---:|---:|
|1|none|76|76|73|37|34|
|1|gamma|76|76|74|37|35|
|1|clahe|71|71|68|32|29|
|2|none|80|80|80|39|39|
|2|gamma|80|80|76|39|35|
|2|clahe|80|80|80|39|39|

## Protocol

NCNN YOLO11n-Pose 320 square, 8 Hz nearest PNG timestamps. Lying interval [4.994, 9.874) seconds from the first frame. Each run processes all 80 sampled frames before scoring. Pilot regions, confidence and spatial selection match the original audit. Interpolation never counts as detection. A detected pose has a selected box with one or more joints at 0.25. A usable pose requires both shoulders, both hips and at least five joints at the chosen confidence plus torso length ≥3 pixels.

For normalized pixel x and brightness b, multiply uses bx with the original 8-bit truncation. The synthetic gain test uses x raised to 1 + log(b)/log(0.5), so mid-gray matches bx before noise. Independent Gaussian noise has SD 20(1−b) in 8-bit units. The seed is 42 plus the source frame index. No added noise at 1.0. This is a proxy, without camera-specific calibration.

Corrections use a fixed power of 0.65 on each normalized channel or CLAHE on Lab lightness with clip limit 2.0 and an 8 by 8 tile grid. Both apply before inference, including the normal control. Single noise realization, no tuning or retraining. [Complete metrics](summary.csv).
