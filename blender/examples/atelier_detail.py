import bpy,os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Atelier.blend'))
s=bpy.context.scene
for obj in s.objects:
    if obj.type=='FONT' and obj.name.startswith('Deboss'):
        obj.data.body='STITCHES'
cam=s.camera
target=Vector((0,0,.349))
cam.location=(.134,-.61,.47)
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=78
cam.data.dof.focus_distance=(target-cam.location).length-.011
cam.data.dof.aperture_fstop=5.6
s.cycles.samples=12
s.render.resolution_x=1200
s.render.resolution_y=800
s.render.filepath='//frames/Atelier-Detail.png'
bpy.ops.render.render(write_still=True)
