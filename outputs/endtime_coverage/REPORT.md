# End-time retention audit — no training or deployment changes

Scope: 70 interval-clear GMDCSA24 fall clips. All nine held clips remain excluded. Counts cover available data before any future subject split; these are not performance results or a selected training set. Unknown types are shown for audit only and remain excluded from per-type balancing/reporting of performance.

The earlier 4 s choice matched window_fall.RollingForest, the default live classifier. temporal_forest.features uses a separate 2 s window and is selected only with --temporal-model. The previous audit additionally required whole-window clearance of the onset band and eroded episode ends. Those restrictions are removed here. Neither classifier nor its configuration has been changed.

Method: trailing 2 or 2.5 s windows, evaluated at every endpoint in the existing fresh 8 Hz extraction (first source frame at/after each 0.125 s target, using its actual timestamp). Windows need a full history inside the video; no padding or partial warm-up windows. No pose, identity, confidence or gap filtering is applied. These are annotation-available windows, not guaranteed classifier-usable windows. Endpoints stop at the last sampled source frame. No episode-end margin and no requirement that the entire window be inside the fall episode.

Label precedence resolves overlaps: ignored first when |end-onset| <= band (inclusive); then positive when onset+0.5 <= end <= fall-end; then fallen when end is inside a fallen interval; negative otherwise. At a shared fall/fallen boundary positive wins, unless ignored. For band 1 s, the positive region therefore starts strictly after onset+1 s. A wide band can also ignore the first part of a fallen interval. Fall and fallen remain separate labels; no decision has been made to train fallen as a fall-event positive.

Each cell below is windows / contributing clips / distinct subjects. Subjects are counted within each type and must not be added across types.

## Window 2 s, onset band ±0.5 s

| Fall type | Available clips / subjects | Positive W/C/S | Fallen W/C/S | Ignored W/C/S |
|---|---:|---:|---:|---:|
| from_bed | 10 / 2 | 78 / 9 / 2 | 233 / 10 / 2 | 18 / 4 / 2 |
| from_elevated_standing | 1 / 1 | 4 / 1 / 1 | 17 / 1 / 1 | 0 / 0 / 0 |
| from_sitting_chair | 2 / 2 | 14 / 2 / 2 | 46 / 2 / 2 | 0 / 0 / 0 |
| other/unknown | 10 / 3 | 62 / 8 / 3 | 185 / 9 / 3 | 28 / 5 / 2 |
| standing_backward | 18 / 3 | 232 / 17 / 3 | 436 / 18 / 3 | 66 / 12 / 3 |
| standing_forward | 16 / 4 | 116 / 15 / 4 | 314 / 16 / 4 | 62 / 10 / 3 |
| standing_sideways | 13 / 4 | 134 / 13 / 4 | 245 / 13 / 4 | 55 / 9 / 4 |

Total windows (including unknown audit bucket): positive 640, fallen 1476, ignored 229, negative 357.

## Window 2 s, onset band ±1 s

| Fall type | Available clips / subjects | Positive W/C/S | Fallen W/C/S | Ignored W/C/S |
|---|---:|---:|---:|---:|
| from_bed | 10 / 2 | 56 / 8 / 2 | 231 / 10 / 2 | 46 / 6 / 2 |
| from_elevated_standing | 1 / 1 | 3 / 1 / 1 | 17 / 1 / 1 | 1 / 1 / 1 |
| from_sitting_chair | 2 / 2 | 9 / 2 / 2 | 46 / 2 / 2 | 5 / 2 / 2 |
| other/unknown | 10 / 3 | 37 / 7 / 3 | 185 / 9 / 3 | 62 / 7 / 2 |
| standing_backward | 18 / 3 | 181 / 17 / 3 | 436 / 18 / 3 | 137 / 14 / 3 |
| standing_forward | 16 / 4 | 73 / 14 / 4 | 314 / 16 / 4 | 126 / 11 / 3 |
| standing_sideways | 13 / 4 | 98 / 13 / 4 | 245 / 13 / 4 | 108 / 9 / 4 |

Total windows (including unknown audit bucket): positive 457, fallen 1474, ignored 485, negative 286.

## Window 2.5 s, onset band ±0.5 s

| Fall type | Available clips / subjects | Positive W/C/S | Fallen W/C/S | Ignored W/C/S |
|---|---:|---:|---:|---:|
| from_bed | 10 / 2 | 58 / 7 / 2 | 226 / 10 / 2 | 9 / 2 / 2 |
| from_elevated_standing | 1 / 1 | 0 / 0 / 0 | 17 / 1 / 1 | 0 / 0 / 0 |
| from_sitting_chair | 2 / 2 | 6 / 2 / 2 | 46 / 2 / 2 | 0 / 0 / 0 |
| other/unknown | 10 / 3 | 47 / 7 / 2 | 176 / 9 / 3 | 21 / 3 / 2 |
| standing_backward | 18 / 3 | 206 / 16 / 3 | 431 / 18 / 3 | 45 / 6 / 2 |
| standing_forward | 16 / 4 | 100 / 10 / 3 | 301 / 16 / 4 | 48 / 8 / 3 |
| standing_sideways | 13 / 4 | 114 / 13 / 4 | 245 / 13 / 4 | 40 / 7 / 4 |

Total windows (including unknown audit bucket): positive 531, fallen 1442, ignored 163, negative 286.

