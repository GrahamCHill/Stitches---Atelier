"""Render the footwear collection with background Blender from the repository root."""
from pathlib import Path
import bpy, bmesh, sys
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender'))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
sc.render.engine='CYCLES'
sc.cycles.samples=16
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
prefs=ctx.preferences.addons['cycles'].preferences
if 'OPTIX' in {item[0] for item in prefs.get_device_types(ctx)}:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for d in prefs.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU'
        sc.cycles.denoiser='OPTIX'
sc.render.resolution_x=1600
sc.render.resolution_y=940
sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.21,.225,.24)
styles=[
    ('TRAINER',(.62,.57,.43),(.026,.112,.095)),
    ('BOOT',(.24,.072,.02),(.068,.019,.009)),
    ('LOAFER',(.105,.019,.019),(.042,.009,.009)),
    ('SANDAL',(.36,.175,.073),(.15,.034,.012)),
    ('SLIDE',(.042,.066,.08),(.022,.115,.15)),
    ('SOCKS',(.072,.138,.104),(.68,.54,.31))]
for i,(style,c,a) in enumerate(styles):
    sc.cursor.location=((i%3-1)*.395,.21-.435*(i//3),0)
    bpy.ops.stitch.footwear(style=style,foot='L',upper=c,accent=a,sole=29 if style=='BOOT' else 19)
    ob=ctx.object
    ob.rotation_euler.z=-.93
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    print(style,len(bm.faces),sum(not e.is_manifold for e in bm.edges),min(f.calc_area() for f in bm.faces),flush=True)
    bm.free()
bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,-.0005))
m=bpy.data.materials.new('Stone')
m.diffuse_color=(.42,.37,.305,1)
ctx.object.data.materials.append(m)
target=Vector((-.057,-.05,.048))
for pos,power,size,color in [((-.75,-.5,1.25),34,.85,(1,.86,.68)),((.8,-.25,.8),15,.7,(.78,.88,1)),((.26,1,.7),32,.48,(1,.85,.68))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=ctx.object
    lamp.data.energy=power
    lamp.data.size=size
    lamp.data.color=color
    lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(-.057,-2,1.52))
cam=sc.camera=ctx.object
cam.data.type='ORTHO'
cam.data.ortho_scale=1.23
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=str(root/'frames'/'footwear.png')
bpy.ops.render.render(write_still=True)
stitch.unregister()
