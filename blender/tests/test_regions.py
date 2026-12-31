# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch
from stitch import regions
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
bpy.ops.mesh.primitive_grid_add(x_subdivisions=16,y_subdivisions=16,size=1)
ctx=bpy.context
obj=ctx.object
cloth=obj.modifiers.new("Cloth",'CLOTH')
for v in obj.data.vertices:v.select=v.co.x<=0
before=[v.co.copy() for v in obj.data.vertices]
assert bpy.ops.stitch.freeze_region()=={'FINISHED'}
proxy=obj[regions.KEY]['proxy']
assert len(proxy.data.vertices)<len(before)*.7
for f in range(1,13):
    ctx.scene.frame_set(f)
    verts=obj.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices
    assert len(verts)==len(before)
    assert all((v.co-p).length<1e-6 for v,p in zip(verts,before) if p.x<=0)
print('free displacement', min(v.co.z for v in verts),flush=True)
assert min(v.co.z for v in verts)<-.02
assert bpy.ops.stitch.freeze_region(release=True)=={'FINISHED'}
assert cloth.show_viewport and cloth.show_render and len(obj.modifiers)==1
assert regions.KEY not in obj
# Exercise the actual Edit Mode entry point and a deformation upstream.
obj.shape_key_add(name="Basis")
key=obj.shape_key_add(name="Lift")
for v in key.data:v.co.z+=.1
key.value=1.
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action='DESELECT')
import bmesh
bm=bmesh.from_edit_mesh(obj.data)
for v in bm.verts:v.select_set(v.co.x<=0)
bmesh.update_edit_mesh(obj.data)
assert bpy.ops.stitch.freeze_region()=={'FINISHED'}
ctx.view_layer.update()
ev=obj.evaluated_get(ctx.evaluated_depsgraph_get())
assert all(abs(v.co.z-.1)<1e-5 for v in ev.data.vertices)
assert bpy.ops.stitch.freeze_region(release=True)=={'FINISHED'}
print("Partial cloth passed")