## Window 2.5 s, onset band ±1 s

| Fall type | Available clips / subjects | Positive W/C/S | Fallen W/C/S | Ignored W/C/S |
|---|---:|---:|---:|---:|
| from_bed | 10 / 2 | 45 / 7 / 2 | 226 / 10 / 2 | 26 / 4 / 2 |
| from_elevated_standing | 1 / 1 | 0 / 0 / 0 | 17 / 1 / 1 | 0 / 0 / 0 |
| from_sitting_chair | 2 / 2 | 6 / 2 / 2 | 46 / 2 / 2 | 0 / 0 / 0 |
| other/unknown | 10 / 3 | 31 / 6 / 2 | 176 / 9 / 3 | 44 / 5 / 2 |
| standing_backward | 18 / 3 | 167 / 16 / 3 | 431 / 18 / 3 | 96 / 12 / 3 |
| standing_forward | 16 / 4 | 63 / 10 / 3 | 301 / 16 / 4 | 101 / 10 / 3 |
| standing_sideways | 13 / 4 | 82 / 13 / 4 | 245 / 13 / 4 | 86 / 9 / 4 |

Total windows (including unknown audit bucket): positive 394, fallen 1442, ignored 353, negative 233.

## Short episodes retained

Short fall means fall interval duration < window length. Short episode means combined contiguous fall + fallen duration < window length. They are retained whenever a complete trailing window exists. The episode CSV lists every episode, including zero-positive cases.

| Window / band (s) | Short falls | Short falls with positives | Their positive windows | Short combined episodes | Those with positives |
|---|---:|---:|---:|---:|---:|
| 2 / 0.5 | 41 | 36 | 238 | 1 | 1 |
| 2 / 1 | 41 | 33 | 137 | 1 | 0 |
| 2.5 / 0.5 | 57 | 42 | 359 | 2 | 1 |
| 2.5 / 1 | 57 | 41 | 241 | 2 | 1 |

## Remaining coverage limits

- Chair: 2 clips / 2 subjects, untested. Both clips retain positives at both lengths, but only 6 windows total at 2.5 s. Need at least 8 more clips and 2 additional subjects to meet the prior minimum, preferably more.
- Bed: 10 clips / 2 subjects, untested. Need at least 2 additional subjects. At 2.5 s only 7 clips contribute falling positives. Keep sitting-bed and lying-bed provenance distinct.
- Elevated standing: 1 clip / 1 subject, untested. Only 4 (narrow band) or 3 (wide band) positive windows at 2 s, zero at 2.5 s. Need at least 9 more clips and 3 additional subjects. The current fall ends before a full 2.5 s history is available.
- Backward: 18 clips / 3 subjects, untested despite many windows. Need at least one additional subject, preferably several.
- Forward: 16 clips / 4 subjects available. At 2 s, positive windows cover all 4 subjects. At 2.5 s only 10 clips / 3 subjects contribute positives, so that configuration remains untested for subject coverage. Add early/short falls with adequate pre-event footage across more subjects.
- Sideways: 13 clips / 4 subjects retain positives in all clips. This clears the inventory minimum, but does not establish generalization or enough held-out subjects.
- Unknown: 10 clips / 3 subjects remain fall positives for future training, excluded from type balancing. Do not relabel them by inference.

There is no justified universal minimum number of overlapping windows. Adjacent 8 Hz windows share most frames and are not independent examples. Clip and subject diversity is the main remaining constraint. No resampling or augmentation was used to manufacture examples.

## Hard negatives

Negative windows retain separate endpoint annotations in windows.csv and hard_negatives.csv. Official OmniFall IDs are 3 sit_down, 5 lie_down, 10 kneel_down and 11 kneeling. In these 70 fall-containing clips there are 14 lie_down negative endpoints at 2 s and 10 at 2.5 s (one clip / one subject); zero endpoint matches for the other three categories. This is not an inventory of the separate 81 ADL clips. Static sitting/lying are not silently relabeled as the transitions sit_down/lie_down.

OmniFall has no explicit bend class in its published mapping. Bend is unresolved rather than counted as zero or guessed from other. No manual bend tags have been added. Original descriptions remain in the source inventory. Before training hard-negative balancing, resolve bend intervals and audit the separate ADL footage.

Label mapping source: https://huggingface.co/datasets/simplexsigil2/omnifall/blob/main/README.md (local snapshot outputs/omnifall_readme_audit.md). Intervals remain the existing OmniFall GMDCSA24 source.

## Pi recording overhead

Not measured. SSH to the last known Pi address timed out, and the user chose not to power on the IoT hardware. Baseline / PNG / compressed video / rolling-buffer-only FPS are all pending. No desktop timings or estimates are substituted. Existing recording logs exclude recording I/O from loop_ms and cannot answer this comparison.

When hardware testing resumes: hold camera resolution, 8 FPS capture target, model, preview setting and scene constant; warm up each mode; run each mode for five minutes, with a repeated/counterbalanced order; measure total loop time including encode/write, achieved FPS, temperature, clock and dropped frames. Rolling-buffer-only should include buffer encoding/eviction but separately report trigger-flush stalls. Document compressed codec and whether it uses hardware acceleration.

No training, thresholds, deployed code or models were changed. Wait for CAUCAFall and additional UP-Fall trials. Four boundary-label unit tests passed.
