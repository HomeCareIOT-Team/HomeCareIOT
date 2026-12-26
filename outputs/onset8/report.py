"""Build plots and descriptive summaries from the fresh pose extraction."""
import csv,json
from pathlib import Path
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
def read(path):return list(csv.DictReader(path.open(encoding='utf-8-sig')))
def save(name,rows):
 with (P/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def main():
 rows=read(P/'onsets.csv');inventory=read(ROOT/'outputs/fall_type_inventory/definition_review/clips.csv')
 clear=[r for r in rows if r['held']=='False'];assert len(clear)==70
 types=list(dict.fromkeys(r['fall_type'] for r in clear))
 stats=[]
 fig,axes=plt.subplots(4,2,figsize=(12,12));bins=np.arange(-4.5,2.01,.25)
 for ax,name in zip(axes.flat,['overall']+types):
  group=clear if name=='overall' else [r for r in clear if r['fall_type']==name]
  valid=[r for r in group if r['status']=='estimated'];x=np.array([float(r['delta']) for r in valid])
  st=dict(fall_type=name,clips=len(group),estimated=len(x),unresolved=len(group)-len(x),subjects=len({r['subject'] for r in valid}),mean_s=float(x.mean()) if len(x) else '',sd_s=float(x.std()) if len(x) else '',median_s=float(np.median(x)) if len(x) else '',min_s=float(x.min()) if len(x) else '',max_s=float(x.max()) if len(x) else '',positive=int((x>0).sum()),negative=int((x<0).sum()))
  stats.append(st)
  ax.hist(x,bins=bins,color='#237e91',edgecolor='white');ax.axvline(0,color='#b94120',ls='--')
  ax.set_title(name+'  |  '+str(len(x))+'/'+str(len(group))+' estimates',fontsize=10)
  ax.set_xlabel('Pose onset minus OmniFall start (s)');ax.set_ylabel('Clips');ax.grid(axis='y',alpha=.2)
 fig.suptitle('Fresh 8 Hz pose audit — interval-clear clips only');fig.tight_layout();fig.savefig(P/'histograms.png',dpi=140);plt.close(fig)
 save('statistics.csv',stats)
 comparison=[]
 for r in rows:
  if r['held']!='True':continue
  original=next(v for v in inventory if v['video_id']==r['video_id']);d=np.load(P/(r['merged_id']+'.npz'))
  local=json.loads(original['local_fall_intervals']);fall=json.loads(original['fall_intervals']);fallen=json.loads(original['fallen_intervals'])
  onset=float(r['onset']) if r['status']=='estimated' else None
  ls=local[0][0];fs=fall[0][0]
  winner='unresolved' if onset is None else ('tie' if abs(abs(onset-ls)-abs(onset-fs))<1e-6 else ('local' if abs(onset-ls)<abs(onset-fs) else 'OmniFall'))
  comparison.append(dict(video_id=r['video_id'],merged_id=r['merged_id'],status=r['status'],motion_onset=onset,local_start=ls,omnifall_start=fs,local_distance=abs(onset-ls) if onset is not None else '',omnifall_distance=abs(onset-fs) if onset is not None else '',closer=winner))
  fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True)
  for ax,feature,label in zip(axes,['hip','angle'],['Hip y / image height (downward positive)','Torso angle from vertical (degrees)']):
   ax.plot(d['time'],d[feature],'.-',color='#153950',lw=1)
   for a,b in local:ax.axvspan(a,b,facecolor='none',edgecolor='#b65b14',hatch='///',alpha=.4,label='Local falling');ax.axvline(a,color='#b65b14',ls='--')
   for a,b in fall:ax.axvspan(a,b,color='#1c98b3',alpha=.22,label='OmniFall fall');ax.axvline(a,color='#1c98b3',ls='--')
   for a,b in fallen:ax.axvspan(a,b,color='#6da952',alpha=.18,label='OmniFall fallen')
   ax.axvspan(0,.625,color='gray',alpha=.15,label='Baseline')
   if onset is not None:ax.axvline(onset,color='#b12162',lw=2,label='Pose onset')
   ax.set_ylabel(label);ax.grid(alpha=.15)
  axes[0].legend(fontsize=8,ncol=3);axes[1].set_xlabel('Seconds from first frame')
  fig.suptitle(r['video_id']+' | '+r['status']+' | closer: '+winner);fig.tight_layout();fig.savefig(P/(r['merged_id']+'.png'),dpi=140);plt.close(fig)
 save('held_start_comparison.csv',comparison)
 holds=[r for r in inventory if r['interval_review_required']=='True'];assert len(holds)==9
 save('held_clips.csv',[dict(video_id=r['video_id'],subject=r['subject'],fall_type=r['fall_type'],reason=('Local and OmniFall starts differ by more than 1 s' if r['review_category']=='b_start_disagreement' else {'Subject_2/Fall/03':'OmniFall contains no fall/fallen interval despite the local fall label; start posture also unspecified','Subject_2/Fall/10':'Two local fall intervals versus one OmniFall event; conflicting direction order','Subject_4/Fall/15':'Local fall interval absent'}[r['video_id']]),training_eligible=False,testing_eligible=False) for r in holds])
 print(stats);print(comparison);print(Counter(r['status'] for r in clear))

if __name__=='__main__':main()
