import bpy,bmesh,sys,os,math
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
cfg=ctx.scene.stitch_trim
cfg.bar=True
def add():
    before=set(bpy.data.objects)
    assert bpy.ops.stitch.trim()=={'FINISHED'}
    pieces=set(bpy.data.objects)-before
    for ob in pieces:
        mesh=ob.data
        assert mesh.uv_layers.active and all(0<=v<=1 for uv in mesh.uv_layers.active.data for v in uv.uv)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert min(f.calc_area() for f in bm.faces)>1e-12
        bm.free()
        assert all(math.isfinite(c) for v in mesh.vertices for c in v.co)
    print(cfg.kind,len(pieces),len(ctx.object.data.vertices))
    return pieces
for key in stitch.trim.KINDS:
    cfg.kind=key
    cfg.stripes=key in {'TIE','BOW','RIBBON'}
    add()
s=ctx.scene.stitch
s.style='JACKET'
s.density=24
for mode in ('DRAFT','SEW'):
    bpy.ops.stitch.build(action=mode)
ctx.scene.atelier.frames=6
bpy.ops.stitch.atelier(action='HANG')
garment=ctx.object
cfg.placement='GARMENT'
for key in stitch.trim.KINDS:
    stitch.tools.activate(ctx,garment)
    cfg.kind=key
    cfg.count=5
    cfg.start=22
    cfg.spacing=89
    pieces=add()
    assert all(p.parent==garment for p in pieces)
    if key=='CUFF':
        assert len(pieces)==2
    if key=='BUTTON':
        assert len(pieces)==5 and all(p.location.x>0 for p in pieces)
print("Trim passed")
bpy.ops.mesh.primitive_grid_add(x_subdivisions=8,y_subdivisions=8,size=.3)
custom=ctx.object
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.stitch.atelier(action='EDGE')
bpy.ops.object.mode_set(mode='OBJECT')
assert custom.vertex_groups['Front support'].weight(0)==1
bpy.ops.stitch.atelier(action='HANG')
assert ctx.object.get('atelier_hung')
for cut in ['TEE','DRESS','HOODIE','GOWN']:
    s.style=cut
    s.split=True
    s.sleeve_length=54
    for mode in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=mode)
    assert ctx.object.get('split')
    bm=bmesh.new()
    bm.from_mesh(ctx.object.data)
    assert all(v.is_manifold for v in bm.verts)
    bm.free()
    bpy.ops.stitch.atelier(action='HANG')
    o=ctx.object
    assert all(abs(v.co.x)>.005 for v,l in zip(o.data.vertices,o.data.attributes['stitch_layout'].data)
               if l.vector.z==-1 and abs(l.vector.x)<1e-6)
print('Front support passed')
