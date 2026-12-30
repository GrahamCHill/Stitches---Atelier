# SPDX-License-Identifier: GPL-3.0-or-later
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stitch.draft_solver import build, Cloth

piece = dict(points=[[-.2,-.25],[.2,-.25],[.2,.25],[-.2,.25]],
             handles={"2":[0,.18]},depth=.15,angle=0,warp=.95,weft=.4,lines=[])
data = dict(pieces=[piece,piece],seams=[[[0,1],[1,1],False]])
geom = build(data,.025)
assert geom[-1] and not geom[-2]
assert max(w for _,_,w in geom[3])>.9
piece["angle"] = 90
rotated = build(data,.025)
assert rotated[3]!=geom[3]
for kind in ["Line","Dart","Pleat"]:
    piece["lines"]=[[kind,[0,-.2],[0,.1],.045]]
    g = build(data,.025)
    assert g[-2]
    if kind=='Line':
        assert all(r>0 for a,b,r in g[-2])
    else:
        assert all(r==0 for a,b,r in g[-2])
    sim = Cloth(g,None,(0,0,0))
    a,b = g[-1][0]
    target = np.array([-.25,-.15,-.2])
    idx = np.argmin(np.linalg.norm(sim.x-target,axis=1))
    initial = np.linalg.norm(sim.x[idx]-target)
    for i in range(8):
        sim.advance((idx,target))
    assert np.isfinite(sim.x).all()
    assert np.linalg.norm(sim.x[a]-sim.x[b])<.15
    assert np.linalg.norm(sim.x[idx]-target)<initial

from stitch.contact import check_folds, separate, Body
import bpy
from mathutils import Vector

piece["lines"] = []
ids = []
panels = [dict(piece,side_plane=(i>1),offset=(0,.04*i)) for i in range(7)]
many = build(dict(pieces=panels,seams=[]),.04,ids)
assert set(ids)==set(range(7)) and len(ids)==len(many[0])
assert len({(int(2*u),int(4*v)) for u,v in many[2]})==7
try:
    check_folds([["Dart",[0,0],[0,1],.045],["Pleat",[.02,0],[.02,1],.045]])
except ValueError as exc:
    assert "overlap" in str(exc)
else:
    raise AssertionError("Overlapping folds were accepted")
check_folds([["Dart",[0,0],[0,1],.045],["Pleat",[.2,0],[.2,1],.045]])

x = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],
              [.1,.1,.001],[.2,.1,.001],[.1,.2,.001]])
separate(x,[(0,1,2),(3,4,5)],[{i} for i in range(6)])
assert x[3,2]>.001 and x[0,2]<0

ctx = bpy.context
bpy.ops.mesh.primitive_cube_add(size=.1)
avatar = ctx.object
ctx.view_layer.update()
sim = Cloth(many,Body(ctx,avatar),(0,0,0))
sim.arrange(dict(pieces=panels),ids)
sim.pin[0] = 1.
old = sim.targets[0].copy()
avatar.location.x = .15
ctx.view_layer.update()
sim.follow(Body(ctx,avatar))
sim.advance()
assert np.allclose(sim.x[0],old+[.15,0,0],atol=.00001)
print("Live pattern solver passed")
