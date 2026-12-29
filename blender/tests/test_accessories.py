import os,sys,bpy,bmesh
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch_accessory
def validate():
    mesh=ctx.object.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert min(f.calc_area() for f in bm.faces)>1e-12
    assert all(0<=x<=1 for l in mesh.uv_layers.active.data for x in l.uv)
    print(s.kind,len(bm.verts),ctx.object['guide_length_cm'])
    bm.free()
for kind,_ in stitch.accessories.STYLES:
    s.kind=kind
    ctx.scene.cursor.location=(.4,-.3,1.1)
    bpy.ops.stitch.accessory(action='CREATE')
    assert (ctx.object.location-ctx.scene.cursor.location).length < 1e-6
    validate()
    assert abs(ctx.object['guide_length_cm']/s.length-1)<.01
    s.path.data.splines[0].use_cyclic_u=False
    s.path.data.splines[0].bezier_points[3].co.z+=.003
    bpy.ops.stitch.accessory(action='BUILD')
    validate()
s.kind='BELT'
bpy.ops.stitch.build(action="DRAFT")
bpy.ops.stitch.build(action="SEW")
bpy.ops.stitch.accessory(action='FIT')
validate()
assert 80<ctx.object['guide_length_cm']<100
stitch.unregister()
