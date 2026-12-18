# Experimental rolling-forest live screening

The Pi uses the exported trees of the trained Random Forest to score a rolling
4-second pose window. A possible-fall alert requires motion evidence and two
consecutive scores at or above the threshold. The default threshold is 0.5.
The forest was trained on complete clips, so window scores may be poorly
calibrated. The portable NumPy model needs no scikit-learn installation.

## Install over the existing Pi deployment

Transfer `homecare_pi_forest_live_v4.zip` to `~/Downloads` on the Pi. Stop the
camera with Ctrl+C. Then run

```bash
cp -n ~/pi_deployment/live_fall.py ~/pi_deployment/live_fall_v3_backup.py
cp -n ~/pi_deployment/run_pi_camera.py ~/pi_deployment/run_pi_camera_v3_backup.py
unzip -o ~/Downloads/homecare_pi_forest_live_v4.zip -d ~/pi_deployment
source ~/homecare_env/bin/activate
cd ~/pi_deployment
python -u run_pi_camera.py --show --debug --imgsz 320 2>&1 | tee ~/homecare_live_forest_v4.txt
```

Look for `Live screening version: 4-forest` and `Rolling forest:`. Debug output
includes the score once enough pose observations are available. A red box and
`POSSIBLE FALL` indicate an alert. The log contains no images but includes pose
diagnostics. Use `--rules-only` to run the previous temporal-rule decision.

## Validation limits

The existing Dataset 1 video holdout was replayed at about 2.7 sampled FPS and
320 inference size using the holdout-only forest. The deployment model uses
the full-data forest. The holdout is a development check and may have been
used in earlier experiments. It does not establish Pi or real-world reliability.
See `fall_detection_output/rolling_forest_holdout.json` and `.csv` on the
development computer for results. The current prototype missed half the holdout
falls. Do not rely on it for unsupervised care or emergency alerts.

Keep the whole body and surrounding floor visible. Do not deliberately fall to
test it. Collect consented normal-activity footage and use prerecorded falls for
testing. Reliable validation needs independently labelled, representative Pi
footage, including event times, missed falls, false alerts per hour and latency.
