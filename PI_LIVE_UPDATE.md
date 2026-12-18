# Raspberry Pi live screening update

This update adds live-only track confirmation and posture-transition screening.
It keeps the saved-video detector and trained clip classifier unchanged. The
thresholds are experimental and have not been validated on the Raspberry Pi.

## Update an existing Pi installation

Copy `homecare_pi_live_update_v2.zip` to the Pi using your previous transfer
method. The commands below assume it is in `~/Downloads` and the existing
deployment is in `~/pi_deployment`. Stop the running camera with `Ctrl+C` first.

```bash
unzip -o ~/Downloads/homecare_pi_live_update_v2.zip -d ~/pi_deployment
source ~/homecare_env/bin/activate
cd ~/pi_deployment
python run_pi_camera.py --show --debug --imgsz 320
```

The update contains the new live scripts and this guide. It leaves the existing
model and Python environment in place. The `--debug` output shows processed FPS,
track confidence, and the screening decision. A red box and a terminal
`POSSIBLE FALL` message indicate an alert. Press `q` in the preview or `Ctrl+C`
in the terminal to stop.

If tracking is poor at 320, try `--imgsz 416` and compare the processed FPS.
If a person is consistently hidden, inspect the debug output before adjusting
`--person-conf`; lowering it can bring back false detections. The default is
0.45. Keep the full body visible in good lighting.

## Safe testing

Do not deliberately fall to test the system. Use prerecorded footage or observe
ordinary activities. To replay a video already copied to the Pi:

```bash
python replay_live_fall.py /path/to/video.mp4 --imgsz 320 --trace
```

The replay uses video timestamps and reports possible-fall events. Check the
footage to judge each event. The live screener can miss falls and raise false
alerts. It has no emergency notification or safety certification. Do not rely
on it for unsupervised care.
