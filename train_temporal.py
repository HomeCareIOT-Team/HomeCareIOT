"""Subject-grouped development evaluation of a weakly supervised temporal forest."""
import csv
import json
from pathlib import Path
from itertools import combinations
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from live_fall import LiveFallMonitor, pose_sample
from temporal_forest import State,NAMES
from export_live_forest import export_model

OUT=Path('outputs/temporal_audit')
GRID=np.arange(.05,1,.05)
# Approximate visual onsets from MISSES.md, used solely for timing diagnostics.
ONSETS={'09':1.,'25':1.7,'31':7.3,'34':10.,'48':1.3,'51':1.3,'53':1.3,'58':1.3,'63':1.7,'71':2.}

def load(row):
    d=json.loads((OUT/(row['clip']+'.json')).read_text())
    mon=LiveFallMonitor()
    states={}
    events=[]
    for n,t,people in d['frames']:
        mon.prune(t)
        for k,c,b,xy,pc in people:
            s=pose_sample(b,xy,pc,d['height'],t)
            if k is None or s is None: continue
            old=mon.reconnect(k,s,c,len(people)==1)
            if old in states: states[k]=states.pop(old)
            _,rule,_=mon.update(k,s,c)
            if k not in mon.tracks or mon.tracks[k].last_seen!=t: continue
            if k not in states or t-states[k][0].last_seen>2.5:
                states[k]=State(),len(events)
            state,identity=states[k]
            x,motion,still=state.step(s)
            events.append((identity,s,x,motion,still,rule))
    return dict(name=row['clip'],subject=row['subject'],y=int(row['clip'].startswith('FALL')),
                duration=d['duration'],events=events)

def fit(clips):
    xx,yy,weights=[],[],[]
    for clip in clips:
        # Weak labels apply only to candidate transitions, never to every frame.
        xs=[x for _,_,x,m,_,_ in clip['events'] if m]
        for x in xs:
            xx.append(x)
            yy.append(clip['y'])
            weights.append(1/len(xs))
    if len(set(yy))!=2: raise ValueError('Need candidate transitions in both classes')
    return RandomForestClassifier(n_estimators=150,min_samples_leaf=2,class_weight='balanced',
        random_state=42,n_jobs=1).fit(xx,yy,sample_weight=weights)

def score(model,clips):
    xs=[x for c in clips for _,_,x,_,_,_ in c['events'] if x is not None]
    it=iter(model.predict_proba(xs)[:,1])
    return [(c,[next(it) if x is not None else None for _,_,x,_,_,_ in c['events']]) for c in clips]

def predict(item,threshold):
    c,scores=item
    states={}
    alerts=[]
    for (k,s,x,m,still,rule),p in zip(c['events'],scores):
        if p is None: continue
        state=states.setdefault(k,State())
        if state.decide(s.t,p,m,still,s.upright,threshold,rule): alerts.append(s.t)
    return alerts

def metrics(items,threshold):
    y=np.array([c['y'] for c,_ in items])
    p=np.array([bool(predict(item,threshold)) for item in items])
    tp=sum(p & (y==1))
    return tp/sum(y),tp/max(sum(p),1),sum(p & (y==0))

def choose(items):
    # Favor precision at >=90% recall. If unreachable maximize F2.
    def rank(t):
        r,p,fp=metrics(items,t)
        return (r>=.9, p if r>=.9 else 5*r*p/max(4*p+r,1e-8),-fp,t)
    return max(GRID,key=rank)

def save(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def main():
    rows=list(csv.DictReader((OUT/'subjects.csv').open()))
    assert len(rows)==len({r['sha256'] for r in rows})==160 and all(r['subject'] for r in rows)
    clips=[load(r) for r in rows]
    groups=sorted(set(c['subject'] for c in clips))
    assert len(groups)==4
    def subset(gs): return [c for c in clips if c['subject'] in gs]
    models={g:fit(subset(g)) for n in [2,3] for g in combinations(groups,n)}
    def cross(gs):
        return [item for test in gs for item in score(models[tuple(g for g in gs if g!=test)],subset([test]))]
    result=[]
    for test in groups:
        train=tuple(g for g in groups if g!=test)
        cutoff=choose(cross(train))
        for c,probs in score(models[train],subset([test])):
            times=predict((c,probs),cutoff)
            onset=ONSETS.get(c['name'][-2:]) if c['y'] else None
            delay=next((round(t-onset,2) for t in times if t>=onset),'') if onset is not None else ''
            result.append(dict(clip=c['name'],subject=test,actual=c['y'],cutoff=round(cutoff,2),
                alerts=len(times),first_alert_s=round(times[0],3) if times else '',
                approx_onset_s=onset,approx_delay_s=delay,
                rule_only=int(any(e[-1] for e in c['events'])),
                duration=c['duration'],windows=sum(p is not None for p in probs),
                candidates=sum(m for _,_,_,m,_,_ in c['events']),
                still_observed=int(any(st for _,_,_,_,st,_ in c['events']))))
    save('subject_predictions.csv',result)
    summary=[]
    for group in groups+['All']:
        rs=[r for r in result if group=='All' or r['subject']==group]
        tp=sum(r['actual'] and r['alerts']>0 for r in rs)
        fp=sum(not r['actual'] and r['alerts']>0 for r in rs)
        n=sum(r['actual'] for r in rs)
        p=tp/n
        z=1.96
        mid=(p+z*z/(2*n))/(1+z*z/n)
        half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        sec=sum(r['duration'] for r in rs if not r['actual'])
        summary.append(dict(subject=group,tp=tp,fn=n-tp,fp=fp,tn=len(rs)-n-fp,recall=p,
            precision=tp/max(1,tp+fp),wilson_low=mid-half,wilson_high=mid+half,
            normal_seconds=sec,false_events=sum(r['alerts'] for r in rs if not r['actual']),
            no_windows=sum(r['windows']==0 for r in rs)))
        print(summary[-1])
    save('summary.csv',summary)
    pooled=cross(groups)
    curve=[dict(threshold=t,recall=r,precision=p,false_clips=fp)
           for t in GRID for r,p,fp in [metrics(pooled,t)]]
    save('thresholds.csv',curve)
    t=choose(pooled)
    print('Development cutoff',t,metrics(pooled,t))
    export_model(fit(clips),OUT/'experimental.npz',NAMES,
                 np.array([x for c in clips for _,_,x,_,_,_ in c['events'] if x is not None]),cutoff=t)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(7,4))
    ax.plot([r['recall'] for r in curve],[r['precision'] for r in curve],'o-',color='#126979')
    ax.axvline(.9,ls='--',color='#b94737',label='90% recall target')
    ax.set(xlim=(0,1.02),ylim=(0,1.02),xlabel='Fall recall',ylabel='Precision',
           title='Development sweep across four held-out subjects')
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT/'precision_recall.png',dpi=150)

if __name__=='__main__': main()
