# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with Python and NumPy, without a Blender context."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'examples'))
from sculpt_replay import Field,intersections


class SculptTests(unittest.TestCase):
    def test_connected_stroke_and_erase(self):
        p=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        surface=np.vstack((p,p+[0,0,.001]))
        field=Field([[0,1,2],[3,4,5]])
        params=([0,0,0],[0,0,1],0,[0,0,-1],.3)
        field.dab(surface,surface,*params)
        self.assertEqual(field.indices.tolist(),[0])
        result=field.deform(surface)
        self.assertGreater(result[0,2],0)
        field.dab(surface,result,*params,erase=True)
        self.assertTrue(np.array_equal(field.deform(surface),surface))
        field.dab(surface,surface,*params,invert=True)
        self.assertLess(field.deform(surface)[0,2],0)

    def test_transport(self):
        x=np.eye(3)
        delta=np.diag([.005,.017,.025])
        field=Field([[0,1,2]])
        field.encode(x,delta)
        rotation=np.array([[0,1,0],[0,0,1],[1,0,0]])
        np.testing.assert_allclose(field.deform(x@rotation+1),(x+delta)@rotation+1)

    def test_crossings(self):
        tri=np.array([[0.,0,0],[1,0,0],[0,1,0]])
        cut=np.array([[.1,.1,-1],[.1,.1,1],[.3,.3,0]])
        x=np.vstack([tri,cut])
        i,j=intersections(x,np.arange(6).reshape(-1,3))
        self.assertEqual(list(zip(i,j)),[(0,1)])
        targets=np.stack([cut,tri+.1,tri+[.1,.1,0],tri+[.7,.7,0]])
        _,j=intersections(x,np.array([[0,1,2]]),targets)
        self.assertEqual(sorted(j.tolist()),[0,2])


if __name__=='__main__':unittest.main()
