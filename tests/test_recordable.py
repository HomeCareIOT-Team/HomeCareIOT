import unittest,sys,tempfile,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'experiments/recordable'))
from events import match
from session import Recorder
from unittest.mock import patch
import numpy as np
class RecordableTests(unittest.TestCase):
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
