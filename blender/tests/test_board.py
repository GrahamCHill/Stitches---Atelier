# SPDX-License-Identifier: GPL-3.0-or-later
import bpy, bmesh, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch
from stitch import freeform

bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx = bpy.context
panels = []
for y,h in [(-.1,.4),(.1,.5)]:
    freeform.outline(ctx)
    bpy.ops.object.mode_set(mode='OBJECT')
    src = ctx.object
    src.location.y = y
    for v in src.data.vertices:
        v.co.z *= h/.5
    freeform.panel(ctx,src,20)
    panels.append(ctx.object)
for p in panels:
    p.select_set(True)
freeform.assemble(ctx)
obj = ctx.object
def op(key):
    assert bpy.ops.stitch.board(action=key)=={'FINISHED'}
def select():
    for src in ctx.objects_in_mode:
        bm = bmesh.from_edit_mesh(src.data)
        for e in bm.edges:
            e.select_set(all(v.co.x<0 for v in e.verts))
        bmesh.update_edit_mesh(src.data)
def wires():
    return sum(e.is_loose for e in obj.data.edges)
op('OPEN')
select()
op('SEW')
assert wires()==26,wires()
before = [v.co.copy() for v in obj.data.vertices]
for v in bmesh.from_edit_mesh(ctx.object.data).verts:
    v.co.x *= 1.1
op('UPDATE')
assert wires()==26 and any((v.co-p).length>.01 for v,p in zip(obj.data.vertices,before))
select()
op('REMOVE')
assert not wires()
select()
op('REVERSE')
assert wires()==26
select()
op('REMOVE')
assert not wires()
select()
op('SEW')
op('DONE')
assert ctx.object==obj
for i in range(1,6):
    ctx.scene.frame_set(i)
    obj.evaluated_get(ctx.evaluated_depsgraph_get())
print("Pattern board passed")
