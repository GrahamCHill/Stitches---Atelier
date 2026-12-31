# SPDX-License-Identifier: GPL-3.0-or-later
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch

bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context

for turns in range(4,0,-1):
    bpy.ops.stitch.wrap(loops=turns,simulate=turns==1)
    scarf=ctx.object
    assert scarf.data.uv_layers and len(scarf.data.materials)==2
    faces=[tuple(p.vertices) for p in scarf.data.polygons]
    tree=BVHTree.FromPolygons([v.co for v in scarf.data.vertices],faces)
    assert not any(a<b and set(faces[a]).isdisjoint(faces[b]) for a,b in tree.overlap(tree)),turns
    ends=[scarf.data.vertices[i].co for i in (8,-9)]
    assert ends[0].x<0<ends[1].x and max(v.z for v in ends)<-.3
    assert not any(m.type=='HOOK' for m in scarf.modifiers)

cloth=next(m for m in scarf.modifiers if m.type=='CLOTH')
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(scarf.data)
bm.verts.ensure_lookup_table()
bm.verts[0].select_set(True)
bmesh.update_edit_mesh(scarf.data)
assert bpy.ops.stitch.fabric_pin()=={'FINISHED'}
ctrl=ctx.object
assert ctrl['manual_pin'] and scarf.modifiers[0].type=='HOOK'
start=ctrl.location.copy()
bpy.ops.stitch.pin_action(action='KEY')
ctx.scene.frame_set(5)
ctrl.location.x+=.03
bpy.ops.stitch.pin_action(action='KEY')
for frame in range(1,6):
    ctx.scene.frame_set(frame)
assert abs(ctrl.location.x-start.x-.03)<1e-5
bpy.ops.stitch.pin_action(action='RESET')
assert (ctrl.location-start).length<1e-5
bpy.ops.stitch.pin_action(action='CLEAR')
assert cloth.settings.vertex_group_mass=='Wrap support'
assert not any(m.type=='HOOK' for m in scarf.modifiers)

bpy.ops.stitch.ribbon(kind='BOW',simulate=True)
assert len(ctx.object.children)==5
assert sum(m.type=='CLOTH' for c in ctx.object.children for m in c.modifiers)==2
bpy.ops.stitch.ribbon(kind='RIBBON',simulate=True)
assert ctx.object.modifiers[0].type=='CLOTH'

s=ctx.scene.stitch
for style in ('TEE','HOODIE','JACKET'):
    s.style=style
    bpy.ops.stitch.build(action='DRAFT')
    assert ctx.object['sleeve_steps']>0
    bpy.ops.stitch.build(action='SEW')
    assert ctx.object['stitched']

s.style='GOWN'
s.density=28
s.sleeve_length=30
bpy.ops.stitch.build(action='DRAFT')
src=ctx.object
n,rows,_,_,arm=map(int,src['draft'])
first=2*(n+1)*(rows+1)
cols=2*arm+1
steps=src['sleeve_steps']
assert len(src.data.vertices)==first+2*cols*(steps+1)

def spans():
    stitch.sew(ctx,src)
    mesh=ctx.object.data
    layout=mesh.attributes['stitch_layout'].data
    for slot in (3,4):
        cuff=[v.co for v,a in zip(mesh.vertices,layout) if a.vector.z==slot and a.vector.x>.999]
        assert len(cuff)==cols-1
        yield max((a-b).length for a in cuff for b in cuff)

left,right=spans()
row=first+steps*cols
center=src.data.vertices[row+arm].co.x
for v in src.data.vertices[row:row+cols]:
    v.co.x=center+1.2*(v.co.x-center)
src.data.update()
wide,other=spans()
assert wide>left*1.1 and abs(right-other)<1e-5
print('Scarves, ribbons and pins passed',flush=True)
