from data import *
def read(name):return pd.read_csv(out/(name+'.csv'))
def table(a):
 return '\n'.join(['| '+' | '.join(a.columns)+' |','|'+'---|'*len(a.columns)+'|']+['| '+' | '.join(str(i).replace('|','/') for i in row)+' |' for row in a.round(3).fillna('—').values.tolist()])
def intervals(d):
 def f(a,b):return f'{100*a:.1f}–{100*b:.1f}' if pd.notna(a) else '—'
 r=d.copy()
 r['hit / n']=[f'{i.hits}/{i.n}' for i in d.itertuples()]
 r['%']=(100*d.rate).round(1)
 r['95% exact']=[f(i.exact_low,i.exact_high) for i in d.itertuples()]
 r['95% cluster']=[f(i.cluster_low,i.cluster_high) for i in d.itertuples()]
 return r.drop(columns=['hits','n','rate','exact_low','exact_high','cluster_low','cluster_high'])
def cover(group):
 a=c[(c.group==group)&(c.phase=='both')]
 return table(intervals(a.drop(columns=['group','phase','usable_hits'])))
c=read('coverage')
q=read('lighting8')
m=read('manifest')
f=read('folds')
loss=read('loss').groupby(['label','reason']).agg(count=('key','size'),two_stage=('two_stage','sum'),adaptive=('adaptive','sum')).reset_index()
light=q[q.metric=='usable'].copy()
light['lost']=light.n-light.hits
light['share_of_loss']=light.lost/light.groupby('phase').lost.transform('sum')
report=f"""# Fall detector reference experiment

**Development baseline only.** All 11 training folds chose two-stage association. The 320 reference recovered 84/105 events, with 21 missed and 35 false alerts in 18/116 normal clips. Median matched delay was 1.13 s. CAUCAFall recall was 21/35 versus 63/70 on GMDCSA-24. Neither deployment nor a final held-out evaluation is justified by this comparison.

**Perception.** Night accounts for 23/212 missing skeletons during falling and 100/739 during fallen. Only one development person represents night. At 640 and 0.10, 498/663 localization misses had interior boxes without an occlusion mark. Of those 498, 228 had no predicted person and 270 had insufficient overlap. Median model inference on this laptop was approximately 23, 34, 42 and 65 ms per frame at 320, 416, 480 and 640. These times exclude capture and postprocessing. Larger inputs improved localization, but their effect on event detection was not tested.

## Reserve and corrected labels

Only split and metadata bookkeeping covers the reserve. No new image, box, pose, classifier or tuning run on these subjects. Prior Part 1 data-quality review included them. They cannot serve as a completely unseen external source. All reserve views are CAUCAFall, one camera. No confirmed bed, elevated or chair falls are represented.

{table(read('split').query("split=='reserve'"))}

The 10 sitting clips use start_posture sitting, direction unknown, surface unspecified and their own weighting category. Fold groups use the dataset plus subject. The nine disputed GMDCSA-24 clips and UP-Fall pilot remain excluded. See [corrected manifest](manifest.csv) and [split](split.csv).

{table(read('types'))}

The [dataset paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC9508401/) and supplied posture convention inform the categories. The workbook inside the supplied ZIP is named Dataset details.xlsx. Worksheet rows supply light, distance in metres, angle in degrees and the occlusion check (Wingdings tick). Zero lux is grouped as night. No measured brightness threshold or inference of IR hardware. Use the new manifest for these experiments. Original reports remain intact.

## Pose availability at 8 Hz

Part 1 selection on development only, per phase. No IoU condition here. share_of_loss is the fraction of unusable skeletons in that phase attributable by count to each lighting group. Lighting is fixed per participant, so comparisons are descriptive. Night contains only subject 8.

{table(intervals(light))}

## Annotated detection at native 20 Hz

For the 35 development fall clips, match same-stem annotation TXT to PNG and align ordered PNGs against AVI timestamps by minimum mean absolute grayscale thumbnail error across possible constant offsets. All 35 favored offset zero with one extra trailing PNG. [Alignment](alignment.csv). 5,380 valid annotated frames. Use both annotation classes as person boxes and OmniFall alone for timing. Score half-open fall and fallen intervals. Each development frame counted once. Each static NCNN export used the same pose checkpoint and square input. A hit means any retained person box with IoU ≥0.50. Threshold at 0.10 once then filter the same post-NMS predictions at 0.25. No tracking. These are localization rates and do not measure unmatched false detections. no_box counts empty predictions, poor_overlap includes wrong people or insufficient localization.

Exact intervals use Clopper–Pearson treating observations as independent. Nearby frames and repeated recordings are correlated. Cluster intervals resample contributing subjects 5,000 times with seed 42 and are omitted for a single subject. Very few subjects make intervals unstable or degenerate, including all-hit and all-miss cells.

{cover('all')}

### Lighting

{cover('lighting')}

### Type

{cover('category')}

### Visibility

{cover('visibility')}

An interior, unflagged annotated person with no predicted box is the strongest available evidence of a visible miss. The workbook identifies clips with some occlusion, without severity or timing. Edge means an unflagged box reaches within one pixel of a frame boundary. Neither proves the person is out of frame. No reliable count of fully out-of-frame or heavily occluded frames can be established. The [detailed table](coverage.csv) includes both phases, lighting by type and usable pose matches.

## Selector experiment

The comparison fixes source timestamps, model at 320, 2 s history, causal features and subject eligibility. part1 uses the prior continuity selector. adaptive replays the legacy AdaptiveTracker and monitor, including recent-confirmation recovery. Neither contains dataset-specific geometry for these sources. Older pilot-only spatial regions are excluded. two_stage initializes immediately from the most confident candidate at or above 0.20. Match compatible strong candidates first. Only extend for ≤0.75 s with a weak candidate ≥0.07 when overlap ≥0.30, relative area ≥0.34 and normalized shift ≤0.35. No weak initialization. Features still require three observations over 0.55 s. Box channels use measured endpoints only.

{table(read('comparison'))}

Old retained GMDCSA endpoints that Part 1 lost, including the 58 weak and 22 short-history positives. Recovery counts refer to feature availability, not confirmed identity. [Endpoint details](loss.csv).

{table(loss)}

## Development reference only

All 11,956 eligible validation endpoints across 221 clips were retained. FallForwardS8 had no scorable windows and counts as a missed event. Every ADL clip had at least one score.

Each fold selected a general method using only its ten training subjects, maximizing mean usable-window fraction across the four dataset by positive/fallen cells. No event labels from the validation subject informed selection. This is a coverage criterion. It does not guarantee the correct person. Choices across 11 folds were {f.selector.value_counts().to_dict()}. [Fold ledger](folds.csv).

150 trees, minimum leaf 2, seed 42, 8 Hz, trailing 2 s, zero masked pose channels with box-only fallback, mirroring off. Equal total class mass with known positive types balanced across datasets, people and clips within type. Unknown positives retain ordinary clip mass. Negative interval groups weighted separately. Ignore ±0.5 s around onset in training. Fallen state kept separate. No validation trimming for the band or lack of poses. An unscorable endpoint cannot alert. A new positive run needs two successive scores ≥0.50 in the same segment within 0.25 s. One alert per continuous run. This offline convention was fixed before fitting. The live motion gate is not used.

One-to-one matching within onset − 1 s through impact + 3 s. Delays are signed seconds from onset for detected events only. Quartiles describe spread. Unknown is an audit row. Fewer than four contributors means untested. Counts and intervals are exploratory because development subjects were previously studied.

{table(intervals(read('recall')))}

### Hard negatives

An alarm anywhere in an ADL clip counts. The hit fraction here means clips with at least one false alarm. alerts_per_clip counts all alarm runs. Tags can overlap. Sit-down and lie-down include whole ADLs containing the corresponding labeled transition. [Events](events.csv) and [out-of-fold scores](oof.csv).

{table(intervals(read('false_alarms')))}

## Detector fine-tuning proposal only

Freeze the reserve. For every outer fold, start from the same original checkpoint. Use CAUCAFall training subjects only for detector updates and a subject-separated inner split for early stopping and confidence choices. Exclude all views, adjacent frames, derived crops and near duplicates of held people. Never reuse one detector trained on all development subjects across outer folds. Regenerate outer validation poses with the fold-specific detector and use inner cross-fitted poses for classifier training to avoid artificially clean in-sample features.

Audit box alignment, clipping and unlabeled bystanders. Map both action labels to person. Combine sampled lying and transition images with standing, seated, ADL and verified empty-room negatives. Add independent night subjects, camera angles, occlusion severity and frame-level visibility labels. For a pose model the boxes alone cannot supervise the 17 joints. Use a separate detector with a frozen pose estimator, or a verified box-only loss with pose supervision masked and a keypoint regression check. Compare localization, false detections, usable skeletons, event recall, delay and runtime in untouched outer groups before any deployment decision. No detector fine-tuning was run.

## Reproduction

No new package was installed in this run. The existing PyAV 19.1.0 installation was made available through PYTHONPATH for ZIP decoding. The pinned requirements are in this project and no script depends on the temporary path. Workbook parsing uses Python's XML library.

Use Python 3.13 with [requirements](requirements.txt). Run export.py, data.py, infer.py, coverage.py, candidates.py, selector.py, baseline.py and report.py serially from this directory or the project root. Requires the existing prior caches, labels and dataset ZIP. No raw media copied, no trained forest persisted. [Project file inventory](files.txt).
"""
(out/'REPORT.md').write_text(report,encoding='utf8')
paths={p.relative_to(root).as_posix() for p in out.rglob('*') if p.is_file()}
(out/'files.txt').write_text('\n'.join(sorted(paths|{'fall_reference/files.txt'}))+'\n')
