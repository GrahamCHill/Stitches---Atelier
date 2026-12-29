import os,sys,bpy,bmesh
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
def run(action):
    bpy.ops.stitch.tool(action=action)
panels=[]
sources=[]
for side in [-1,1]:
    half=[(.255,-.22),(.23,.02),(.25,.21),(.208,.25),(.19,.34),(.19,.40),(.10,.44),(.082,.41),(.05,.39)]
    if side==1:
        half[-2:]=[(.08,.43),(.05,.425)]
    path=half+[(0,.38 if side<0 else .42)]+[(-x,z) for x,z in reversed(half)]
    src=stitch.create(ctx,'Front outline' if side==-1 else 'Back outline',[(x,0,z) for x,z in path],[],(side*.32,0,0))
    mesh=src.data
    mesh.edges.add(len(path))
    for i,e in enumerate(mesh.edges):
        e.vertices=(i,(i+1)%len(path))
    mesh.update()
    sources.append(src)
    run('PANEL')
    ob=ctx.object
    ob.location=(.95,side*.035,0)
    if side>0:
        ob.rotation_euler.z=3.14159265
    panels.append(ob)
panels[0].select_set(True)
ctx.scene.cursor.location=(.95,0,0)
run('ASSEMBLE')
obj=ctx.object
obj.name="Custom top"
bpy.ops.object.mode_set(mode='EDIT')
for side in [-1,1]:
    for shoulder in [False,True]:
        bpy.ops.mesh.select_all(action='DESELECT')
        bm=bmesh.from_edit_mesh(obj.data)
        for v in bm.verts:
            x,y,z=v.co
            if v.is_boundary and side*x>.01 and ((.099<abs(x)<.191 and z>.399) if shoulder else (abs(x)>.224 and z<.211)):
                v.select_set(True)
        bmesh.update_edit_mesh(obj.data)
        run('JOIN')
        if shoulder:
            run('PIN')
bpy.ops.object.mode_set(mode='OBJECT')
for src in sources:
    src.hide_set(False)
    src.show_in_front=True
obj.show_wire=True
from mathutils import Euler
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_rotation=Euler((1.570796,0,0)).to_quaternion()
        space.region_3d.view_perspective='ORTHO'
        space.region_3d.view_location=(.32,0,.10)
        space.region_3d.view_distance=1.65
        space.show_region_ui=True
ctx.preferences.filepaths.save_version=0
ctx.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("Pattern-Workshop.blend"))
for i in range(2,9):
    ctx.scene.frame_set(i)
assert max(obj.evaluated_get(ctx.evaluated_depsgraph_get()).dimensions)<2
print("Custom workshop ready")
