from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import binomtest
out=Path(__file__).resolve().parent
def read(s):return pd.read_csv(out/(s+'.csv'))
def table(d):
 return '\n'.join(['| '+' | '.join(map(str,d.columns))+' |','|'+'---|'*len(d.columns)]+['| '+' | '.join(str(i).replace('|','/') for i in row)+' |' for row in d.round(3).fillna('—').values.tolist()])
def pretty(d):
 d=d.copy()
 d['count']=[f'{i.numerator}/{i.denominator}' for i in d.itertuples()]
 d['%']=100*d.rate
 for a,b,label in [('low95','high95','95% exact'),('subject_low','subject_high','95% by subject')]:
  d[label]=[f'{100*l:.1f}–{100*h:.1f}' if np.isfinite(l) else '—' for l,h in zip(d[a],d[b])]
 return d.drop(columns=['numerator','denominator','rate','low95','high95','subject_low','subject_high'])
def proposal(t):
 d=read('toyota_inventory')
 d['short']=d.seconds<=2
 d['hours']=d.seconds/3600
 d['potential_hours']=(d.seconds-2).clip(lower=0)/3600
 six=d.activity.isin('Sitdown Getup Laydown Walk Enter Leave'.split())
 rows=[]
 for p,a in [('all test',d[d.partition=='test']),('six test',d[(d.partition=='test')&six]),('six development',d[(d.partition=='development')&six])]:
  for s in [480,640]:
   rate=t[(t.name=='overall')&(t['size']==s)]['mean'].iloc[0]
   h=rate*a.samples8.sum()/3600000
   rows.append(dict(scope=p,size=s,clips=len(a),seconds=a.seconds.sum(),hours=a.hours.sum(),short=a.short.sum(),samples=a.samples8.sum(),estimate_hours=h,budget_hours=h*1.3))
 pd.DataFrame(rows).to_csv(out/'toyota_plan.csv',index=False)
 a=d[d.partition=='test']
 dd=pd.crosstab(a.activity,a.camera)
 dd['clips']=dd.sum(axis=1);dd['hours']=a.groupby('activity').hours.sum();dd['short']=a.groupby('activity').short.sum()
 dd.loc['Total']=dd.sum()
 for col in dd.columns:
  if col!='hours':dd[col]=dd[col].astype(int)
 return f"""# Toyota Smarthome proposal · approval pending

Only RGB filenames and container metadata were read. No Toyota pose extraction, training or evaluation. Use the official cross-subject test participants 02, 10, 11, 14, 16, 18 and 20. All 31 classes at each of 480 and 640 require fresh YOLO poses. The source is the RGB directory, including 79 test videos absent from the prior skeleton metadata. Repeated views count as camera-hours and correlated clips, not independent episodes. Historic activity work has inspected this split. Freeze all alert policies before testing.

{table(dd.reset_index())}

Short means ≤2 seconds. Total test duration is {a.hours.sum():.3f} camera-hours, with at most {a.potential_hours.sum():.3f} hours after the initial window per clip before pose losses. Reset state at clip boundaries. Do not call unscorable clips successful negatives. Report raw hours, eligible hours, actual scored hours, unreachable confirmations and missing poses separately. Do not concatenate unrelated clips.

## Options and cost

{table(pd.DataFrame(rows))}

The six-class option includes every test clip of Sitdown, Getup, Laydown, Walk, Enter and Leave. It prioritizes posture transitions but misses long sedentary activity. Full testing would be more informative about background false alerts. Wall time is projected from this PC's measured mean per-frame latency at 8 sampled frames/s, with a 30% planning allowance in budget_hours. Toyota decoding costs, I/O and system load can differ. Each resolution needs its own run.

1. Freeze a size and policy from the development grid first. Fit a development-only fall reference. Include the separate fallen-state forest if required. No Toyota test data for selection.
2. Separately train an otherwise identical augmented arm using only Toyota 03, 04, 06, 07, 09, 12, 13, 15, 17, 19, 25. Start with the six classes. Keep camera views together by participant, preserve the fall positives and balance negative mass across sources and subjects. No Toyota subject overlap. Check fall sensitivity with outer development folds before either arm sees the Toyota test set.
3. After approval, evaluate the frozen arms on the same test clips once. Every alert is false. Report by class and camera, alert counts, affected clips, alerts per clip, alerts per camera-hour and per monitored hour. Use exact 95% Clopper–Pearson intervals on affected fractions and exact 95% Poisson count intervals divided by exposure for rates. Supplement with participant-cluster intervals because cameras overlap, and flag tiny classes. A subset run spends those test examples. Do not tune on them before extending coverage.
"""
def build():
 rec=read('recall');fa=read('false_alarms');cov=read('coverage');t=read('timing');s=read('sweep')
 (out/'TOYOTA_PROPOSAL.md').write_text(proposal(t),encoding='utf8')
 candidates=[]
 for size,g in s.groupby('size'):
  for label,v in [('reference',g.query('confirmation==0 and consecutive==2 and threshold==0.5')),('highest recall under sit limit',g[g.under5]),('lowest alarm count at ≥70% recall',g[g.recall>=.7]),('highest recall with confirmation',g[g.confirmation>0])]:
   if v.empty:continue
   order=['alarm_clips','hits','median'] if label.startswith('lowest') else ['hits','alarm_clips','median']
   i=v.sort_values(order,ascending=[order[0]!='hits',order[1]!='hits',True]).iloc[0].to_dict()
   i['illustration']=label;candidates.append(i)
 ex=pd.DataFrame(candidates)
 ex.to_csv(out/'candidates.csv',index=False)
 cp=[]
 for (size,hold),g in s.groupby(['size','confirmation']):
  v=g[g.under5].sort_values(['hits','alarm_clips','median'],ascending=[False,True,True])
  if len(v):
   a=v.iloc[0]
   cp.append(dict(size=size,hold=hold,passing=len(v),tried=len(g),threshold=a.threshold,windows=int(a.consecutive),sit_clips=int(a.sit_down),hits=int(a.hits),cost_pp=a.cost_pp,median_s=a['median']))
 pd.DataFrame(cp).to_csv(out/'sit_summary.csv',index=False)
 report=f"""# Resolution and operating-point study

**Main finding.** At the reference settings, 640 caught two more falls than 480 and raised alarms on five fewer normal clips. Median processing increased from 64.6 to 91.7 ms. At 640, 4.1% of measured frames exceeded the 125 ms budget. The two additional detections are a small difference on a shared development sample.

**Sitting-down constraint.** Of 108 policies without confirmation, 37 met the observed limit. The most sensitive passing 480 policy missed five more events than its reference. At 640 the cost was eleven events. A two-second continuous confirmation retained at most 17/105 detections. Three seconds retained at most 4/105 and five retained none. Short remaining footage, score interruptions and the unchanged deadline can all prevent a match. Treat the confirmation results as specific to this rule.

Development only. 221 clips from 11 people, 105 falls and 116 ADL clips. No reserve 2, 6 or 9 from CAUCAFall. No UP-Fall pilot, disputed clips or mirroring. Resolution is the NCNN model's square input size. All three runs use candidate confidence ≥0.10, new-track confidence ≥0.20 and the same two-stage association. Old 0.07 runs are outside this comparison. All 15,492 frames per size use identical timestamp indices.

## Event recall and delay

Reference operating point is score ≥0.50 on two consecutive windows, no confirmation. One alert per above-threshold run. Missing scores, a different segment or a gap over 0.25 s reset the run. Each clip has at most one target. Match the first alert in [onset − 1 s, impact + 3 s]. Delays in seconds relative to onset cover matched events only. p25 and p75 show spread. Unknown is included in aggregate recall and shown for auditing. Types with fewer than four people remain untested regardless of point estimate.

{table(pretty(rec.sort_values(['name','size'])))}

95% intervals use exact binomial limits and a separate subject bootstrap with 5,000 resamples. The first treats clips or frames as independent. The second is unavailable for one contributor and can collapse with tiny samples. These are exploratory development comparisons with repeated views and overlapping training sets.

## Usable skeletons after association

A measured selection must pass the existing torso and keypoint confidence checks. No box fallback or interpolation counts toward this measure. Phases use half-open pinned intervals, and only clips with that phase contribute. Frame counts do not verify identity.

{table(pretty(cov.sort_values(['phase','name','size'])))}

## False alarms on normal activity

Count is clips with ≥1 alarm / all clips of the type. alerts is total alert runs. per_clip counts repeats. Whole-clip activity tags and labeled transitions can overlap. All 116 clips stay in the denominator.

{table(pretty(fa.sort_values(['name','size'])))}

## CPU latency

Intel Core i7-12800H, NCNN CPU, no GPU. Same 13 development clips cover all subjects and fall types. Timed during single-frame replay after 2 s warm-up, including advancing and decoding the video, model inference, association, rolling features, forest scoring when available and the alert decision. Excludes model loading, camera capture, display, archive setup, saving and any optional second forest. Replayed scores were checked against cached predictions. Values are milliseconds, over125 is the fraction above the 8 Hz processing budget. Small type samples are timing examples only.

{table(t.sort_values(['name','size']))}

## Empty-frame diagnostic

{table(read('empty'))}

Count raw post-NMS person boxes at ≥0.10 before tracking. Rate and exact Poisson limits per 1,000 frames. Only 12 manually screened boundary frames from three clips in one GMDCSA-24 room. Zero-based 8 Hz samples 0–6 of FALL_66, 0–1 of FALL_78 and 0–2 of ADL4_17. Correlated frames mean even these limits can be optimistic. No synthetic backgrounds. [Boundary review](boundary.jpg).

## Operating points, no choice applied

Sweep the two highest reference recalls, breaking ties with fewer affected ADLs then smaller size. Fall score 0.10–0.95 by 0.05, 1–3 consecutive windows, confirmation off or 2/3/5 s. For confirmation, the first following fallen score ≥0.50 must arrive within 1 s and stay ≥0.50 for the full duration on the same segment. No backdating. Incomplete clips and alerts outside the match interval can reduce recall. The original reference lacked a fallen score, so a separate 150-tree binary state forest uses fallen vs all other usable nonignored labels with balanced class, subject and clip weights, fitted only on each training fold.

{table(ex[['size','illustration','threshold','consecutive','confirmation','hits','alarm_clips','sit_down','median','cost_pp']])}

### Observed sitting-down limit

At most 1/29 meets the strict under-5% sample criterion. Even 0/29 has an exact two-sided 95% upper limit of {binomtest(0,29).proportion_ci().high:.1%}. For 1/29 the upper limit is {binomtest(1,29).proportion_ci().high:.1%}. No setting demonstrates a population rate below 5%. The table shows a maximum-recall example per duration, with fewer affected ADLs then shorter median delay breaking ties. Cost in percentage points is relative to the same-size reference. Negative cost means an increase. Testing many policies on the same people creates selection optimism.

{table(pd.DataFrame(cp))}

[Every setting](sweep.csv) · [All passing settings](under5.csv) · [Alarms by activity for each setting](sweep_types.csv) · [Toyota proposal](TOYOTA_PROPOSAL.md) · [Unchanged fine-tuning proposal](../fall_reference/REPORT.md)

## Reproduction

Run poses.py, study.py, sweep.py and report.py serially. inventory.py reads Toyota headers for the proposal. review.py and empty_check.py produced contact sheets. The reference requirements and original media are needed. Training uses 150 trees, minimum leaf 2 and seed 42. Leave one subject out, 8 Hz, 2 s trailing windows, ignore ±0.5 s around onset for training only, existing fall-type weights, box fallback and masks. No labels enter inference. No forest is persisted. [File inventory](files.txt).
"""
 (out/'REPORT.md').write_text(report,encoding='utf8')
 paths={p.relative_to(out.parent).as_posix() for p in out.rglob('*') if p.is_file()}
 (out/'files.txt').write_text('\n'.join(sorted(paths|{'resolution_study/files.txt'}))+'\n')
if __name__=='__main__':build()
