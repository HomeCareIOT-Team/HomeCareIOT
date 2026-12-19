# Temporal forest experiment

This package runs separately from the existing Pi deployment. It uses the existing YOLO11n pose model and NumPy. It does not install packages, overwrite the working camera scripts, record images or send alerts to a phone. Use it only for evaluation.

## Laptop

In PowerShell from HomeCareIOT, substitute the current Pi address if it has changed.

```powershell
scp .\temporal_pi_test.zip pi@192.168.137.135:/home/pi/Downloads/
```

## Raspberry Pi terminal

Stop the previous camera process first. Extract the files into their own directory. The commands assume the earlier deployment contains the NCNN model.

```bash
source ~/homecare_env/bin/activate
unzip -o ~/Downloads/temporal_pi_test.zip -d ~/temporal_test
cd ~/temporal_test
weights="$HOME/pi_deployment/routine_notebooks/yolo11n-pose_ncnn_model"
python run_pi_camera.py --weights "$weights" --temporal-model experimental.npz --show --debug --imgsz 320 --benchmark 120 --latest
```

Look for the experimental temporal model message. The benchmark ends automatically. It discards five warmup frames and reports throughput, median and 95th percentile time from delivery of a camera array to completion, and overwritten frames. This timing excludes sensor exposure and does not measure time from fall onset. Repeat without `--latest` to compare synchronous capture. Try `--imgsz 256` separately and check pose visibility. Do not assume a speed improvement preserves detection quality.

Keep the person's full body and the floor visible during ordinary movement. The earlier Pi log showed a box covering 93% of image height and hips near the bottom boundary. Increase framing space and check for cropping and bright windows. Do not deliberately fall. For a prerecorded video copied to the Pi, use

```bash
python replay_live_fall.py ~/Downloads/example.mp4 --weights "$weights" --temporal-model experimental.npz --imgsz 320 --sample-fps 2.7 --trace
```

## Evaluation on the development computer

Run `python audit_falls.py` then `python train_temporal.py` from the repository root with the Python 3.13 environment. Cached JSON stores per-frame pose outputs. Use a fresh output directory if changing the pose model, input, or extraction settings. Treat poses, thumbnails and logs as private. The JPG contact sheets are local review aids. No videos or pose traces are included in the Pi archive.

For longer, independently annotated single-person recordings use a CSV with these columns. Each interval starts at a labelled fall onset and ends at the latest acceptable alert time in seconds. Declare these windows before evaluation. NORMAL means a verified recording without falls.

```csv
video,intervals
normal_session.mp4,NORMAL
events.mp4,15.2-20.2|100.1-105.1
```

Run `python evaluate_recordings.py manifest.csv outputs/temporal_audit/experimental.npz`. Paths inside the CSV are relative to the manifest. The evaluator matches each interval once, counts unmatched alerts, and measures false alerts per hour using only the normal-only recordings. Use fixed-frame-rate recordings. Collect consented hard negatives from the intended room and keep new subjects separate from training. Preserve the original v4 deployment until validation is complete.
