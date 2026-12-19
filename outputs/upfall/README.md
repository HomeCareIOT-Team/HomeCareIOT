# UP-Fall trial check

Subject 1, activity 1, trial 1. Windows CPU replay using the original project YOLO11n-Pose PyTorch weights, square 320 and 416 inputs, separate ByteTrack instances, confidence 0.20 and IoU 0.55. The Pi NCNN export declares 512, so this run tests the requested image sizes on the original weights. It does not measure Pi speed or fall-alert accuracy.

## Timing

The two sets of 195 timestamps matched exactly. The first PNG was 2018-07-04T12_04_17.738369.png and the last was 2018-07-04T12_04_27.619046.png. There were 194 intervals over 9.880677 seconds, or 19.6343 FPS. The minimum, median, 95th percentile and maximum intervals were 36.100, 47.628, 78.460 and 113.804 ms. Only two exceeded 100 ms, at 1.202715–1.316519 and 2.783080–2.884351 seconds. Gaps alone do not establish dropped frames.

The 8 Hz grid starts at zero and ends at 9.875 s. Each of the 80 samples uses the nearest distinct source timestamp (maximum offset 47.285 ms). Measurements use the actual source time. No PNG files were extracted.

[OmniFall UP-Fall annotations](https://huggingface.co/datasets/simplexsigil2/omnifall/blob/main/labels/up_fall.csv) and [class mapping](https://huggingface.co/datasets/simplexsigil2/omnifall) give standing 0–2.89409, fall 2.894–4.994 and fallen 4.994–9.874 seconds for both views. I used the label-2 fallen interval, excluding the endpoint. The last source frame is 6.677 ms later than that endpoint. Zero at the first PNG is consistent with this trial. The CSV does not specify the exact clock convention. The side view shows clear leaning by 3.26 s and a near-horizontal torso at 4.25 s, within the annotated fall. The annotation includes more than the rapid descent.

## Fallen-phase coverage

| View | Size | Tracked boxes | Usable tracked torsos | Median angle on usable samples |
|---|---:|---:|---:|---:|
| 1 | 320 | 35/39 | 32/39 | 85° |
| 1 | 416 | 39/39 | 13/39 | 84° |
| 2 | 320 | 39/39 | 39/39 | 53° |
| 2 | 416 | 34/39 | 34/39 | 63° |

Use view 2 at 320 for coverage on this trial. Keep view 1 for the side-on rotation signal. View 2 at 320 lost the target at 4.031 and 4.254 seconds and switched IDs during the fall. The front-facing geometry foreshortens the torso. Some projected hip points lie very near the lower edge. Coverage alone does not verify anatomical accuracy.

## Reproduction and file layout

From the project root in the pose environment, run

    python upfall_trial.py "path/to/Subject1Activity1Trial1Camera1.zip" "path/to/Subject1Activity1Trial1Camera2.zip" --fps 8

The trial-specific participant regions exclude the seated person and background passerby. For other trials with bystanders supply --roi xmin xmax min_bottom using fractions of image width for the box center and height for its bottom edge. Run each camera separately if regions differ. Within the region the highest-confidence person is selected. Outside this reviewed trial, an ambiguous multi-person frame without a region stops the run. Supply --fallen START END in relative seconds for other trials. No other trial inherits these phase labels. Use --out for separate rate experiments, and --render-only to redraw from previously computed results.

Load each NPZ with numpy.load(path, allow_pickle=False). Axis 0 of the measured arrays is sizes [320,416]. Axis 1 is the selected frame. time and source_time are relative seconds, origin is the first timestamp, target is the grid, and index maps to the sorted source frames. box is pixel xyxy. keypoints is COCO [17,3] with pixel x, y, confidence. track_id is -1 when absent. confidence is box confidence. pose_missing requires attention when true. A usable torso requires both shoulders and hips plus at least one other joint at confidence >=0.25 and a shoulder-midpoint to hip-midpoint distance of at least 3 pixels. Coordinates are retained for partial poses. Missing angles and heights are NaN. Angle is absolute tilt from vertical. Hip height is 1 minus hip midpoint y divided by image height, not physical distance. detections retains all returned people as size, sampled frame index, ID, box confidence, xyxy and 51 keypoint values. Track IDs are local to each run.
