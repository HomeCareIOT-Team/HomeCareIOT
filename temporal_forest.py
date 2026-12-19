"""Experimental time-based fall features and per-person alert policy."""
from collections import deque
from dataclasses import dataclass, field
import numpy as np
from window_fall import PortableForest

NAMES = ("hip_speed","head_speed","tilt_change","aspect_change","transition_s",
         "drop","height_ratio","tilt","aspect","pose_conf","head_visible",
         "tilt_speed","aspect_speed","max_gap","horizontal_fraction")

def features(samples):
    """Causal, trailing two seconds. Distances are relative to initial box height."""
    end = samples[-1]
    w = [s for s in samples if end.t - s.t <= 2]
    if len(w) < 3 or end.t - w[0].t < .55:
        return None
    pairs = list(zip(w,w[1:]))
    if any(b.t <= a.t for a,b in pairs):
        return None
    h = max(w[0].height,.05)
    def velocity(key):
        return max([(getattr(b,key)-getattr(a,key))/(b.t-a.t)
                    for a,b in pairs if None not in (getattr(a,key),getattr(b,key))] or [0])
    starts = [s for s in w[:-1] if s.upright]
    start = starts[0] if starts else w[0]
    times = [s.t-start.t for s in w if s.t>start.t and s.tilt>=55]
    return np.array([velocity('hip_y')/h,velocity('head_y')/h,
        end.tilt-start.tilt,end.aspect-start.aspect,min(times) if starts and times else 3.,
        (end.hip_y-start.hip_y)/h,end.height/h,end.tilt,end.aspect,end.pose_conf,
        np.mean([s.head_y is not None for s in w]),velocity('tilt'),velocity('aspect'),
        max(b.t-a.t for a,b in pairs),np.mean([s.tilt>=55 for s in w])],np.float32)

@dataclass
class State:
    poses: deque = field(default_factory=deque)
    votes: deque = field(default_factory=lambda:deque(maxlen=3))
    drop_at: float = -100.
    last_alert: float = -100.
    last_seen: float = -100.
    latched: bool = False
    upright_since: float | None = None

    def step(self,s):
        self.last_seen=s.t
        self.poses.append(s)
        while s.t-self.poses[0].t>2.5:
            self.poses.popleft()
        x=features(self.poses)
        if x is None:
            return None,False,False
        # Include seated collapses and partially observed descents as candidates.
        motion = bool((x[2]>=20 or x[3]>.3 or x[6]<.74 or x[7]>50)
                      and (x[0]>.12 or x[1]>.22 or x[6]<.72))
        if x[4]<=2 and x[2]>=25 and x[0]>.18 and x[5]>.07 and s.t-self.drop_at>5:
            self.drop_at=s.t
        tail=[p for p in self.poses if p.t>=self.drop_at and s.t-p.t<=2.5]
        still=bool(2-1e-6<=s.t-self.drop_at<=5 and len(tail)>=5 and s.t-tail[0].t>=2-1e-6
                   and all(p.tilt>=55 or p.aspect>1.1 for p in tail)
                   and max(b.t-a.t for a,b in zip(tail,tail[1:]))<.85
                   and np.ptp([p.hip_y for p in tail])<.04
                   and np.ptp([p.tilt for p in tail])<18)
        return x,motion,still

    def decide(self,t,score,motion,still,upright,threshold,rule=False):
        if upright:
            if self.upright_since is None: self.upright_since=t
            if t-self.upright_since>=1:
                self.latched=False
                self.votes.clear()
        else:
            self.upright_since=None
        self.votes.append((t,score>=threshold and motion))
        voted=sum(ok for ts,ok in self.votes if t-ts<=1.6)>=2
        corroborated=rule and motion and score>=threshold
        if not self.latched and (voted or still or corroborated) and t-self.last_alert>=5:
            self.latched=True
            self.last_alert=t
            return True
        return False

class TemporalForest:
    def __init__(self,path):
        self.model=PortableForest(path,NAMES)
        with np.load(path,allow_pickle=False) as data:
            self.threshold=float(data['cutoff'])
        self.tracks={}

    def reconnect(self,old,new):
        if old in self.tracks:
            self.tracks[new]=self.tracks.pop(old)

    def alert_visible(self,key,t):
        return key in self.tracks and t-self.tracks[key].last_alert<4

    def update(self,key,s,temporal_candidate=False):
        for k in list(self.tracks):
            if s.t-self.tracks[k].last_seen>2.5: del self.tracks[k]
        state=self.tracks.setdefault(key,State())
        x,motion,still=state.step(s)
        if x is None: return None,False,'warming up'
        score=float(self.model.predict_proba(x[None,:])[0,1])
        alert=state.decide(s.t,score,motion,still,s.upright,self.threshold,temporal_candidate)
        return score,alert,'post-drop stillness' if still else ('motion' if motion else 'no motion')
