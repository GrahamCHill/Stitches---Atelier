import bpy,os
from mathutils import Vector
sc=bpy.context.scene
for name,x,z in [('Kimono',-1.9,.27),('Surcoat',-.43,.27),('Cuirass',.68,.27),('Pauldrons',1.77,.27),('Greaves',1.77,.45),('Bracers',.68,-.39),('Socks',-.43,.29)]:
 o=sc.objects[name]
 o.location=(x,0,z)
 o.rotation_euler.z=.29
cam=bpy.data.cameras.new('Camera')
o=bpy.data.objects.new('Camera',cam)
sc.collection.objects.link(o)
sc.camera=o
cam.type='ORTHO'
cam.ortho_scale=5.6
o.location=(0,-10,3.35)
o.rotation_euler=(Vector((0,0,1.06))-o.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=1600
sc.render.resolution_y=650
sc.render.resolution_percentage=100
sc.display.shading.color_type='MATERIAL'
sc.display.shading.show_cavity=True
sc.display.shading.background_type='WORLD'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.25,.29,.33)
sc.render.filepath=os.path.abspath('Costume41.png')
bpy.ops.render.render(write_still=True)
