"""Generate a collection through the installed actions. Run from project root."""
import bpy,sys,os,math
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch.presentation import box,mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
ctx.preferences.filepaths.save_version=0
s=sc.stitch
a=sc.atelier
colors=[
(.012,.029,.058),(.21,.051,.022),(.042,.118,.101),(.052,.085,.105),(.16,.14,.088),(.31,.159,.075),
(.26,.11,.087),(.12,.16,.21),(.06,.12,.16),(.37,.23,.14),(.125,.086,.132),(.083,.11,.077),(.19,.09,.039)]
cuts=['TEE','GOWN','FLUTE','JACKET','CARGO','HOODIE','CROP','DRESS','TOP','BIAS','HIGHLOW','SKIRT','PEPLUM']
patterns=['STRIPE','PLAIN','CHECK','PLAIN','PLAIN','PLAIN','VERTICAL','CHECK','STRIPE','PLAIN','PLAIN','VERTICAL','PLAIN']
hero=os.environ.get('GROUP','hero')=='hero'
start,stop=(0,3) if hero else (3,13)
items=[]
for i in range(start,stop):
    s.style=cuts[i]
    s.density=36 if hero else 24
    s.folds=.22 if i==0 else .5
    s.length=60 if i!=2 else 68
    s.flare=70
    for action in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=action)
    src=ctx.object
    a.pattern=patterns[i]
    a.base=colors[i]
    a.accent=(.78,.69,.53) if i==0 else (.37,.295,.176)
    a.duty=.27 if i==0 else .12
    a.repeat=38.46 if i==0 else 28
    a.thread=tuple(c*1.65 for c in colors[i])
    a.frames=16 if hero else 18
    a.quality=6 if hero else 4
    a.tab=i in (0,3,4,5)
    a.label=s.style not in {'JACKET','HOODIE','GOWN'}
    bpy.ops.stitch.atelier(action='HANG')
    item=ctx.object
    items.append(item)
    source=item.name
    print(source,tuple(round(v,3) for v in item.dimensions),flush=True)
    item.location.x=((i-start)%(3 if hero else 5)-(1 if hero else 2))*(.91 if hero else 1.22)
    hook=next(c for c in item.children if c.name.startswith('Hanger'))
    item.location.z=.51-hook.location.z-(0 if hero else 1.53*((i-start)//5))
    src.location=item.location
    src.hide_viewport=True
    src.hide_render=True
    ctx.view_layer.update()

sc.render.engine='CYCLES'
sc.cycles.samples=10 if hero else 4
sc.cycles.use_denoising=True
sc.render.resolution_x=2040 if hero else 1920
sc.render.resolution_y=1120 if hero else 1020
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.21,.23,.29,1)
sc.view_settings.look='AgX - Medium High Contrast'
box(ctx,None,'Plaster',(0,.23,0),(12,.02,10),mat('Wall',(.52,.48,.40),.9))
for x in ([-1.7,.1,1.9] if hero else [-3,-1,1,3]):
    for row in range(1 if hero else 2):
        bpy.ops.object.light_add(type='AREA',location=(x,-1.12,1.24-row*1.63))
        ob=ctx.object
        ob.rotation_euler=Vector((.83,1.12,-1.12)).to_track_quat('-Z','Y').to_euler()
        ob.data.energy=77
        ob.data.size=.55
        ob.data.color=(1,.86,.73)
bpy.ops.object.camera_add(location=(.26,-6,-.03 if hero else -.85))
cam=sc.camera=ctx.object
cam.rotation_euler=Vector((-.26,6,-.05)).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=2.91 if hero else 6.24
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
name='Atelier-Trio' if hero else 'Atelier-Range'
sc.render.filepath='//'+name+'.png'
stitch.tools.activate(ctx,items[0])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),relative_remap=False)
if not os.environ.get('SAVE_ONLY'):
    bpy.ops.render.render(write_still=True)
