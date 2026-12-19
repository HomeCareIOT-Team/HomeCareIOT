# UP-Fall 320 replay and Raspberry Pi 4 benchmark

Only Subject 1, Activity 1, Trial 1 was available. Both cameras contain 195 frames over 9.880677 s. All times are relative to each first PNG. Source [OmniFall labels](https://huggingface.co/datasets/simplexsigil2/omnifall/blob/main/labels/up_fall.csv) give falling [2.894, 4.994) and fallen [4.994, 9.874). Both views share the same timestamps.

## Desktop results

The previous NCNN model received 512 x 512 even when 320 was requested. The separate 320 export received 1 x 3 x 320 x 320. The comparison uses square 320 inputs for both engines, CPU, confidence 0.20 and NMS IoU 0.55. The table shows observed boxes and usable poses on the fixed 8 Hz grid. Both engines gave the same counts.

| Camera | Condition | All boxes | All poses | Falling poses | Fallen poses |
|---|---|---:|---:|---:|---:|
| 1 | Original |76/80|73/80|14/16|34/39|
| 1 | Degraded |41/80|41/80|14/16|3/39|
| 2 | Original |80/80|80/80|16/16|39/39|
| 2 | Degraded |79/80|77/80|15/16|37/39|

Euclidean difference between the engines on mutually visible joints in paired valid original poses, in source pixels

| Camera | Pairs of joints | Median | 95th percentile |
|---|---:|---:|---:|
| 1 | 1026 | 0.000068 | 0.000311 |
| 2 | 1052 | 0.000043 | 0.000185 |

**Camera quality remains unproven.** We have one subject and one trial. The two cameras show the same event from different angles. Perspective, background, occlusion and the pilot's different spatial filters can all affect the comparison. The results describe pose coverage for these views only. They cannot establish hardware quality, real Pi performance or fall alert recall.

## Runtime audit

Run `python audit_upfall320.py "$HOME/Downloads"` from the project root. The audit repeats the comparison on the fixed 8 Hz grid, checks the native object type and times each actual backend forward call with a 1 × 3 × 320 × 320 tensor. Five warmups per backend are excluded. All 160 original images were run through both engines. CPU wall times exclude image preprocessing, postprocessing and tracking. See [individual timings and absolute model paths](audit/forward.csv) and [coordinate differences](audit/differences.csv).

| Loaded path relative to HomeCareIOT | Backend and native object | Camera 1 mean ms | Camera 2 mean ms | Overall mean ms |
|---|---|---:|---:|---:|
| routine_notebooks/yolo11n-pose.pt | PyTorchBackend · ultralytics.nn.tasks.PoseModel |75.46|67.50|71.48|
| routine_notebooks/yolo11n-pose320_ncnn_model | NCNNBackend · ncnn.ncnn.Net |62.61|61.95|62.28|

The non-quantized export reproduces the very small differences above. Maximum displacement was 0.001227 px for Camera 1 and 0.000595 px for Camera 2. Agreement measures numerical consistency between engines, not ground-truth localization accuracy.

## NCNN ablation during the labeled lying interval

The same 39 sampled frames per view were evaluated after processing the full clip for each condition. We tested all 16 combinations. When present, effects run in order of brightness multiplier 0.70, Gaussian noise (SD 6), three-pixel horizontal blur and JPEG quality 50–90. Each source index plus 42 seeds identical noise and quality across applicable conditions. The combined image is checked byte-for-byte against the original degradation function. See [full results and per-joint confidences](audit/ablation.csv).

| Condition | Camera 1 usable | Camera 2 usable |
|---|---:|---:|
| Original |34/39 (87.2%)|39/39 (100%)|
| JPEG only |32/39 (82.1%)|37/39 (94.9%)|
| Brightness only |9/39 (23.1%)|38/39 (97.4%)|
| Noise only |32/39 (82.1%)|39/39 (100%)|
| Blur only |31/39 (79.5%)|31/39 (79.5%)|
| JPEG, noise and blur without dimming |25/39 (64.1%)|31/39 (79.5%)|
| All four |3/39 (7.7%)|37/39 (94.9%)|

Reducing brightness gave the largest isolated loss on Camera 1, down 25 usable poses (64.1 percentage points). Selected boxes fell from 37 to 9. Every remaining box passed the pose check. The main loss happened during person detection or subject selection. The effects are not additive. For example, Camera 2 scored better with all four effects than with blur alone.

## Compare a Pi recording on Windows

Copy a short single-person MP4 into HomeCareIOT. Run the following in the same Python environment as the batch script. Replace the example seconds with the actual start and end of lying in the recording, or omit the flag to score just the whole video.

    python score_pi_clip.py "pi_clip.mp4" --lying 5 10

The script uses frame timestamps relative to the first frame, samples at 8 Hz by default and never duplicates frames. Use `--fps 0` for every frame. It applies no synthetic degradation and no trial-specific spatial filter. Read `outputs/upfall320/clips/pi_clip/summary.csv` and `frames.csv`. To keep multiple runs use different `--out` directories.

In both the audit and MP4 summaries, detected means a selected real box with at least one joint at confidence ≥0.25. Usable applies the stricter torso criteria below. Both rates use all sampled frames in the interval as denominator. Confidence means include all 17 joint scores on real selected boxes only. A high mean can coexist with many missing frames. Interpolated boxes never count. The interval is supplied manually and does not represent an automatic fall alert.

## Sampling

Intervals vary uniformly by +/-20% before snapping to the nearest source timestamp and dropping duplicates. Both cameras gave these counts. Only seed 42 underwent inference. Seeds 42 through 141 give timing sensitivity.

| FPS | Frames | Falling frames | Range | Mean |
|---|---:|---:|---:|---:|
|3|30|6|5-7|6.23|
|5|49|10|9-11|10.42|
|8|79|17|15-18|16.55|

## Windows batch replay

From HomeCareIOT in the Python environment with torch, ultralytics, ncnn, numpy and OpenCV, run

    python upfall_batch.py "$HOME/Downloads" --subject 1 --labels "$HOME/Downloads/up_fall.csv" --out outputs/subject1

Supply the OmniFall CSV for additional trials. Without it only this pilot has built-in labels. Missing label rows leave timing counts blank. Inputs can also be individual ZIP paths. The script reads PNGs directly from ZIPs. Use a new output folder for each batch.

The selector scores boxes by confidence times square root of area, penalizes movement and rejects large jumps during a short gap. Only this pilot uses the previously reviewed spatial limits in upfall_trial.py to exclude bystanders. Inspect subject selection on new views. No tracker IDs are required. Gaps bracketed by detections at most 0.75 s apart receive linearly interpolated boxes only. This offline step uses the next detection and is excluded from detection rates. A usable pose requires both hips and shoulders and at least five joints at confidence 0.25 or above, with at least three pixels of torso length.

Each NPZ contains source_time, origin, seed, JPEG quality and arrays named MODE_GRID_FIELD. Modes are pt, ncnn and their _dark variants. Grids are base8 (fixed), 3, 5 and 8 (jittered). Fields include source index, time in seconds, xyxy box, 17 x 3 keypoints (x, y, confidence), box confidence, segment, pose_missing and interpolated. Treat missing poses as unavailable even if weak joint estimates remain. See timing.csv, rates.csv, comparison.csv and activities.csv for detailed results.

## Pi benchmark

Copy upfall_pi320_benchmark.zip to the Pi Downloads folder. In the Pi terminal run

    unzip -o ~/Downloads/upfall_pi320_benchmark.zip -d ~/upfall320
    source ~/homecare_env/bin/activate
    cd ~/upfall320
    python benchmark_pi320.py

Requires the existing Pi environment including Picamera2, torch, ultralytics, OpenCV, NumPy and ncnn. Stop other camera apps first. Five warmup frames precede 300 seconds of 640 x 480 capture requested at 8 FPS. Keep a person in view for feature timing. Normal movement is sufficient. No frames are saved. CSV logs capture wait, pose including preprocessing and NMS, causal subject association, feature computation, CPU temperature and CPU0 scaling frequency. Unsupported sensors give blank values. Filter feature_window=1 for full windows. JSON gives measured throughput and median and p95 timings over all iterations including skipped features. The benchmark excludes classifier decisions and alerts. The existing live app is unchanged.
