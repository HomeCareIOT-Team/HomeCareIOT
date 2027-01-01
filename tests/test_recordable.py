import unittest,sys,tempfile,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments/recordable'))
from events import match
from session import Recorder,main,draw_preview
from unittest.mock import patch
import numpy as np
class RecordableTests(unittest.TestCase):
 def test_preview_only_never_records_even_with_s_or_old_session_argument(self):
  for extra in ([],['unused']):
   with patch('sys.argv',['session.py','webcam']+extra),patch('session.Pipeline') as engine,patch('session.Recorder') as recorder,patch('session.cv2.VideoCapture') as capture,patch('session.cv2.imshow'),patch('session.cv2.waitKey',side_effect=[ord('s'),ord('q')]),patch('session.cv2.destroyAllWindows'),patch('session.cv2.imwrite') as image_write,patch('session.cv2.VideoWriter') as video_write:
    capture.return_value.read.return_value=(True,np.zeros((16,16,3),np.uint8))
    engine.return_value.process.return_value=[]
    main()
    self.assertEqual(engine.return_value.process.call_count,2)
    recorder.assert_not_called();image_write.assert_not_called();video_write.assert_not_called()
    capture.return_value.release.assert_called_once()
 def test_preview_does_not_change_raw_frame(self):
  frame=np.zeros((480,640,3),np.uint8)
  person=dict(box=[50,80,300,400],keypoints=[[100+i*5,100+i*10] for i in range(17)],keypoint_confidences=[.9]*17,subject_id=1,pose_missing=False,classifier_score=.2,alert=False,alert_visible=False)
  view=draw_preview(frame,[person])
  self.assertTrue(view.any());self.assertFalse(frame.any())
  person['keypoint_confidences']=[0.]*17
  with patch('session.cv2.line') as line,patch('session.cv2.circle') as circle:
   draw_preview(frame,[person]);line.assert_not_called();circle.assert_not_called()
 def test_webcam_records_using_clock_and_closes(self):
  with patch('sys.argv',['session.py','webcam','unused','--record']),patch('session.Pipeline') as engine,patch('session.Recorder') as recorder,patch('session.cv2.VideoCapture') as capture,patch('session.cv2.imshow'),patch('session.cv2.waitKey',return_value=ord('q')),patch('session.cv2.destroyAllWindows') as close,patch('session.time.monotonic',side_effect=[10.,10.25]):
   frame=np.zeros((16,16,3),np.uint8)
   capture.return_value.read.return_value=(True,frame)
   engine.return_value.process.return_value=[]
   main()
   capture.assert_called_once_with(0)
   self.assertEqual(recorder.return_value.append.call_args.args[1],.25)
   capture.return_value.get.assert_not_called()
   recorder.return_value.close.assert_called_once()
   capture.return_value.release.assert_called_once();close.assert_called_once()
 def test_unavailable_webcam_fails_and_cleans_up(self):
  with patch('sys.argv',['session.py','webcam','unused','--camera-index','2']),patch('session.Pipeline'),patch('session.Recorder') as recorder,patch('session.cv2.VideoCapture') as capture,patch('session.cv2.destroyAllWindows'):
   capture.return_value.isOpened.return_value=False
   with self.assertRaisesRegex(RuntimeError,'Cannot open webcam'):main()
   capture.assert_called_once_with(2)
   recorder.assert_not_called();capture.return_value.release.assert_called_once()
 def test_numpy_prediction_log(self):
  with tempfile.TemporaryDirectory() as tmp:
   with patch('session.signatures',return_value={}),patch('session.cv2.VideoWriter'):
    r=Recorder(Path(tmp)/'session')
    try:
     person=dict(pose_missing=np.bool_(False),classifier_score=np.float32(.2),alert=np.bool_(True),subject_id=np.int64(7),features=np.array([1.,2.]))
     r.append(np.zeros((16,16,3),np.uint8),0,[person],1)
     with (r.path/'frames.csv').open() as f:rows=list(csv.DictReader(f))
     logged=json.loads(rows[0]['people_json'])[0]
     self.assertIs(logged['alert'],True)
     self.assertIs(logged['pose_missing'],False)
     self.assertEqual(logged['subject_id'],7)
     self.assertEqual(logged['features'],[1.,2.])
     self.assertAlmostEqual(logged['classifier_score'],.2,places=6)
     with self.assertRaises(ValueError):r.append(np.zeros((16,16,3),np.uint8),1,[dict(classifier_score=np.float32('nan'))],1)
     self.assertEqual(r.index,1)
     self.assertFalse((r.path/'frames/00000001.png').exists())
    finally:r.close()
 def test_tolerance_boundaries_and_duplicates(self):
  hits,extra=match([(5,7)],[3.999,4,4.5,10,10.001])
  self.assertEqual(hits[0]['alert'],4)
  self.assertEqual(len(extra),4)
  self.assertEqual(match([(5,7)],[10])[0][0]['delay'],5)
  self.assertFalse(match([(5,7)],[10.001])[0])
 def test_one_alert_cannot_match_two_events(self):
  hits,extra=match([(1,2),(3,4)],[3])
  self.assertEqual(len(hits),1)
 def test_empty_and_normal(self):
  self.assertEqual(match([], [2,3]),([],[2,3]))
  self.assertEqual(match([(1,2)],[]),([],[]))
 def test_buffer_and_trigger(self):
  with tempfile.TemporaryDirectory() as tmp:
   with patch('session.signatures',return_value={}),patch('session.cv2.VideoWriter'):
    r=Recorder(Path(tmp)/'session')
    try:
     for t in [0,30,61]:r.append(np.zeros((16,16,3),np.uint8),t,[],1)
     self.assertEqual([t for t,p in r.buffer],[30,61])
     with patch.object(r,'snapshot') as snapshot:
      r.append(np.zeros((16,16,3),np.uint8),62,[dict(pose_missing=True,classifier_score=.30)],1)
      snapshot.assert_not_called()
      r.append(np.zeros((16,16,3),np.uint8),63,[dict(pose_missing=True,classifier_score=.31)],1)
      snapshot.assert_called_once_with(63,'score')
    finally:r.close()
if __name__=='__main__':unittest.main()
