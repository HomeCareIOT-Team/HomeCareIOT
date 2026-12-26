# Files touched by this audit

No tracked file was edited. The pre-existing tracked diff in run_pi_camera.py (two HOMECARE_ALARM_V1 print statements) is byte-identical before/after. SHA-256 checks of 31 existing top-level Python files and model artifacts found no changes. See file_verification.json, before.patch and after.patch. No training or deployment was performed.

New source file:

- experiments/recordable/mirror_invariance_audit.py

New audit artifacts under outputs/mirror_invariance_audit/:

- REPORT.md
- FILES_TOUCHED.md
- feature_differences.csv
- per_window_features.csv
- sampled_windows.csv
- source_cadence.csv
- summary.json
- protected_hashes_before.json
- retention_hashes_before.json
- file_verification.json
- before.patch
- after.patch
- status_before.txt
- status_after.txt

The retention script was rerun and rewrote these six existing generated artifacts with identical file contents (all six SHA-256 comparisons passed):

- outputs/endtime_coverage/REPORT.md
- outputs/endtime_coverage/clips.csv
- outputs/endtime_coverage/counts.csv
- outputs/endtime_coverage/episodes.csv
- outputs/endtime_coverage/hard_negatives.csv
- outputs/endtime_coverage/windows.csv

Git status also lists pre-existing untracked files/folders. It does not mean they were created or changed by this audit. status_after.txt uses --untracked-files=all to expand the full list. Source changes from the previous augmentation task remain the new mirror_training.py, MIRROR_TRAINING.md and tests/test_mirror_training.py; this audit did not edit them. The augmentation flag remains off by default.

Pi FPS remains unmeasured: SSH to 192.168.137.135 timed out again. No baseline, PNG, compressed-video or rolling-buffer-only hardware measurement is claimed.
