"""Build the Part 1 audit report from small offline tables."""
import pandas as pd,numpy as np
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parent
def read(name):return pd.read_csv(out/(name+'.csv'))
def pct(x):return f'{100*x:.1f}%' if pd.notna(x) else '—'
def ci(v,a,b):return pct(v)+(f' [{pct(a)}, {pct(b)}]' if pd.notna(a) else '')
def table(d):
 return '\n'.join(['| '+' | '.join(map(str,d.columns))+' |','|'+'---|'*len(d.columns)]+['| '+' | '.join(str(i).replace('|','/') for i in r)+' |' for r in d.fillna('—').values.tolist()])
a=read('controls_ci')
a['Correct and exact 95% CI']=[f'{r.correct}/{r.n} '+ci(r.accuracy,r.low95,r.high95) for r in a.itertuples()]
q=read('quality');m=read('motion');c=read('coverage');w=read('counts')
p=read('onset_summary')
x=read('windows')
g=read('manifest')
lost=read('lost')
c['Person % [95%]']=[ci(r.det_rate,r.det_low,r.det_high) for r in c.itertuples()]
c['Skeleton % [95%]']=[ci(r.pose_rate,r.pose_low,r.pose_high) for r in c.itertuples()]
c=c[['dataset','category','phase','clips','subjects','frames','Person % [95%]','Skeleton % [95%]','box_only','interpolated','jump','hz']]
u=pd.read_csv(root/'omnifall_labels/up_fall.csv')
picks=u[u.path.str.contains('^Subject[2-9]/Activity[1-5]/')].drop_duplicates('path').copy()
picks['zip']=picks.path.str.split('/').str[-1]+'.zip'
picks['priority']=np.where(picks.path.str.contains('/Activity5/'),'first','second')
assert len(picks)==240
picks[['priority','zip','subject','cam','path']].sort_values(['priority','path']).to_csv(out/'suggested_downloads.csv',index=False)
def windows(band):
 r=w[(w.band==band)&(w.dataset!='UP-Fall')].copy()
 r['W/C/S']=[f'{i.n}/{i.clips}/{i.subjects}' for i in r.itertuples()]
 t=r.pivot(index=['dataset','category'],columns='label',values='W/C/S')
 t['Positive with features']=r[r.label=='positive'].set_index(['dataset','category']).apply(lambda i:f'{i.with_box}/{i.usable_clips}/{i.usable_subjects}'+(' UNTESTED' if i.usable_subjects<4 else ''),axis=1)
 return table(t.reset_index())
def bias(ds):
 r=p[(p.dataset==ds)&(p.category=='ALL')].iloc[0]
 return f"{ds} has {r.estimated}/{r.clips} estimates. Mean {r['mean']:+.2f} s, SD {r.sd:.2f} s, median {r['median']:+.2f} s, subject bootstrap interval [{r.low:+.2f}, {r.high:+.2f}] s."
def losses():
 a=lost[(lost.phase=='fall')&(lost.hz==8)]
 return a.groupby('dataset').key.nunique().to_dict()
def ids():
 return q[q.hz==8].groupby('dataset').agg(clips=('key','size'),frames=('n','sum'),box_only=('box_only','sum'),interpolated=('interpolated','sum'),jump_flags=('jump','sum'),reacquired_clips=('segments',lambda v:sum(v>1))).reset_index()
