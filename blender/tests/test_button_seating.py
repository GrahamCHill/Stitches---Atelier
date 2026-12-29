"""Registration and seating on a sloped placket beyond the local origin."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'blender'))
import stitch
from stitch import closures,trim
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch
s.style='JACKET'
s.density=28
s.opening=6
for action in ('DRAFT','SEW'):
    bpy.ops.stitch.build(action=action)
jacket=ctx.object
for v in jacket.data.vertices:
    v.co.x+=.25+.085*v.co.z
jacket.data.update()
jacket.location=(.13,-.2,.07)
jacket.rotation_euler.z=.4
ctx.view_layer.update()
cfg=ctx.scene.stitch_trim
cfg.kind='BUTTON'
cfg.placement='GARMENT'
cfg.start=18
cfg.spacing=82
cfg.diameter=19
cfg.inset=15
cfg.count=5
cfg.align_links=True
for sign,edge in [(-1,'LEFT'),(1,'RIGHT')]:
    cfg.edge=edge
    placements=list(trim.placements(ctx,jacket,cfg))
    assert len(placements)==5
    for p,n,_ in placements:
        idx=min(closures.pairs(jacket),key=lambda ij:abs(jacket.data.vertices[ij[int(sign>0)]].co.z-p.z))[int(sign>0)]
        v=jacket.data.vertices[idx].co
        assert abs(p.x-v.x-sign*.015)<.001 and abs(p.z-v.z)<.001,(edge,p,v)
        assert n.y<0
cfg.edge='CENTER'
try:
    list(trim.placements(ctx,jacket,cfg))
except ValueError as error:
    assert 'centre is open' in str(error)
else:
    raise AssertionError('Placed a button through a gap')
cfg.align_links=False
cfg.edge='RIGHT'
heights=[p.z for p,n,_ in trim.placements(ctx,jacket,cfg)]
assert all(abs(a-b-.082)<.001 for a,b in zip(heights,heights[1:]))
cfg.align_links=True
cfg.edge='LEFT'
expected=list(trim.placements(ctx,jacket,cfg))
assert bpy.ops.stitch.trim()=={'FINISHED'}
ctx.view_layer.update()
items=closures.row_items(jacket)
assert len(items)==len(expected)
for p,n,_ in expected:
    target=jacket.matrix_world@p
    item=min(items,key=lambda o:(o.matrix_world.translation-target).length)
    assert (item.matrix_world.translation-target).length<.0001
    assert abs(jacket.data.vertices[item['stitch_pair'][0]].co.z-p.z)<.001
    assert ((item.matrix_world.to_3x3()@trim.OUT).normalized()).dot((jacket.matrix_world.to_3x3()@n).normalized())>.999
print('Button seating and edge registration passed')
stitch.unregister()
