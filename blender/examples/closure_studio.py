import bpy,sys,os
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch.presentation import box,mat,hanger
from stitch import drape,atelier,closures
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
ctx.preferences.filepaths.save_version=0
s=sc.stitch
a=sc.atelier
items=[]
for i,color in enumerate([(.36,.155,.078),(.036,.102,.099)]):
    s.style='JACKET'
    s.density=36
    s.opening=1.1 if not i else 2.5
    for action in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=action)
    obj=ctx.object
    items.append(obj)
    top,lower=drape.place(obj,a)
    obj.data.update()
    a.base=color
    a.thread=tuple(k*1.7 for k in color)
    a.pattern='PLAIN'
    a.thickness=a.levels=0
    a.relax=2
    a.hanger_z=-6
    closures.cloth(obj).settings.bending_stiffness=4
    atelier.style(obj,a)
    hanger(ctx,obj,a,top,lower)
    next(c for c in obj.children if c.name.startswith('Hanger')).scale=(.87,.42,1)
    obj.location=((i-.5)*1.05,0,.31-top)
    ctx.view_layer.update()
    stitch.tools.activate(ctx,obj)
    if not i:
        f=sc.stitch_trim
        f.kind='BUTTON'
        f.placement='GARMENT'
        f.diameter=24
        f.inset=15
        f.start=15
        f.spacing=96
        f.count=6
        bpy.ops.stitch.trim()
    else:
        sc.stitch_closures.amount=75
        bpy.ops.stitch.closure(action='ZIP')
    print(obj.name,obj.dimensions[:],flush=True)
sc.render.engine='CYCLES'
sc.cycles.samples=7
sc.cycles.use_denoising=True
sc.render.resolution_x=1600
sc.render.resolution_y=920
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.23,.29,1)
sc.view_settings.look='AgX - Medium High Contrast'
box(ctx,None,'Plaster',(0,.24,0),(12,.02,10),mat('Wall',(.52,.48,.40),.9))
for x in (-1.4,-.24,.86):
    bpy.ops.object.light_add(type='AREA',location=(x,-.9,1.25))
    ob=ctx.object
    ob.rotation_euler=Vector((.83,.9,-1.12)).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=54
    ob.data.size=.52
    ob.data.color=(1,.86,.73)
bpy.ops.object.camera_add(location=(.18,-6,.07))
cam=sc.camera=ctx.object
cam.rotation_euler=Vector((-.18,6,-.07)).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=2.2
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
sc.render.filepath=os.path.abspath('Closures.png')
stitch.tools.activate(ctx,items[1])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Closures.blend'),relative_remap=False)
for frame in range(1,13):
    sc.frame_set(frame)
bpy.ops.render.render(write_still=True)
cam.location=(.525,-5,-.035)
cam.rotation_euler=Vector((0,5,0)).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.78
sc.render.resolution_x=540
sc.render.resolution_y=1560
cam.data.ortho_scale=.78
sc.render.filepath=os.path.abspath('Zip-detail.png')
bpy.ops.render.render(write_still=True)
