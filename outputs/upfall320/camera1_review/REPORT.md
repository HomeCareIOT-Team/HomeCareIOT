# Camera 1 | Spatial filter audit

UP-Fall Subject 1, Activity 1, Trial 1 only. The replay used YOLO11n-Pose NCNN 320 at 8 Hz on 80 original and 80 multiplied frames. The region was bypassed in memory while retaining the normal confidence (0.20), NMS IoU (0.55), continuity, gap and pose rules. All original outcomes and usability flags matched the saved run. No code or configuration was changed.

## What was selected in the 39 lying frames

|Brightness|Region|Real selected boxes|Usable poses of anyone|Usable participant poses|Bystander selected|
|---|---|---:|---:|---:|---:|
|1.0|on|37|34|34|0|
|1.0|off|39|36|25|11|
|0.7|on|9|9|9|0|
|0.7|off|23|23|5|18|

The participant in a white shirt lies partly outside the bottom of the image. The person in dark clothing moves behind the glass near the elevator. [Adjacent images](context.jpg) clarify the occlusion at PNG 150. Labels come from reviewing the images and the motion sequence. With the region off, the selected box switches to the passerby at sample 68 in normal light. At 0.7 it switches at 55, then selects the passerby whenever it returns a box. The continuity rule can keep the wrong subject.

## All detections in the fully rejected frames

Every fully rejected frame has exactly one returned detection. The lying interval is [4.994, 9.874) seconds. Samples and source PNG indices start at zero. Positions are top-left x,y and sizes are width × height in 640 × 480 source pixels. KP is the mean of all 17 keypoint confidences. Distance is Euclidean center separation in pixels from the immediately preceding sampled frame’s selected real box in each replay. A dash means no real previous selection. No interpolated boxes or earlier observations were substituted.


### 0.7 lying

[Open numbered contact sheet](rejected_0.7.jpg)

|Sample|PNG|Seconds|#|x, y|w x h|Box|KP|Distance off|Distance on|Visual label|
|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|
|62|150|7.738716|1|516.49, 168.74|38.63 x 60.78|0.3428147|0.43335|-|386.62|bystander|
|64|155|7.981364|1|490.92, 147.46|44.95 x 80.23|0.3403488|0.5752|-|-|bystander|
|65|157|8.104694|1|486.39, 150.35|39.77 x 78.76|0.4781371|0.55264|7.43|-|bystander|
|66|160|8.23763|1|466.99, 147.72|32.47 x 82.46|0.5133358|0.46815|23.07|-|bystander|
|67|163|8.379014|1|454.52, 148.13|36.76 x 82.15|0.5836076|0.53757|10.33|-|bystander|
|68|166|8.519923|1|433.72, 147.85|48.34 x 85.78|0.6128327|0.52482|15.09|-|bystander|
|69|168|8.614676|1|417.85, 150.48|58.68 x 82.96|0.6890712|0.55484|10.77|-|bystander|
|70|171|8.754668|1|409.32, 150.97|58.89 x 82.84|0.6312149|0.49681|8.43|-|bystander|
|71|173|8.858947|1|417.14, 150.48|44.73 x 84.5|0.6332108|0.50419|0.81|-|bystander|
|72|176|9.005339|1|411.51, 150.31|44.19 x 87.22|0.6179672|0.52664|6.02|-|bystander|
|73|179|9.151229|1|408.25, 147.81|44.39 x 91.11|0.5410888|0.56479|3.21|-|bystander|
|74|181|9.238461|1|405.84, 149.18|45.2 x 90.15|0.6113012|0.52595|2.19|-|bystander|
|75|184|9.379337|1|400.23, 150.38|47.11 x 89.76|0.6613936|0.65209|4.75|-|bystander|
|76|186|9.504672|1|393.64, 149.01|51.94 x 90.24|0.6709974|0.58098|4.33|-|bystander|
|77|189|9.644546|1|392.01, 148.26|52.93 x 91.21|0.730601|0.55818|1.16|-|bystander|
|78|191|9.746319|1|391.06, 148.34|54.26 x 91.31|0.6976114|0.63542|0.32|-|bystander|

