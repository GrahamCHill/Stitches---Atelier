# SPDX-License-Identifier: GPL-3.0-or-later
"""Run from repository root, with the same body as the README recording."""
from pathlib import Path
import sys
import bpy
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root/'examples')]
import stitch
import stride

bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch
verts,faces,_=stride.load('asian-male','maxmuscle-averageweight',.58,1.81)
body=stitch.create(ctx,'Rowan',verts,faces,(0,0,0))
s.body=body
s.style='HOODIE'
s.density=28
s.soft_cut=True
s.hood_down=True
s.ease=8
ctx.view_layer.update()
bpy.ops.stitch.fit_avatar(draft_only=True)
draft=ctx.object

def fit():
    bpy.ops.stitch.fit_avatar(use_draft=True)
    assert ctx.object['stitch_fitted']
    mesh=ctx.object.data
    return [(a.vector.z,v.co.copy()) for v,a in zip(mesh.vertices,mesh.attributes['stitch_layout'].data)]

base=fit()
draft.hide_set(False)
stitch.tools.activate(ctx,draft)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.stitch.pick_panel(piece='Left hood')
bpy.ops.object.mode_set(mode='OBJECT')
selected=[v for v in draft.data.vertices if v.select]
floor=min(v.co.z for v in selected)
for v in selected:v.co.z+=.1*(v.co.z-floor)
draft.data.update()
edited=fit()
assert len(base)==len(edited)
diff=[(part,(a-b).length) for (part,a),(_,b) in zip(base,edited)]
assert max(d for part,d in diff if part==5)>.02
assert max(d for part,d in diff if part!=5)<.00001
print("Measured hood edit passed")
