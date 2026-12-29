import bpy,os,sys,bmesh
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
def run(action):
    assert bpy.ops.stitch.tool(action=action)=={'FINISHED'}
panels=[]
sources=[]
for side in (-1,1):
    run('OUTLINE')
    bpy.ops.object.mode_set(mode='OBJECT')
    src=ctx.object
    sources.append(src)
    src.data.vertices[2].co.x=.15
    run('PANEL')
    ctx.object.location.y=.08*side
    panels.append(ctx.object)
    assert len(ctx.object.data.polygons)>30
panels[0].select_set(True)
run('ASSEMBLE')
obj=ctx.object
pts=[v.co.copy() for v in obj.data.vertices]
run("REFRESH")
assert max((v.co-p).length for v,p in zip(obj.data.vertices,pts))<.0001
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(obj.data)
for v in bm.verts:
    if abs(v.co.x+.2)<.0001:
        v.select_set(True)
bmesh.update_edit_mesh(obj.data)
run("JOIN")
run("PIN")
run("UNPIN")
bpy.ops.object.mode_set(mode='OBJECT')
edges=sum(e.is_loose for e in obj.data.edges)
assert edges>=20
sources[0].data.vertices[2].co.x=.25
run("REFRESH")
assert max((v.co-p).length for v,p in zip(obj.data.vertices,pts))>.08
assert sum(e.is_loose for e in obj.data.edges)==edges
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_mode(type='FACE')
bm=bmesh.from_edit_mesh(obj.data)
for f in bm.faces:
    p=f.calc_center_median()
    if abs(p.x)<.08 and abs(p.z)<.09 and p.y<0:
        f.select_set(True)
bmesh.update_edit_mesh(obj.data)
run("POCKET")
bpy.ops.object.mode_set(mode='OBJECT')
assert sum(e.is_loose for e in obj.data.edges)>edges
run('REFRESH')
bpy.ops.stitch.build(action='GAME')
assert not any(e.is_loose for e in ctx.object.data.edges)
print('FREEFORM PASS')
