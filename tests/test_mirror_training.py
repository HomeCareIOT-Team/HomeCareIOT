import json
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from experiments.recordable.mirror_training import (
    SWAP, Config, Window, derive, mirror_pose, prepare,
)


def example(subject='1', label='positive', **changes):
    n = 17
    points = np.zeros((n,17,3), dtype=np.float64)
    points[..., 0] = np.arange(17)*7+100
    points[..., 1] = np.arange(17)*12+50
    points[..., 2] = np.linspace(.6,.99,17)
    points[:,[5,6],1] = 120
    points[:,[11,12],1] = 250
    points[...,1] += np.arange(n)[:,None]*2
    w = Window(window_id='w'+subject, video_id='v'+subject, dataset='test_fixture',
        subject=subject,camera='1',label=label,held=False,times=np.arange(n)/8,
        keypoints=points,boxes=np.tile([50.,20.,400.,450.],(n,1)),
        missing=np.zeros((n,17),bool),pose_missing=np.zeros(n,bool),width=640,height=480)
    return replace(w,**changes)


class MirrorTests(unittest.TestCase):
    def test_double_mirror_pixels_and_normalized(self):
        w=example()
        for normalized in (False,True):
            kp,box=w.keypoints.copy(),w.boxes.copy()
            if normalized:
                kp[...,:2]/=[w.width,w.height]
                box/=[w.width,w.height,w.width,w.height]
            one=mirror_pose(kp,box,width=w.width,normalized=normalized,missing=w.missing)
            two=mirror_pose(one[0],one[1],width=w.width,normalized=normalized,missing=one[2])
            np.testing.assert_allclose(two[0],kp,atol=1e-12)
            np.testing.assert_allclose(two[1],box,atol=1e-12)
            np.testing.assert_array_equal(two[2],w.missing)

    def test_all_pairs_and_confidence(self):
        w=example()
        kp,box,_,_=mirror_pose(w.keypoints,w.boxes,width=640)
        for left,right in ((1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14),(15,16)):
            for a,b in ((left,right),(right,left)):
                np.testing.assert_allclose(kp[:,a,0],640-w.keypoints[:,b,0])
                np.testing.assert_array_equal(kp[:,a,1:],w.keypoints[:,b,1:])
        np.testing.assert_allclose(kp[:,0,0],640-w.keypoints[:,0,0])
        np.testing.assert_allclose(box[0],[240,20,590,450])

    def test_missing_zero_nan_and_explicit(self):
        w=example();k=w.keypoints.copy()
        k[:,5]=[0,0,.1]  # zero sentinel even with residual confidence
        k[:,7]=[np.nan,np.nan,.7]
        k[:,9]=[4,8,0]
        first=mirror_pose(k,w.boxes,width=640)
        for a,b in ((6,5),(8,7),(10,9)):
            self.assertTrue(first[2][:,a].all())
            np.testing.assert_array_equal(first[0][:,a],k[:,b])
        second=mirror_pose(first[0],first[1],width=640,missing=first[2])
        np.testing.assert_allclose(second[0],k,equal_nan=True)
        mask=w.missing.copy();mask[:,11]=True
        kp,_,missing,_=mirror_pose(w.keypoints,w.boxes,width=640,missing=mask)
        self.assertTrue(missing[:,12].all())
        np.testing.assert_array_equal(kp[:,12],w.keypoints[:,11])

    def test_valid_boundary_joint_and_low_confidence(self):
        w=example();k=w.keypoints.copy();k[:,5]=[640,0,.1]
        first=mirror_pose(k,w.boxes,width=640,missing=w.missing)
        self.assertFalse(first[2][:,6].any())
        np.testing.assert_array_equal(first[0][:,6,0],0)
        second=mirror_pose(first[0],first[1],width=640,missing=first[2])
        np.testing.assert_allclose(second[0],k)

    def test_signed_velocity(self):
        w=example();v=np.ones((17,17,2));v[...,0]=3
        mask=w.missing.copy();mask[:,5]=True
        first=mirror_pose(w.keypoints,w.boxes,width=640,missing=mask,velocities=v)
        self.assertEqual(first[3][0,4,0],-3)
        self.assertEqual(first[3][0,6,0],3)  # missing slot untouched
        self.assertTrue((first[3][...,1]==1).all())
        second=mirror_pose(first[0],first[1],width=640,missing=first[2],velocities=first[3])
        np.testing.assert_array_equal(second[3],v)

    def test_default_off_and_validation_test_unchanged(self):
        ww=[example(str(i)) for i in range(1,4)]
        saved=[w.keypoints.copy() for w in ww]
        splits={('test_fixture',str(i)):s for i,s in enumerate(('train','validation','test'),1)}
        off,s0=prepare(ww,splits)
        on,s1=prepare(ww,splits,Config(mirror_training=True))
        self.assertEqual(len(off),3);self.assertEqual(len(on),4)
        for split in ('validation','test'):
            a=next(r for r in off if r['split']==split)
            b=next(r for r in on if r['split']==split)
            self.assertIs(a['window'],b['window'])
            np.testing.assert_array_equal(a['features'],b['features'])
            self.assertEqual(a['weight'],b['weight']);self.assertFalse(b['mirrored'])
        for w,k in zip(ww,saved):np.testing.assert_array_equal(w.keypoints,k)
        for key in ('clips','subjects','source_windows'):
            self.assertEqual(s0['train'][key],s1['train'][key])
        self.assertEqual(sum(r['weight'] for r in on if r['split']=='train'),1.)

    def test_labels_ignored_held_and_camera_grouping(self):
        ww=[example(label='fallen'), example(window_id='second_camera',camera='2'),
            example(window_id='ignore',label='ignored'),example(window_id='held',held=True)]
        records,summary=prepare(ww,{('test_fixture','1'):'train'},Config(True))
        self.assertEqual(summary['train']['clips'],1)
        self.assertEqual(summary['train']['subjects'],1)
        self.assertEqual(summary['held_windows_excluded'],1)
        self.assertEqual(len(records),5)
        ignored=[r for r in records if r['window'].label=='ignored']
        self.assertEqual(len(ignored),1)
        self.assertEqual(ignored[0]['weight'],0)
        self.assertIsNone(ignored[0]['features'])
        self.assertEqual(sum(r['window'].label=='fallen' for r in records),2)
        self.assertFalse(any(r['window'].held for r in records))

    def test_mirror_precedes_feature_computation(self):
        w=example()
        with patch('experiments.recordable.mirror_training.derive',side_effect=lambda w,f:w.keypoints[0,5,:].copy()):
            rows,_=prepare([w],{('test_fixture','1'):'train'},Config(True))
        np.testing.assert_allclose(rows[1]['features'],[640-w.keypoints[0,6,0],*w.keypoints[0,6,1:]])

    def test_existing_features_are_mirror_invariant(self):
        for feature in ('rolling10','temporal15'):
            rows,_=prepare([example()],{('test_fixture','1'):'train'},Config(True,feature))
            self.assertIsNotNone(rows[0]['features'])
            np.testing.assert_allclose(rows[0]['features'],rows[1]['features'],atol=1e-6)

    def test_missing_split_and_bad_shape_fail_closed(self):
        with self.assertRaises(ValueError):prepare([example()],{})
        with self.assertRaises(ValueError):mirror_pose(np.zeros((5,10)),np.zeros((5,4)),width=640)

    def test_cli_prepares_only_and_rejects_subject_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);w=example()
            np.savez(p/'window.npz',times=w.times,keypoints=w.keypoints,boxes=w.boxes,missing=w.missing,pose_missing=w.pose_missing)
            metadata={k:v for k,v in vars(w).items() if not isinstance(v,np.ndarray)}
            metadata['npz']='window.npz'
            (p/'windows.json').write_text(json.dumps([metadata]))
            (p/'splits.csv').write_text('dataset,subject,split\ntest_fixture,1,train\n')
            command=[sys.executable,'-B','-m','experiments.recordable.mirror_training','--windows',str(p/'windows.json'),'--splits',str(p/'splits.csv'),'--output',str(p/'out'),'--mirror-training']
            subprocess.run(command,check=True,capture_output=True,text=True)
            summary=json.loads((p/'out/summary.json').read_text())
            self.assertEqual(summary['train']['rows'],2)
            self.assertEqual(summary['train']['subjects'],1)
            self.assertEqual(sorted(x.name for x in (p/'out').iterdir()),['features.npz','rows.json','summary.json'])
            (p/'splits.csv').write_text('dataset,subject,split\ntest_fixture,1,train\ntest_fixture,1,test\n')
            result=subprocess.run(command,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Duplicate subject split',result.stderr)


if __name__=='__main__':unittest.main()
