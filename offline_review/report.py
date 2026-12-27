from pathlib import Path
import pandas as pd,numpy as np,hashlib
o=Path(__file__).resolve().parent
def read(f):return pd.read_csv(o/(f+'.csv'))
def table(df):
 def fmt(v):return '—' if pd.isna(v) else f'{v:.3f}' if isinstance(v,float) else str(v).replace('|','/')
 return '\n'.join(['| '+' | '.join(df.columns)+' |','|'+'---|'*len(df.columns)]+['| '+' | '.join(map(fmt,row))+' |' for row in df.itertuples(index=False,name=None)])
m=read('metrics');folds=m[m.fold!='pooled'];pooled=m[m.fold=='pooled']
w=read('weight_search');best=w.loc[w.groupby('scope').macro_f1.idxmax()]
c=read('classes').sort_values('f1')
p=read('pair_evidence');s=read('strata');cv=folds[folds.model=='crossfit_weights']
lines=['# Activity baseline review','',
'The primary comparison uses five subject-grouped folds across 10,409 eligible development clips. No new official test predictions were made. Historical test results (62.66% accuracy, 0.3870 macro-F1, 41.72% mean recall) are vulnerable to optimism from repeated evaluation. They are unsuitable for estimating a change from this different protocol.',
'','Crossfit_weights is the primary descriptive result. The blend applied to a fold excluded that fold from weight selection, while the base models used to select those weights can have seen its subjects in their training folds. Fully nested model selection would require additional fits. The refit_all row uses weights chosen on the entire out-of-fold table and is optimistic. All weights maximize pooled macro-F1. No deployment weights were changed. See protocol.md for training choices and limitations.',
'',table(pooled),'','## Fold spread','',table(cv),'',table(cv[['accuracy','macro_f1','mean_recall']].agg(['mean','std','min','max']).rename_axis('statistic').reset_index()),'',
'Mean per-class accuracy is macro recall. Fold metrics use a fixed 31-class denominator, counting absent classes as zero. Fold standard deviation is sample SD, with only five groups. Pooled metrics give one vote per eligible source clip. No augmentation creates additional evaluation units.',
'','## Weights from development predictions','',table(best),'','The macro-F1 in the search table is measured on the selection rows. Only pooled and fold metrics above describe applied predictions.',
'','## Camera views','',table(read('views')),'','View differences can reflect class and subject mix. The subgroup comparisons below are descriptive.',
'','## Class results','',
'RELIABLE requires precision and recall at least 0.70, F1 at least 0.75, at least 50 clips and at least four subjects. UNCERTAIN covers other measured classes with at least 25 clips and four subjects. DATA-LIMITED takes precedence below either support threshold. UNTESTED means no eligible observations. These labels describe this development evaluation only. They confer no fall-alert authority.',
'',table(c.iloc[:,:7]),'','## Error review','',
'The leading confusions below are counts. CONTEXT indicates that scene, furniture, activity phase or location could help. HAND/OBJECT indicates missing hand details or object identity. DATA indicates inadequate class support. These are hypotheses. Errors with opposite movements can also arise from timing or occlusion. The skeleton-only V4 pair score compares just the two class probabilities, averaging the correct ordering rate in each direction. Below 0.65 is a flag for poor pose separation in this model. It cannot establish intrinsic inseparability. V12 and V14 already include some object information.',
'',
'For each weak class, the comparisons show the maximum and minimum recall among groups with at least ten clips. Length is measured from MP4 headers. Motion is mean resampled 3D joint path length per source second. Instability is median coefficient of variation of eight limb lengths within a clip. These three comparisons split at each class median. Low quality means fewer than 80% usable frames. Speed and jitter can affect one another, and subject or view may confound each association. Missing comparisons mean inadequate support. See strata.csv, pair_evidence.csv and confusion.csv for details.']
for _,r in c[c.status!='RELIABLE'].iterrows():
 a=r.activity;pair=p[p.actual==a]
 lines+=['',f'### {a}',f'{r.clips} clips across {r.subjects} subjects. F1 {r.f1:.3f}. Leading errors include '+str(r.top_confusions).replace(' | ','. ')+'.']
 if len(pair):
  q=pair.iloc[0]
  lines.append(f'Against {q.alternative}, pose-only pair accuracy was {q.pose_pair_balanced_accuracy:.1%} and ensemble pair accuracy was {q.ensemble_pair_balanced_accuracy:.1%}. '+('The skeleton model separated this pair poorly.' if q.weak_pose_separation else 'The two-way result alone does not support claiming the classes are inseparable.'))
 if r.clips<50 or r.subjects<=5:lines.append('Limited support makes the estimate sensitive to individual recordings or subjects.')
 for key in ['camera','length','quality','motion','instability']:
  g=s[(s.activity==a)&(s.factor==key)&(s.clips>=10)].sort_values('recall')
  if len(g)>1:
   u,v=g.iloc[0],g.iloc[-1];lines.append(f'{key.capitalize()} groups ranged from {u.recall:.1%} ({u.group}, n={u.clips}) to {v.recall:.1%} ({v.group}, n={v.clips}).')
  else:lines.append(f'{key.capitalize()} comparison has insufficient support.')
lines+=['','## Exclusions','',table(read('excluded')),'','108 development and 73 official-test clips had fewer than ten usable frames. An activity recognizer should abstain on insufficient input. It must never hold up an alert.','',
'See safety.md for A5, A4, the hard-negative challenge and Job B. No A6 experiments, model deployment or integration were performed.']
(o/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
files=sorted(f for f in o.rglob('*') if f.is_file() and f.name!='files.txt')
(o/'files.txt').write_text('\n'.join([str(f.relative_to(o.parent)) for f in files]+['offline_review/files.txt'])+'\n')
print(table(pooled));print(table(best))
