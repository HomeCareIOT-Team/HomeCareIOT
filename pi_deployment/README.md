# Raspberry Pi 4 deployment bundle

This folder contains the live runner, fall-screening code, and the YOLO pose
model exported to NCNN. It is ready to copy to a Raspberry Pi running 64-bit
Raspberry Pi OS.

For an existing v2 installation, see `PI_LIVE_UPDATE_V3.md` for the latest
experimental live screening update and its limitations.

## Pi terminal setup

Connect the CSI camera with the Pi powered off. On the Pi, confirm the camera
works:

```bash
sudo apt update
sudo apt install -y python3-picamera2 python3-venv unzip
rpicam-hello --timeout 0
```

Stop the preview with `Ctrl+C`. Copy this deployment folder (or its zip) to the
Pi, then `cd` into the folder containing this `README.md`. Create the Python
environment and install runtime packages:

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ultralytics ncnn lap
```

Start inference:

```bash
python run_pi_camera.py --show --debug --imgsz 320
```

Omit `--show` when running without a desktop display. Press `Ctrl+C` to stop.
Try `--imgsz 416` if the pose is unclear and the Pi has enough processing speed.
The debug output reports processed FPS, track confidence and the screening decision.
See `PI_LIVE_UPDATE.md` for updating an existing installation and safe replay.

The runner filters weak tracks and reports **POSSIBLE FALL** when its live
pose rule sees a rapid standing-to-low transition. Check the scene in response. It is a fall-screening
prototype, not a validated or safety-certified alarm system. The saved Random
Forest is clip-level and is not used to score an infinite live stream.