### 1.0 lying

[Open numbered contact sheet](rejected_1.0.jpg)

|Sample|PNG|Seconds|#|x, y|w x h|Box|KP|Distance off|Distance on|Visual label|
|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|
|68|166|8.519923|1|432.87, 148.05|49.21 x 85.84|0.5823214|0.53106|313.65|313.65|bystander|
|70|171|8.754668|1|408.63, 150.88|59.72 x 83.1|0.607309|0.48758|8.71|317.55|bystander|

### 0.7 just after the interval

[Open numbered contact sheet](outside_0.7.jpg)

|Sample|PNG|Seconds|#|x, y|w x h|Box|KP|Distance off|Distance on|Visual label|
|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|
|79|194|9.880677|1|389.29, 147.73|56.14 x 91.81|0.7135847|0.60186|0.9|-|bystander|

### 0.7 low-score participant proposals

[Open numbered contact sheet](proposals.jpg)

No box cleared 0.20 in these 14 frames. On a detached copy of the raw predictions, I inspected candidates down to 0.001 with the same 0.55 IoU suppression. The table shows a visually verified proposal covering the participant in each frame. Number is the score rank. These proposals never entered the replay.

|Sample|PNG|Seconds|#|x, y|w x h|Box|KP|Distance off|Distance on|Visual label|
|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---|
|41|100|5.148442|1|56.4, 361.0|364.43 x 116.45|0.1954371|0.63286|5.08|5.08|participant|
|42|101|5.235174|1|49.54, 366.52|370.6 x 110.53|0.1826105|0.61577|-|-|participant|
|46|111|5.754094|2|38.09, 360.6|378.7 x 117.85|0.1117436|0.42506|18.54|18.54|participant|
|47|113|5.872411|3|71.31, 359.23|345.84 x 118.57|0.0754458|0.38893|-|-|participant|
|49|118|6.130112|1|48.6, 361.37|365.67 x 116.6|0.1846219|0.42351|10.03|10.03|participant|
|50|121|6.269488|1|62.78, 360.54|352.28 x 117.69|0.1485806|0.40805|-|-|participant|
|51|123|6.363747|1|63.05, 356.13|351.41 x 121.56|0.1607342|0.41243|-|-|participant|
|52|126|6.520172|1|61.88, 363.65|353.3 x 113.64|0.1644978|0.39812|-|-|participant|
|53|128|6.615426|1|45.54, 358.3|370.67 x 119.41|0.1601576|0.37318|-|-|participant|
|54|130|6.746777|1|78.12, 363.95|336.55 x 113.88|0.1525356|0.39026|-|-|participant|
|58|140|7.240762|1|43.82, 372.49|373.84 x 106.05|0.1759662|0.45949|-|1.85|participant|
|59|143|7.38828|1|41.77, 366.94|374.63 x 111.47|0.1459443|0.45047|-|-|participant|
|60|145|7.488548|1|59.8, 369.5|356.91 x 109.1|0.1566605|0.45432|-|-|participant|
|63|153|7.879593|1|72.25, 371.74|344.02 x 107.53|0.1580242|0.44764|369.11|-|participant|

## Additional boxes in frames where a participant box also survived

At normal brightness 17 other frames (16 lying and one after) had both people. At 0.7 two other frames had both people. In each, the region excluded the bystander and kept the participant. [Normal-light images](mixed.jpg) and [dark images](early.jpg). See [reviewed detections](reviewed.csv) for every box and its label. The 16 and two fully rejected lying frames above exclude these mixed cases.

The 18 fully rejected lying detections comprise 18 bystander observations, zero participants and zero ambiguous boxes. They are repeated views, not distinct people. The single additional rejection after the interval was also a bystander. No conclusion about other subjects or Pi footage follows from this trial.
