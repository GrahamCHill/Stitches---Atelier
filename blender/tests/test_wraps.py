# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys, bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
scene=ctx.scene
s=scene.stitch
s.style='JACKET'
s.density=40
for action in ('DRAFT','SEW'):bpy.ops.stitch.build(action=action)
src=ctx.object
verts=[v.co.copy() for v in src.data.vertices]
assert bpy.ops.stitch.wrap(kind='WAIST',simulate=True)=={'FINISHED'}
wrap=ctx.object
assert all(a==v.co for a,v in zip(verts,src.data.vertices))
assert len(wrap.data.vertices)==len(verts) and wrap.data.uv_layers
assert [m.type for m in wrap.modifiers][:3]==['HOOK','HOOK','CLOTH']
assert wrap.vertex_groups.get('Wrap support')
layout=wrap.data.attributes['stitch_layout']
for part in (3,4):
    tips=[v.co.x for v,attr in zip(wrap.data.vertices,layout.data) if attr.vector.z==part and attr.vector.x>.98]
    assert tips and (max(tips)<0 if part==3 else min(tips)>0)
    bend=[v.co.x for v,attr in zip(wrap.data.vertices,layout.data) if attr.vector.z==part]
    assert max(bend)>.03 if part==3 else min(bend)<-.03
src.hide_set(True)
src.hide_render=True
scene.cursor.location.z=.449
assert bpy.ops.stitch.wrap(kind='SCARF',width=.157,depth=.166,band=.083,length=.088,simulate=True)=={'FINISHED'}
scarf=ctx.object
assert len(scarf.data.materials)==2 and scarf.data.uv_layers
assert [m.type for m in scarf.modifiers][:3]==['HOOK','HOOK','CLOTH']
from mathutils.bvhtree import BVHTree
for obj in (wrap,scarf):
    points=[v.co for v in obj.data.vertices]
    faces=[tuple(p.vertices) for p in obj.data.polygons]
    bvh=BVHTree.FromPolygons(points,faces)
    hits=[(a,b) for a,b in bvh.overlap(bvh) if a<b and set(faces[a]).isdisjoint(faces[b])]
    assert not hits,(obj.name,hits[:3])
from stitch.tools import activate
root=scarf['atelier_knot']
activate(ctx,root)
bpy.ops.stitch.pin_action(action='KEY')
scene.frame_set(5)
root.location.x+=.012
bpy.ops.stitch.pin_action(action='KEY')
for f in range(1,6):
    scene.frame_set(f)
    for obj in (scarf,wrap):
        mesh=obj.evaluated_get(ctx.evaluated_depsgraph_get()).data
        assert max(v.co.length for v in mesh.vertices)<2
        if obj==scarf:
            k=next(v.index for v in obj.data.vertices if any(g.group==1 and g.weight>.999 for g in v.groups))
            if f==1:start=mesh.vertices[k].co.x
            if f==5:assert abs(mesh.vertices[k].co.x-start-.012)<.001
scene.frame_set(1)
print('Scarf and waist tie passed',flush=True)

root.animation_data_clear()
import bmesh
for obj in (wrap,scarf):
    for m in obj.modifiers:m.show_viewport=m.type=='HOOK'
    root=obj['atelier_knot']
    a,b=obj.modifiers[:2]
    def peak(m):
        idx=obj.vertex_groups[m.vertex_group].index
        return next(v.index for v in obj.data.vertices if any(g.group==idx and g.weight>.999 for g in v.groups))
    def coords():
        ctx.view_layer.update()
        mesh=obj.evaluated_get(ctx.evaluated_depsgraph_get()).data
        return [mesh.vertices[peak(m)].co.copy() for m in (a,b)]
    orig=coords()
    for pos,m in zip(orig,(a,b)):assert (pos-obj.data.vertices[peak(m)].co).length<1e-5
    root.location.x+=.02
    for pos,start in zip(coords(),orig):assert abs(pos.x-start.x-.02)<1e-5
    activate(ctx,root)
    bpy.ops.stitch.pin_action(action='RESET')
    a.object.location.x+=.01
    left,right=coords()
    assert abs(left.x-orig[0].x-.01)<1e-5 and (right-orig[1]).length<1e-5
activate(ctx,scarf)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(scarf.data)
bm.verts.ensure_lookup_table()
bm.verts[0].select_set(True)
bmesh.update_edit_mesh(scarf.data)
assert bpy.ops.stitch.fabric_pin()=={'FINISHED'}
ctrl=ctx.object
assert ctrl['manual_pin']
assert bpy.ops.stitch.pin_action(action='KEY')=={'FINISHED'}
assert ctrl.animation_data.action
assert bpy.ops.stitch.pin_action(action='CLEAR')=={'FINISHED'}
assert scarf.modifiers[2].settings.vertex_group_mass=='Wrap support'
print("Movable pins passed")
