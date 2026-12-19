import tempfile
import unittest
import wave
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch
import subprocess
import numpy as np
import run_pi_camera
from fall_alarm import FallAlarm, write_alarm


class AlarmTests(unittest.TestCase):
    def test_wav(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.wav'
            write_alarm(path)
            with wave.open(str(path)) as wav:
                self.assertEqual(wav.getnframes(), 6*44100)
                samples = np.frombuffer(wav.readframes(wav.getnframes()), '<i2')
                self.assertGreater(np.abs(samples).max(), 29000)
                for i, hz in enumerate((880, 1320)):
                    part = samples[i*13230:(i+1)*13230]
                    self.assertAlmostEqual(np.argmax(abs(np.fft.rfft(part)))/.30, hz)

    @patch('fall_alarm.shutil.which', side_effect=lambda name: name)
    @patch('fall_alarm.subprocess.run')
    def test_camera_free_test_and_fallback(self, run, which):
        run.side_effect = [subprocess.CalledProcessError(1,'pw-play'), None]
        with patch('sys.argv',['run_pi_camera.py','--test-alarm']):
            run_pi_camera.main()
        self.assertEqual([c.args[0][0] for c in run.call_args_list],['pw-play','paplay'])

    def test_event_triggers_alarm(self):
        camera = MagicMock()
        def simulate(frames, **kwargs):
            kwargs['on_event']({'track_id':1, 'fall_score':.88})
        with patch.dict('sys.modules',{'picamera2':camera}), patch('sys.argv',
                ['run_pi_camera.py','--weights','.', '--rules-only']), patch.object(
                run_pi_camera,'detect_live_frames',simulate), patch.object(run_pi_camera,'FallAlarm') as alarm:
            run_pi_camera.main()
            alarm.return_value.trigger.assert_called_once()

    @patch('fall_alarm.shutil.which', return_value='fake')
    def test_async_without_overlap(self, which):
        started, finish = Event(), Event()
        alarm = FallAlarm()
        def wait():
            started.set()
            finish.wait(2)
        with patch.object(alarm,'play',side_effect=wait) as play:
            alarm.trigger()
            self.assertTrue(started.wait(1))
            alarm.trigger()
            finish.set()
            self.assertTrue(alarm.busy.acquire(timeout=1))
            alarm.busy.release()
            play.assert_called_once()

    @patch('fall_alarm.shutil.which', return_value=None)
    def test_no_player(self, which):
        alarm = FallAlarm()
        self.assertFalse(alarm.play())
        alarm.trigger()
