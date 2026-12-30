# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared standard-precision geometry kernel."""
import ctypes as ct
from pathlib import Path
import sys
import numpy as np

path=Path("godot/live")/("atelier.dll" if sys.platform=="win32" else "atelier.so")
lib=ct.CDLL(str(path.resolve())) if path.exists() else None
if lib:
    P,I=ct.c_void_p,ct.c_int
    lib.project.argtypes=[P,I,P,P,I,P,P,I,P,I,I,P]
    lib.normals.argtypes=[P,I,P,I,P]
    lib.normals.restype=None


def sweep(x,previous,body,last,skin,cloth,rigid):
    points=np.ascontiguousarray(x,dtype='f')
    body=np.ascontiguousarray(body,dtype='f')
    skin=np.ascontiguousarray(skin,dtype='i')
    cloth=np.ascontiguousarray(cloth,dtype='i')
    old=np.ascontiguousarray(previous,dtype='f') if previous is not None else points.copy()
    prior=np.ascontiguousarray(last,dtype='f') if last is not None else body
    stats=np.zeros(3,'i')
    if any(a.ndim!=2 or a.shape[1]!=3 for a in (points,body,skin,cloth)) or old.shape!=points.shape or prior.shape!=body.shape:
        raise ValueError("Incompatible CCD arrays")
    if lib.project(points.ctypes.data,len(points),old.ctypes.data,body.ctypes.data,len(body),
                   prior.ctypes.data,skin.ctypes.data,skin.size,cloth.ctypes.data,cloth.size,rigid,stats.ctypes.data):
        raise ValueError("Invalid contact topology")
    x[:]=points
    return stats


def regression():
    tri=np.array([[0,1,2]])
    empty=np.empty((0,3),'i')
    patch=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])*.04
    for same in (False,True):
        old=np.vstack((patch,[.01,.01,.03])) if same else np.array([[.01,.01,.03]])
        x=old.copy()
        x[-1,2]=-.03
        stats=sweep(x,old,patch,patch,empty if same else tri,tri if same else empty,len(x))
        assert stats[2]==1 and np.isclose(x[-1,2],.0011 if same else .0025)
    x=np.array([[.01,.01,.03]])
    moved=patch+[0,0,.06]
    assert sweep(x,x.copy(),moved,patch,tri,empty,1)[2]==1
    assert np.isclose(x[0,2],.0625)

    # No vertex projects onto the opposing triangle at any time.
    a=np.array([[-.05,0,.03],[.05,0,.03],[0,.002,.05]])
    b=np.array([[0,-.05,0],[0,.05,0],[.002,0,-.05]])
    for same in (False,True):
        start=np.vstack((a,b)) if same else a.copy()
        x=start.copy()
        x[:2,2]=-.03
        faces=np.vstack((tri,tri+3)) if same else tri
        stats=sweep(x,start,b,b,empty if same else tri,faces,len(x))
        assert stats[2]>0 and x[:2,2].mean()>(x[3:5,2].mean() if same else 0)
