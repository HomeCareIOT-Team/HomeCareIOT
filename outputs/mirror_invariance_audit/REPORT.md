# Mirror-invariance audit — no training

600 real cached windows: 300 trailing 2 s and 300 trailing 2.5 s. Subject 4 is excluded; subjects 1–3 are the training side of an existing leave-one-subject-out fold in train_temporal.py. This is an audit fold, not a newly selected final deployment split. Only interval-clear GMDCSA24 fall-containing clips are sampled. Ignored endpoints (±0.5 s) and all nine held clips are excluded. Labels are copied from OmniFall end-time rules. Unknown-type clips may remain as audit inputs.

Unique source clips: 48; subjects: 1, 2, 3. Windows overlap and are not independent examples. No augmented clips or subjects are counted.

Source is the existing raw temporal_audit JSON cache, not the reduced fresh 8 FPS traces. Median source sampling gap is 0.401719 s (range 0.370513–0.403975 s). No interpolation, duplication or 8 FPS claim is made for this mirror check. See source_cadence.csv for per-video rates. The separate retention audit uses the fresh 8 Hz timestamps.

The raw cache has per-person tracks rather than an explicit absent-person row. Windows retain available observations from one track without filling gaps. This checks numerical symmetry, not pose quality, classifier accuracy or identity correctness. Require both feature vectors to be finite; rejected candidates are recorded in summary.json. Seed 42 and round-robin clip selection limit domination by long clips.

Image dimensions come from the actual video; source video SHA-256 must match both the inventory and raw-cache subject manifest. Mirror x, box and COCO pairs before the unmodified feature functions. Existing missing masks are preserved. The temporal15 function still applies its existing internal two-second support even to a 2.5 s input.

All sampled features exactly equal: True. Largest absolute difference: 0. Differences are computed after the feature functions return their normal float32 vectors. Exact equality here is empirical, not a proof for every possible input or model.

The production augmentation flag remains off. No fitting, model loading for inference, deployment, threshold changes or live/window configuration edits occurred.

| Window (s) | Feature set | Feature | Max absolute difference | Mean absolute difference | Exact equal / tested |
|---:|---|---|---:|---:|---:|
| 2.0 | rolling10 | max_box_aspect | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | mean_box_aspect | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | max_torso_angle | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | mean_torso_angle | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | max_hip_y | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | mean_hip_y | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | max_downward_step | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | horizontal_fraction | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | upright_to_horizontal | 0 | 0 | 300 / 300 |
| 2.0 | rolling10 | mean_pose_confidence | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | hip_speed | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | head_speed | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | tilt_change | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | aspect_change | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | transition_s | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | drop | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | height_ratio | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | tilt | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | aspect | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | pose_conf | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | head_visible | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | tilt_speed | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | aspect_speed | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | max_gap | 0 | 0 | 300 / 300 |
| 2.0 | temporal15 | horizontal_fraction | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | max_box_aspect | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | mean_box_aspect | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | max_torso_angle | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | mean_torso_angle | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | max_hip_y | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | mean_hip_y | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | max_downward_step | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | horizontal_fraction | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | upright_to_horizontal | 0 | 0 | 300 / 300 |
| 2.5 | rolling10 | mean_pose_confidence | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | hip_speed | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | head_speed | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | tilt_change | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | aspect_change | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | transition_s | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | drop | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | height_ratio | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | tilt | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | aspect | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | pose_conf | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | head_visible | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | tilt_speed | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | aspect_speed | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | max_gap | 0 | 0 | 300 / 300 |
| 2.5 | temporal15 | horizontal_fraction | 0 | 0 | 300 / 300 |
