# Recordable live experiment

Laptop webcam testing is preview-only by default (Windows PowerShell, from HomeCareIOT):

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" experiments/recordable/session.py webcam
```

Use the project Python environment that already has the model dependencies. Webcam mode uses OpenCV camera index 0; add `--camera-index 1` for another device. Picamera2 is imported only in Pi live mode. Close other camera applications first. Click the preview and press Q to finish. The preview draws tracked boxes, confident COCO skeleton joints, RF scores and alert/warm-up/incomplete-pose status. With no associated detections it displays No tracked person. No alarm is played.

The preview banner says PREVIEW ONLY - NOT RECORDING. This mode does not instantiate Recorder, save video/images/prediction logs, or retain a recording buffer. S does nothing. It uses transient frames and numerical tracking history for inference. Even an old command containing a session directory does not record unless --record is explicitly supplied. Earlier recordings are not deleted automatically. The application has no webcam streaming/upload feature.

Only if recording is explicitly wanted, add a new session path and --record. That opt-in mode saves raw frames/video and frames.csv and enables S snapshots. Pi live/video modes retain their existing recording behavior. The rest of this document describes recording mode.

The same processing function, model, thresholds and recorder are used. Webcam capture requests 640x480 at 8 FPS, but hardware may ignore that request; real monotonic timestamps are saved. There is no claim of measured webcam performance yet. Automated tests use a simulated camera. Webcam sessions under outputs/webcam_* are ignored by Git. Position the laptop securely with the whole person and floor visible. Results on the laptop do not establish Pi hardware performance.

This is a separate experiment. Deployed scripts, models and thresholds are unchanged. No model was trained.

The default deployed command uses the 10-feature RollingForest from fall_detection_output/fall_random_forest_live.npz at threshold 0.50. Adaptive changes tracking only. The experimental TemporalForest and its stillness check are selected only with --temporal-model. They are not part of the default classifier. This recording runner intentionally uses the default RollingForest. stillness is null, not false, in its logs.

Run from HomeCareIOT in the environment that already contains OpenCV, NumPy, torch and ultralytics. On the Pi, Picamera2 is also required. The experimental folder and its root-level dependencies and model files must be present together. Nothing has been installed or launched on the Pi in this task.

    python experiments/recordable/session.py live outputs/my_session

The output directory must be new. Press S in the preview window to save the trailing 60 seconds, or Q to stop. An RF score strictly above 0.30 saves a buffer immediately, at most once per 60 seconds, plus a snapshot ten seconds later if the run continues. This is a recording trigger, not a change to the 0.50 alert threshold. A buffer contains all available history if the session is shorter than 60 seconds.

Every processed raw frame is saved as a lossless PNG and to raw.avi using FFV1. The AVI has an 8 FPS display rate; frames.csv timestamps are authoritative for variable-rate replay. CSV rows contain timestamp, wall time at recording, capture/inference elapsed time (loop_ms), a frame pose_missing flag and people_json with selected boxes, keypoints, confidence, IDs, features, score, alert pulse and visible alert state. Empty people means no associated usable person. Adaptive tracking discards unassociated proposals, so this log is not a dump of every raw YOLO proposal. IDs identify tracks, not known human identities. Missing joints are not fabricated.

loop_ms measures capture plus processing before disk output. Actual intervals between logged timestamps include the effect of recording overhead and are the appropriate measure of live processed cadence. No fixed achieved FPS is promised. Save operations and duplicate lossless storage can be substantial on a Pi SD card. No automatic deletion occurs. All processed frames are retained, not every sensor frame skipped while processing. Physical Pi recording speed and storage use remain unmeasured.

    python experiments/recordable/session.py replay outputs/my_session

The same Pipeline.process(frame,timestamp) handles live and replay. Replay reads raw.avi, checks each decoded pixel hash, resets state at frame zero, and uses saved timestamps. It verifies exact equality of classifier scores, IDs and alert pulses, rejecting changed code/model fingerprints. For a 60-second snapshot from a longer session, retain its parent session. The snapshot alone lacks earlier tracker/classifier state; exact replay must start from the parent frame zero. history.csv in snapshots identifies the relevant frames. Do not interpret replay of only a cropped snapshot as identical to the original session.

## Verification

The normal ADL 03 recording replay passed exact pixel, score, ID and alert equality over 54 frames. A separate FALL 02 recording exercised a score-triggered snapshot and a fall alert and was also replayed. Tests cover the 60-second eviction policy, strict 0.30 recording trigger, tolerance boundaries, duplicate alerts, one-to-one matching and non-fall counting. Audio hardware is not part of this experiment. Live operation on the actual Pi is still pending.

## Event evaluator

    python experiments/recordable/events.py experiments/recordable/smoke_manifest.csv outputs/new_smoke_run

Each manifest row includes video_id, path, dataset, subject, fall_type, held, normal and events (a JSON list of OmniFall fall [start,end] intervals). held must be False. The fall interval end is used as the requested impact proxy; it is not an independently measured physical impact. Events are matched one-to-one to alerts inside the inclusive [start-1,end+3] interval. Duplicate or unmatched alerts remain extra alerts. Delays are signed alert-minus-onset values, including negative values for allowed early detections.

No validation or test frames/windows are removed by an ignore band. Per-type output includes matched/total events, detected/total clips, subject coverage and mean/median/95th-percentile delay on matched events. False alarms per hour count every alert on explicit non-fall footage divided by that footage's duration. Extra alerts on fall clips are logged separately. Other/unknown is an audit bucket and must not be presented as a validated fall type.

The existing GMDCSA smoke manifest uses two interval-clear falls and two normal clips. It ran through the current model successfully. outputs/event_smoke/results.json is labeled SMOKE CHECK ONLY. These clips may have been used in development/training, so no performance claim is made. All nine held clips remain excluded.

## Approved training-only ignore band — coverage audit

    python experiments/recordable/window_coverage.py

This reads fresh 8 Hz pose traces without training. It counts full four-second windows with at least five usable poses, >=3.8 s support, no observed gap >1.2 s and one identity. Before-band candidates have endpoints in a verified fall/fallen episode. A candidate intersecting [onset-1,onset+1] receives no training label or weight. The additional proposed core rule requires full support after onset+1 and an endpoint at least 0.25 s before episode end. Test/evaluation windows are never removed.

| Type | Before band | After band | After core margin | Zero-core clips / clear clips |
|---|---:|---:|---:|---:|
| Standing forward |250|24|21|15/16|
| Standing backward |352|87|75|12/18|
| Standing sideways |221|23|17|10/13|
| Chair |3|0|0|2/2|
| Bed |117|7|3|8/10|
| Elevated standing |0|0|0|1/1|
| Unknown (audit only) |123|19|13|7/10|
| Total |1066|160|129|55/70|

The 52 episodes shorter than 5.25 s have zero full core windows. These counts are potential training availability across the 70 clear clips, not a selected training split. Recompute only inside each future training fold. No balancing, duplication or model fitting occurred. This rule would discard the current chair examples from positive supervision. Changing window duration would be a separate model-design decision; no such change was made.
