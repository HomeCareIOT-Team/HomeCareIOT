"""Experimental single-pass association for live pose screening at low light."""
from math import hypot


def affinity(old, new, weak):
    """Geometry in frame-height units. Weak boxes require substantial overlap."""
    a,b,c,d = old
    x,y,r,s = new
    area = (c-a)*(d-b)
    other = (r-x)*(s-y)
    overlap = max(0, min(c,r)-max(a,x))*max(0, min(d,s)-max(b,y))
    iou = overlap / max(area+other-overlap, 1e-8)
    shift = hypot(x+r-a-c, y+s-b-d) / (2*max(c-a,d-b,1e-6))
    ratio = min(area,other) / max(area,other,1e-8)
    if weak:
        if iou < .30 or ratio < .34 or shift > .35:
            return None
    elif ratio < .18 or shift > .60 or iou < .09:
        return None
    return iou + .3*ratio - .4*shift


class AdaptiveTracker:
    """Keep people independent and never promote weak proposals into new tracks."""
    def __init__(self):
        self.next_id = 1

    def assign(self, monitor, samples, scores, now):
        matches = {}
        edges = []
        for i, (sample,score) in enumerate(zip(samples,scores)):
            if sample is None:
                continue
            weak = score < monitor.person_conf * .55
            for key, track in monitor.tracks.items():
                if not track.samples or now-track.last_seen > .85:
                    continue
                if score < monitor.person_conf and not track.confirmed:
                    continue
                if weak and (now-track.last_seen > .55 or sample.pose_conf < .30):
                    continue
                value = affinity(track.samples[-1].box, sample.box, weak)
                if value is not None:
                    edges.append((value+.15*score, i, key))
        used = set()
        for value, i, key in sorted(edges, reverse=True):
            if key in used or i in matches:
                continue
            # Avoid transferring history between similarly plausible people.
            if any(j == i and other != key and abs(value-v)<.10 for v,j,other in edges):
                continue
            matches[i] = key
            used.add(key)
        for i, (sample,score) in enumerate(zip(samples,scores)):
            if (i not in matches and sample is not None and score >= monitor.person_conf
                    and not any(j == i for _,j,_ in edges)):
                matches[i] = self.next_id
                self.next_id += 1
        return matches

    def predict(self, model, frame, now, monitor, conf, imgsz):
        import torch
        from live_fall import pose_sample
        # Only search below the ordinary detection floor while a confirmed
        # person is recent. No second forward pass or global image correction.
        active = any(t.confirmed and now-t.last_seen <= .55 for t in monitor.tracks.values())
        floor = min(conf,.07) if active else conf
        result = model.predict(frame, classes=[0], conf=floor, iou=.55,
                               imgsz=imgsz, rect=False, verbose=False)[0]
        boxes = result.boxes
        if not len(boxes) or result.keypoints is None or result.keypoints.conf is None:
            return result[:0]
        samples = [pose_sample(box, xy, pc, frame.shape[0], now)
                   for box,xy,pc in zip(boxes.xyxy.tolist(),result.keypoints.xy.tolist(),
                                        result.keypoints.conf.tolist())]
        matches = self.assign(monitor, samples, boxes.conf.tolist(), now)
        if not matches:
            return result[:0]
        picked = result[list(matches)]
        data = picked.boxes.data
        ids = data.new_tensor(list(matches.values())).reshape(-1,1)
        picked.update(boxes=torch.cat((data[:,:4],ids,data[:,4:]), dim=1))
        return picked
