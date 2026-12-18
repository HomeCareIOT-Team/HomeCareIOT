# Raspberry Pi 4 camera setup

This is the deployment path for the fall-screening prototype. The Pi camera
runner uses the live-only rules in `live_fall.py`, which can also be tested with
`replay_live_fall.py`. It prints **POSSIBLE FALL** for a detected transition.
This signal must be checked by a person. The system is not safety-certified.
For an existing Pi installation, see `PI_LIVE_UPDATE.md`.

## What this project can do live

- Read frames from Picamera2 and run the YOLO pose tracker continuously.
- Filter weak new tracks and require repeated observations before displaying them.
- Print a possible-fall alert as soon as the temporal rule fires.
- Optionally show the annotated view on a Pi desktop with `--show`.

The Random Forest saved in `fall_detection_output/fall_random_forest.joblib`
was trained to score a complete video clip. It cannot produce a meaningful
final score on an endless camera stream, so the live runner does not pretend it
can. A separate rolling-window model and validation on camera footage are
needed before treating its classifier score as live output.

## Prepare the model in VS Code on this computer

1. Open this project folder in VS Code.
2. In the project terminal, activate the Python environment that already has
   Ultralytics installed.
3. Run:

   ```powershell
   python export_pi_pose_model.py
   ```

This exports `routine_notebooks/yolo11n-pose.pt` as an NCNN model directory at
`routine_notebooks/yolo11n-pose_ncnn_model`. If your active Python environment
does not have Ultralytics, install it into that environment first with
`python -m pip install ultralytics` and rerun the export. The export can take a
few minutes and may download conversion tools the first time.

Copy these items to the same relative paths in a project folder on the Pi:

- `fall_detection.py` for the saved-video workflow
- `live_fall.py` for the live screening rules
- `replay_live_fall.py` for replaying saved videos through those rules
- `run_pi_camera.py`
- the complete `routine_notebooks/yolo11n-pose_ncnn_model/` directory

I also prepared `pi_deployment/` with these files and model in the correct
layout. You can copy that folder (or the `homecare_fall_pi_deployment_v2.zip`
archive generated alongside it) directly to the Pi instead.

Do not copy only one file from the NCNN directory; it contains the model and
metadata together. Transfer the folder over USB, SCP, or another method you
already use.

## Raspberry Pi terminal steps

Use Raspberry Pi OS 64-bit. First connect the camera ribbon cable with the Pi
powered off. On the Pi, run:

```bash
sudo apt update
sudo apt install -y python3-picamera2 python3-venv unzip
rpicam-hello --timeout 0
```

The camera preview should open. Stop it with `Ctrl+C`. If the preview fails,
resolve the cable, camera, or OS camera issue before trying the model.

In the Pi terminal, `cd` to the project folder you copied, then create and
activate a virtual environment that can use Picamera2 installed by apt:

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ultralytics ncnn lap
```

Run one camera test:

```bash
python run_pi_camera.py --show
```

On Raspberry Pi OS Lite or when connected over SSH without a desktop, omit
`--show`; possible-fall events will still print in the terminal. Stop the
runner with `Ctrl+C`.

The default is 640x480 at 10 requested frames per second and YOLO input size
416. Use `--debug` to see the processed frame rate. If inference is too slow,
try `--imgsz 320`. Use the
annotated preview to verify the camera sees the whole person and the skeleton
tracks their body before collecting timing or accuracy results.

## What to record during validation

Test the camera in the actual room and its intended mounting position. Record
normal activities such as lying down, sitting, bending, and walking, plus safe
supervised fall-like movements using a suitable mat and spotter. Do not ask
someone to fall unsafely. Count missed falls and false alerts separately. A
video replay score does not establish Pi camera performance, and no accuracy
percentage should be claimed until the Pi footage has independent ground-truth
labels.

## References

- [Raspberry Pi camera software and Picamera2 installation](https://www.raspberrypi.com/documentation/accessories/camera-software.html)
- [Ultralytics Raspberry Pi setup guide](https://docs.ultralytics.com/guides/raspberry-pi)
- [Ultralytics NCNN export guide](https://docs.ultralytics.com/integrations/ncnn)