C='CAUCAFall'
G='GMDCSA24'
report=f"""# Part 1 · Offline fall data audit

**Scope** — Preparation and evaluator checks only. No fitting, cross-validation scoring, mirroring, live changes or integration. No activity prediction can gate a fall alert. These are data coverage statistics, not fall detector performance.

## 1A · Prior activity probe and hard negatives

A4 used a small Toyota Smarthome subset. Six random eligible clips per class per development subject (3, 9, 12, 15, 17, 25), 216 attempted. Two Laydown clips lacked enough COCO input, leaving **214 training examples** for the primary six-way balanced ExtraTrees model (250 trees, minimum leaf 2, seed 42). It used hip-relative, torso-scaled COCO-17 coordinates and motion summaries over normalized time, with a joint mask. A4 refitted on the usable subset after the A5 leave-one-subject-out check. No fall clips trained this classifier. The larger A6a comparison is pending approval.

A5 counts abstentions as errors. Native 3D and 2D use Smarthome joints. Mapped 2D tests the native 2D classifier on converted YOLO joints. Exact Clopper–Pearson intervals assume independent clips. Only six people contributed, so repeated recordings make those intervals optimistic for new people.

{table(a.pivot(index='activity',columns='mode',values='Correct and exact 95% CI').reset_index())}

The original GMDCSA-24 challenge measured clips with at least one alert. These are the previous observations on 32 clips across four people, with the same independence limitation. New CAUCAFall kneeling and hopping clips appear in the inventory only for this dry run.

{table(pd.read_csv(root/'offline_review/challenge.csv')[['tag','clips','subjects','clips_with_alerts','low95','high95']].round(4))}

**Why windows disappeared.** Of 117 lost positives, 112 had no retained endpoint, two had fewer than three observations and three covered less than 0.55 s. All 332 fallen losses lacked an endpoint, compared with 139 of 151 lost negatives. The earlier tracker filtered incomplete skeletons before caching. Its missing endpoints cannot distinguish failed person detection from rejected poses. [Loss details](old_loss.csv).

The new causal feature vector adds box aspect, height/image height, center x and y normalized by frame dimensions, peak downward center speed in image heights/s, and flags for unavailable pose vector and endpoint. When the pose vector is unavailable its channels are zero placeholders with an explicit mask. Box recovery requires a measured endpoint, at least three same-segment observations spanning 0.55 s, and excludes interpolations using later frames. The 15 temporal pose features keep their existing definition. The table pairs identical clip and endpoint times. Only fallback_gain isolates the additional windows from boxes under the new selector. The change from original to new_pose also includes selection changes.

{table(read('recovery'))}

**Coverage regression.** The new selector plus box features retains 463/640 positives versus 523/640 before, and 965/1,476 fallen versus 1,144/1,476. Of the 80 previously usable positives now lost, 58 have a best candidate below 0.20 and 22 lack sufficient same-segment history. For the 234 fallen losses the split is 182 and 52. The prior tracker could use a candidate down to 0.07 near a recently confirmed person. The offline selector logs these candidates but requires 0.20 for selection. Do not replace the live tracker on this evidence. Check continuity of weak candidates against independently verified identities first.

offline_review/ contains 422 files, 19,254,062 bytes at audit time. Suggested .gitignore additions only, retaining scripts and summary reports. The old fall_prep.py writer remains unchanged and would regenerate the obsolete challenge column if run directly.

```gitignore
/offline_review/poses/
/offline_review/*.npz
/offline_review/oof.csv
/offline_review/fall_windows.csv
/part1/poses/
/part1/features.npz
/part1/windows.csv
```

## 1B · Inputs

| Source | Present views | Included | Counted subjects | Fall views included | ADL | Camera IDs |
|---|---:|---:|---:|---:|---:|---|
| GMDCSA-24 |160|151|4|70 of 79|81|1|
| CAUCAFall |100|100|10|50|50|1|
| UP-Fall pilot |2|2 pilot only|0|2 views of one trial|0|1 and 2|
| Pool |260|251|14|120|131| |

Nine held GMDCSA-24 clips stay out. The two UP-Fall archives each passed CRC, with 195 timestamped frames spanning 9.880677 s. 1,116 other pinned paths lack local media. Neither pilot camera contributes to pooled counts, weights, or folds.

The 8,326,349,365-byte CAUCAFall archive passed CRC. 100 AVI, 20,001 PNG, 20,099 TXT, 8 JPEG, one XLSX. All 100 AVI streams decoded at 720 × 480 and 20 fps by presentation time, 4.30–14.60 s each, 993.85 s total. No corrupt streams or unmatched paths in either direction. Matching uses unique video stems across the archive and OmniFall layouts. [Folders](folders.csv) · [Streams and workbook lighting](inventory.csv) · [Pinned revision and checksums](../omnifall_labels/PROVENANCE.md).

## 1C · Tags and timing

The [manifest](manifest.csv) preserves original paths and descriptions. Forward, backwards and both side folders use the approved standing convention. Left and right share sideways. Fall sitting stays separate for audit, with both fields unknown and ordinary positive mass outside type balancing. GMDCSA uses the existing reviewed tags. Only pinned OmniFall times are used.

The first 0.625 s needs five usable poses spanning at least 0.49 s in one segment. Reject a baseline spanning over 10° or 5% of median body height. After baseline, require ≥15° torso change or ≥10% of baseline box height in hip displacement for at least 0.5 s, same segment, no missing poses and gaps ≤0.20 s. Time is first deviation, not confirmation. Pre-fall walking or bending can trigger earlier than falling. A missing estimate is never replaced by a label.

Positive offset means the label precedes measured motion. {bias(C)} {bias(G)} Subject-cluster percentile intervals use 5,000 resamples and seed 42. No interval with fewer than two contributing subjects. Selection of stable baselines can bias these estimates. See [all outcomes](motion.csv), [histogram](histogram.png) and [bins](histogram.csv).

{table(p.round(3))}

No consistent early or late CAUCAFall bias is established. Its interval includes zero and only 12/50 estimates survived. Of the other 38, 28 had a moving baseline, seven lacked baseline poses, one changed segment during baseline and two lacked sustained motion. GMDCSA labels precede measured motion by 0.17 s on average among 44 estimated clips, based on only four subjects. Keep original times.

**Review flags** include annotation gaps or overlaps exceeding 50 ms, absent fallen states, onset during baseline and absolute motion offsets over one second. These are review prompts. No relabeling or extra exclusions. Review CAUCAFall backward S1 and S4 especially because following labels 6 and 5 count outside fallen. Forward S2 has a 0.20 s overlap. Phase audits respect each interval independently. End-time counts prioritize ignore, then falling, then fallen.

{table(m[m.review.notna()][['key','start','end','offset','review']].round(3))}

CAUCAFall has one upper-corner view. Workbook entries specify natural light for 1–4, artificial for 5, 7, 9, 10 and zero lux for 6, 8. Lighting is confounded with subject. GMDCSA uses one labeled view ID across scenarios, which does not establish one camera geometry. UP-Fall has paired views of the same motion. Perspective changes apparent tilt, drop and box aspect. Check coverage by source and reserve unseen views before claiming transfer. Mean sampled grayscale intensity in quality.csv is descriptive, not a lux estimate.
"""
report+=f"""
## 1D · Pose coverage

One NPZ per clip, indexed in [files.txt](files.txt). NCNN YOLO11n-Pose 320 used the first frame at or after each target timestamp. Each rate has independent selection on its own sequence. Each NPZ stores source seconds (t), xyxy pixel boxes (b), COCO-17 pixel x/y/confidence (k), confidence (c), pose_missing, interpolated, segment, jump, candidate, best_conf and count with suffix 8 or 5, plus subject, dimensions and mean intensity. The subject field is the source participant ID, not verified frame identity.

Candidates down to 0.07 are logged. Selection requires 0.20 and ranks confidence times square root of area penalized by center distance and scale change relative to the preceding selection. No tracker ID or fixed region is used. Bracketed gaps up to 0.75 s allow box interpolation only. An apparent jump beyond 0.6 prior box diagonals starts another segment. A usable pose requires five joints at confidence 0.25 or better including a shoulder and hip and valid torso geometry under live_fall.pose_sample.

**True identity switches are unmeasured.** There are no verified frame-level person identities in these timing labels. Jump flags can be fast motion, and reacquisition can select a bystander. [Quality per clip](quality.csv) counts the proxies. [All missing timestamps](lost.csv) lists the highest-confidence candidate and box, or explicitly indicates none at the logging floor. Missing during fall at 8 Hz by affected clip count is {losses()}. Interpolation never counts as detection. Frames with a measured person but unusable skeleton are box_only. Rates pool frames within half-open intervals. Intervals in brackets resample subjects, not frames. Pilot rates are descriptive only.

{table(ids())}

### 8 Hz by phase

{table(c[c.hz==8].drop(columns='hz'))}

[5 Hz and 8 Hz with raw counts and uncertainty](coverage.csv)

## 1E · Window retention and dry run

Trailing 2 s at nominal 8 Hz, measured endpoint ≥2 s, no padding. Ignore takes precedence within the inclusive band. Positive requires end ≥ onset + 0.5 s and ≤ fall end. Fallen uses label 2. Remaining endpoints are negative. These are training labels only. Validation and reserved timelines retain all windows. W/C/S means windows, contributing clips and distinct people. The final column applies feature eligibility. Fewer than four subjects means UNTESTED. These are exhaustive inventory counts, not independent samples.

### ±0.5 s

{windows(.5)}

### ±1.0 s

{windows(1)}

[All labels with feature availability including pilot separately](counts.csv) · [Every episode at 0.5](episodes_0.5.csv) · [Every episode at 1.0](episodes_1.csv)

Negative interval labels and whole-clip description tags have different meanings. Clip tags do not establish action times and can overlap interval labels. Keep them for challenge evaluation. No timestamps were invented.

{table(read('negative_groups'))}

### Proposed split only

Reserve CAUCAFall 2, 6 and 9 together as a final group covering three recorded light settings, excluding them from all weighting and tuning. Their data quality was audited here. They are not a blind external dataset. GMDCSA has already been explored extensively. Each development row below would be the validation group once with the other ten used for training. The two pilot cameras stay together outside every split. No model selection or validation scoring was run.

{table(read('folds'))}

The [dry run](dry_run.csv) uses the existing Job B feature, label and weighting functions in an offline adapter. It checks finite feature matrices, training-only class mass, unknown positive weight, subject separation and untouched validation rows. No fit step exists in the adapter. The live forest and monitor were exercised read-only on cached measured poses using the offline selection policy. The event matching smoke check verifies one-to-one matching in [onset − 1 s, fall end + 3 s], per-type hit fractions and clip/subject counts, signed onset delay and exact 95% intervals for the fraction of ADL clips with an alert. No scores are reported. It does not test the full live tracker or prove real-world reliability.

### Acquisition priorities

CAUCAFall forward is also fragile. Only four of ten subjects contribute usable positives under the narrower band, 30/92 windows. Review visibility and acquisition gaps before treating the directional folders as adequate coverage.

1. Bed has ten clips across two people, nine from one person. Chair has two clips across two people. Elevated standing has one clip for one person. The proposed reserve contains none of these known types. Target at least eight additional distinct people per type with at least two episodes each and reserve at least four independent people per rare type for future testing. Use existing labeled, padded and supervised footage only. Do not attempt falls at home or on stairs.
2. For UP-Fall, prioritize the 48 Activity 5 archives for subjects 2–9, trials 1–3, both cameras. The empty-chair scenario needs its own starting-posture check before pooling it with falls from seated. Then consider Activities 1–4 for those subjects, 192 archives. [Exact candidate filenames](suggested_downloads.csv) come from the pinned path stems, without assuming remote availability. None counted as present. These downloads do not fill bed or elevated gaps.
3. Keep the ten CAUCAFall sitting clips and ten GMDCSA unknowns out of type balancing. Add independent ADL subjects and longer normal sequences in each view, particularly kneeling, hopping, sleep and push-ups.

### Reproduction and boundaries

Run inventory.py, extract.py, audit.py and report.py in order with Python 3.13 and the project dependencies. The archive reader used PyAV 19.1.0 in a temporary dependency directory outside the repository. followups.py reads the prior offline outputs and regenerates the control intervals, loss breakdown and corrected challenge table. Never rerun the historical training jobs to regenerate this report. [File inventory](files.txt) lists project changes. No Git commit, push, training or Part 2.
"""
(out/'REPORT.md').write_text(report,encoding='utf8')
files=['offline_review/challenge.csv','offline_review/safety.md','omnifall_labels/CAUCAFall.csv','omnifall_labels/PROVENANCE.md']
files+=sorted({p.relative_to(root).as_posix() for p in out.rglob('*') if p.is_file()}|{'part1/files.txt'})
(out/'files.txt').write_text('\n'.join(files)+'\n')

