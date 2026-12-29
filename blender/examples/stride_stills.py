"""Render alternate views from Stride.blend, playing from the cache start."""
import bpy,os,math
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=7
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
prefs=bpy.context.preferences.addons['cycles'].preferences
if 'OPTIX' in [v[0] for v in prefs.get_device_types(bpy.context)]:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
def take(name,x,y,z,angle,width,w,h):
    cam=sc.camera
    cam.location=(x,y,z)
    cam.rotation_euler=(math.pi/2-.105,0,angle)
    cam.data.ortho_scale=width
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=os.path.abspath(name+'.png')
    bpy.ops.render.render(write_still=True)
for frame in range(1,76):
    sc.frame_set(frame)
    if frame==24:take('Stride-back',-1.935,6,1.98,math.pi,1.12,960,800)
    if frame==33:take('Stride-walk',-1.29,-6,1.91,0,2.35,1650,940)
    if frame==69:take('Stride-run',0,-7,1.67,0,5.24,2240,980)
    if frame==75:take('Stride-skirt',1.29,-6,1.51,0,2.53,1650,1020)
