# SPDX-License-Identifier: GPL-3.0-or-later
"""Run from repository root using Blender in factory background mode.

blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_live_walk.py -- 0
Choose 0 through 3 for the body, optionally followed by particular cuts.
"""
import csv
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path[:0] = ["blender", "blender/examples"]
import stitch
import stride
from stitch.live_blocks import draft, settle, STYLES
from stitch.contact import Body
from stitch.surface_check import correct, audit, clearance_pass

bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=bpy.context
cases=[('asian-male','maxmuscle-averageweight',.58,1.81),('african-female','averagemuscle-averageweight',.5,1.68),('caucasian-male','averagemuscle-maxweight',.38,1.87),('caucasian-female','averagemuscle-maxweight',.44,1.60)]
idx=int(sys.argv[sys.argv.index('--')+1])

if not 0 <= idx < len(cases):
    raise ValueError('Choose an avatar from 0 to 3')
case=cases[idx]
h=case[-1]
output = Path('artifacts')
output.mkdir(exist_ok=True)
verts,faces,j=stride.load(*case)
obj=stitch.create(ctx,'Body',verts,faces,(0,0,0))
rig=stride.skeleton(ctx,obj,h,j)
stride.pose(rig,j,obj,h,0,18,79,True)
ctx.scene.frame_set(1)
body=Body(ctx,obj)
origin=Vector((0,0,h*.715))
torso=[v.y for v in body.points if abs(v.z-origin.z)<.06*h and abs(v.x)<.08*h]
origin.y=(min(torso)+max(torso))*.5
print("CASE",idx,origin,flush=True)

styles=sys.argv[sys.argv.index('--')+2:] or STYLES
rows=[]
for style in styles:
    if style not in STYLES:
        raise ValueError(style)
    sim,_=settle(draft(style,h),body,origin)
    w=sim.weld
    for i in range(97):
        control=float(np.interp(i,[0,15,37,55,79,96],[1.,1.,.18,1.,.37,1.]))
        if style=="JACKET":
            sim.zip.closed=control
        elif style=="CARGO":
            sim.pocket_open=1-control
        if i:
            ctx.scene.frame_set(i+1)
            b=Body(ctx,obj)
            sim.follow(b)
            sim.advance()
            sim.advance()
        else:
            b=body
        x=correct(w.reduce(sim.x),w,b.tri_tree,origin)
        points=np.array([Vector(v)+origin for v in x.astype('f')],dtype='f')
        faces=w.faces
        if hasattr(sim,"trim"):
            if style=="CARGO":
                points=clearance_pass(points.astype(float),faces,b.tri_tree)
            points=sim.trim.positions(points.astype(float)).astype('f')
            faces=sim.trim.faces
            if style=="JACKET":
                left,right=sim.trim.row
                gaps=np.linalg.norm(points[left]-points[right],axis=1)
                assert gaps[sim.zip.t<=control].max()<.001
                if control<.4:
                    assert gaps[-1]>.01
            else:
                for _,_,lip,front,back in sim.trim.pockets:
                    gap=np.linalg.norm(points[front[lip]]-points[back[lip]],axis=1)
                    assert gap.min()>.008
        q=[Vector(v) for v in points]
        hits,other,gaps=audit(q,faces,b.tri_tree)
        a1,b1,c1=np.asarray(q)[np.asarray(faces)].transpose(1,0,2)
        area=np.min(np.linalg.norm(np.cross(b1-a1,c1-a1),axis=1))*5e5
        rows.append([style,i+1,len(hits),len(other),min(gaps)*1000,area])
    print(style, '97 frames checked',flush=True)
with (output/f'live-walk-{idx}.csv').open('w',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['Style','Frame','Body pairs','Self pairs','Clearance mm','Smallest triangle mm2'])
    writer.writerows(rows)
failed=[r for r in rows if r[2] or r[3] or min(r[4:])<=0 or not np.isfinite(r[4:]).all()]
if failed:
    raise AssertionError(f'{len(failed)} failures, first failure {failed[0]}')
print('Live walk passed',len(rows))
