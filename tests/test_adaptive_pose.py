import unittest
from adaptive_pose import AdaptiveTracker
from live_fall import LiveFallMonitor, PoseSample


def pose(t,x=0):
    return PoseSample(t,.5,.6,.5,5,(x,.1,x+.3,.7),.7)


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.tracker=AdaptiveTracker()
        self.monitor=LiveFallMonitor()

    def step(self,t,xs,scores):
        samples=[pose(t,x) for x in xs]
        ids=self.tracker.assign(self.monitor,samples,scores,t)
        for i,key in ids.items():
            self.monitor.update(key,samples[i],scores[i],recovered=True)
        return ids

    def test_weak_cannot_initiate_or_confirm(self):
        self.assertEqual(self.step(0,[0],[.12]),{})
        self.step(.1,[0],[.8])
        self.assertEqual(self.step(.2,[0],[.12]),{})

    def test_bystander_cannot_take_over_weak_subject(self):
        self.step(0,[0],[.8])
        self.step(.2,[0],[.7])
        self.assertEqual(self.step(.3,[.8,.01],[.99,.09]),{0:2,1:1})
        self.assertEqual(self.step(.5,[.8],[.95]),{0:2})
        self.assertEqual(self.step(.6,[.02,.8],[.10,.88]),{0:1,1:2})

    def test_expired_or_distant_weak_rejected(self):
        self.step(0,[0],[.8])
        self.step(.1,[0],[.8])
        self.assertEqual(self.step(.3,[.75],[.15]),{})
        self.assertEqual(self.step(.8,[0],[.15]),{})

    def test_ambiguous_crossing_not_transferred(self):
        self.step(0,[0,.2],[.9,.9])
        self.step(.2,[0,.2],[.9,.9])
        self.assertEqual(self.step(.3,[.1],[.9]),{})

    def test_static_person_does_not_trigger(self):
        for j in range(45):
            self.step(j/8,[0,.8],[.9 if j<5 else .11,.85])
        self.assertTrue(all(track.armed for track in self.monitor.tracks.values()))
