# Live screening replay | Adaptive tracking

The experimental mode uses one NCNN pass per frame. Run from HomeCareIOT with the existing Python environment.

    python validate_live_light.py --baseline
    python validate_live_light.py
    python validate_live_light.py --rate 3

Baseline uses ByteTrack. Adaptive uses one-to-one geometric matching with independent motion and forest history. Only a confirmed person observed within 0.55 seconds can use a proposal below the ordinary tracking floor. The search reaches 0.07 with stronger overlap, size and torso confidence checks. New tracks still need two strong observations. Ambiguous matches are withheld. Fixed CLAHE and gamma correction were avoided because both hurt some normal frames. The same rolling forest, pose criteria and alert thresholds are used throughout. No trial-specific region is used by either tracker.

## Measurements

These are desktop replays at recorded timestamps, not measurements of Pi processing speed. Both modes use the same 320 NCNN model. Lighting variants reuse the same recordings. The UP-Fall event is one subject and one trial, Activity 1 Trial 1, seen from two angles. Darkening multiplies by 0.7. Noisy darkening uses gamma with the same mid-gray attenuation and Gaussian noise SD 6. Synthetic noise is not calibrated to the Pi.

| View and condition | ByteTrack 8 Hz alert (s) | Adaptive 8 Hz (s) | Adaptive 3 Hz (s) |
|---|---:|---:|---:|
| Camera 1 normal | 5.375 | 5.148 | 4.347 |
| Camera 1 dark | missed | 5.235 | 4.347 |
| Camera 1 noisy dark | 5.613 | 5.148 | 4.347 |
| Camera 2 normal | missed | 5.872 | 5.661 |
| Camera 2 dark | 5.613 | 5.506 | 5.988 |
| Camera 2 noisy dark | missed | 5.506 | 5.988 |

Times are seconds from first PNG. The labeled falling interval is 2.894 to 4.994 s. All twelve adaptive alerts were visually checked and correspond to the participant. The walking and seated bystanders received no alerts in these tests. The [review sheet](check.jpg) pairs each alert in red with a later sample in green. Some later frames still lose the participant, particularly at 3 Hz. This is not a comprehensive crossing or occlusion test.

For Camera 1, the offline foreground check counts a confirmed pose with box bottom at least 432 pixels in the 480-pixel frame during the 39 lying samples. Original, dark and noisy coverage respectively increased from 31, 0 and 21 to 39, 37 and 39 at 8 Hz. At 3 Hz adaptive coverage was 15, 11 and 15 of 15. These counts use the live pose check (at least one shoulder and one hip), not the stricter four-joint audit. No interpolated boxes count. The CSV column lying_with_pose includes bystanders. Only lying_foreground measures this Camera 1 proxy.

Two Dataset 1 daily activity clips (01 and 03) in normal and multiplied light produced no alerts at either adaptive rate. The seated fall in FALL 01 was missed in both lighting conditions at both rates. In the normal 8 Hz trace the score first passed 0.5 around 4.26 s, then accepted observations stopped before a second vote. At 3 Hz the peak was 0.31. The clips are development checks and may overlap training. These results cannot estimate deployment accuracy or false alarms per hour.

## Controlled Pi trial

Use the existing homecare_env with Picamera2, Ultralytics, torch, NumPy, OpenCV and ncnn. Stop other camera processes first. Extract the ZIP in a separate directory on the Pi.

    unzip -o ~/Downloads/homecare_adaptive_pi.zip -d ~/homecare_adaptive
    source ~/homecare_env/bin/activate
    cd ~/homecare_adaptive
    python run_pi_camera.py --adaptive --latest --fps 8 --imgsz 320 --show --debug --benchmark 300

The benchmark ends after 300 processed frames. It reports processed FPS, latency and skipped frames. Run without --benchmark 300 for a longer session. The display and terminal show possible falls locally. No external notification is sent. The package includes weights for the adaptive command. The old deployment stays separate.

Use ordinary activities under normal and dim lighting, then have a second person walk through while the first sits still. Watch for ID changes, missed people and incorrect alerts. Use recorded fall footage for positive examples. Do not stage a real fall. Hardware timing, camera exposure, crowded scenes and live reliability remain unverified.
