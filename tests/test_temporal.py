import unittest
import time
from unittest.mock import patch, MagicMock
import run_pi_camera
from evaluate_recordings import match_events
from live_fall import PoseSample
from temporal_forest import State,features
from run_pi_camera import Latest


def pose(t, low=False):
    return PoseSample(t,.70 if low else .4,.3 if low else .65,1.5 if low else .45,
                      80 if low else 5,head_y=.69 if low else .15)


class TemporalTests(unittest.TestCase):
    def test_benchmark_stops_camera(self):
        class FakeCamera:
            stopped=False
            def create_video_configuration(self, **kwargs): return kwargs
            def configure(self, config): pass
            def start(self): pass
            def stop(self): self.stopped=True
            def capture_array(self, name):
                time.sleep(.003)
                return 1
        camera=FakeCamera()
        module=MagicMock()
        module.Picamera2.return_value=camera
        def consume(frames,**kwargs):
            self.assertEqual(len(list(frames)),10)
        with patch.dict('sys.modules',{'picamera2':module}), patch('sys.argv',[
                'run_pi_camera.py','--weights','.', '--rules-only','--benchmark','10','--latest'
                ]), patch.object(run_pi_camera,'detect_live_frames',consume):
            run_pi_camera.main()
        self.assertTrue(camera.stopped)

    def test_matching_counts_extra_and_early_alerts(self):
        delays,extra=match_events([(2,5),(7,8)],[1,3,4],10)
        self.assertEqual((delays,extra),([1],2))
        self.assertEqual(match_events([], [2,4],10),([],2))
        with self.assertRaises(ValueError):
            match_events([(2,5),(4,8)],[],10)

    def test_physical_time(self):
        x=features([pose(0),pose(.4),pose(.8,True)])
        self.assertAlmostEqual(float(x[0]),.30/.4/.65,places=5)
        self.assertAlmostEqual(float(x[4]),.8,places=5)
        self.assertGreater(x[1],x[0])

    def test_static_sleep(self):
        state=State()
        for i in range(30):
            _,motion,still=state.step(pose(i*.4,True))
            self.assertFalse(motion or still)
            self.assertFalse(state.decide(i*.4,1,motion,still,False,.3))

    def test_stillness_requires_observed_drop(self):
        state=State()
        flags=[state.step(pose(i*.4,i>=3))[2] for i in range(12)]
        self.assertFalse(any(flags[:8]))
        self.assertTrue(any(flags[8:]))

    def test_gap_is_not_stillness(self):
        state=State()
        for t in [0,.4,.8,1.2,1.6,3,3.4,3.8]:
            self.assertFalse(state.step(pose(t,t>=1.2))[2])

    def test_two_of_three_and_no_repeat(self):
        state=State()
        self.assertEqual([state.decide(i*.4,p,True,False,False,.5)
                          for i,p in enumerate([.7,.2,.8,.9])],[False,False,True,False])

    def test_capture_failure_propagates(self):
        class Broken:
            def capture_array(self,name):
                raise ValueError("failure")
        buf=Latest(Broken())
        buf.worker.start()
        with self.assertRaises(ValueError):
            buf.get()
        buf.worker.join(1)
        self.assertFalse(buf.worker.is_alive())
