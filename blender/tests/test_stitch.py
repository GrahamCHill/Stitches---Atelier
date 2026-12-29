import bpy, sys, os, bmesh
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx = bpy.context
for cut, _, _ in stitch.CUTS:
    ctx.scene.frame_set(1)
    ctx.scene.stitch.style = cut
    for action in ('DRAFT','SEW','GAME'):
        assert bpy.ops.stitch.build(action=action) == {'FINISHED'}
        if action == 'SEW':
            ctx.scene.frame_set(2)
    mesh = ctx.object.data
    assert mesh.uv_layers.active and all(0 <= x <= 1 for d in mesh.uv_layers.active.data for x in d.uv)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(len(f.verts)==3 and f.calc_area()>1e-10 for f in bm.faces)
    assert all(e.is_boundary or e.is_contiguous for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    print(cut,len(bm.faces))
    bm.free()
stitch.unregister()
