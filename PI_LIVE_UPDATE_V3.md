# Raspberry Pi live screening update v3

This experimental update improves handling of brief track-ID changes and some
sharp posture transitions. It also prints changes in screening state immediately
in debug mode. It cannot detect a person outside the camera view or reliably
identify falls when the pose is lost. False alerts and missed falls remain possible.

Copy `homecare_pi_live_update_v3.zip` to `~/Downloads` on the Pi. Stop the old
camera process with Ctrl+C, then run

```bash
cp -n ~/pi_deployment/live_fall.py ~/pi_deployment/live_fall_v2_backup.py
unzip -o ~/Downloads/homecare_pi_live_update_v3.zip -d ~/pi_deployment
source ~/homecare_env/bin/activate
cd ~/pi_deployment
python -u run_pi_camera.py --show --debug --imgsz 320 2>&1 | tee ~/homecare_live_debug_v3.txt
```

The log contains screening diagnostics and times, with no camera images. It
may contain information about a person's posture. Share it only if comfortable.
The update leaves the model and Python environment unchanged. The backup can
be restored by copying it back to `live_fall.py` while the program is stopped.

Place the camera far enough back to keep the entire body and the surrounding
floor in view. Check tracking during ordinary activities. Never deliberately
fall to test this system. Use prerecorded footage for fall testing. This is a
research screener and cannot be relied on for unsupervised care.

## Development checks

On 24 selected FALL-folder and 24 ADL-folder clips, sampled at about 3 FPS with
320-pixel inference, v2 alerted on 11 FALL and 1 ADL clip. This revision alerted
on 15 FALL and 2 ADL clips. Folder names supplied the labels, and some clips
influenced development. These are clip-level development checks and do not
establish real-world or Raspberry Pi accuracy. Thirteen synthetic tests passed.
