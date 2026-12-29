import os,sys,bpy,math
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
scene=ctx.scene
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.render.resolution_x=1440
scene.render.resolution_y=840
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Soft fill")
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.31,.32,.36,1)
scene.view_settings.look='AgX - Medium High Contrast'
for x,y,z,power,size in [(-1.6,-1.5,1.7,88,1.15),(1.7,-.9,.65,50,.89),(.3,.3,1.85,105,1.4)]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    ob=ctx.object
    ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=power
    ob.data.size=size
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,.48,0),rotation=(math.pi/2,0,0))
mat=bpy.data.materials.new("Stone")
mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.41,.40,.36,1)
ctx.object.data.materials.append(mat)
s=scene.stitch
for cut,x,z,angle,color in [('HOODIE',-.55,-.21,1.21,(.056,.097,.121)),('TEE',.56,-.087,.91,(.48,.32,.19))]:
    scene.cursor.location=(x,0,z)
    s.style=cut
    s.angle=angle
    s.fabric=color
    s.hem=24
    s.density=40
    for action in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=action)
    bpy.ops.stitch.tool(action='FINISH')
    obj=ctx.object
    obj.rotation_euler.z=.21 if x<0 else -.21
    obj.modifiers['Drape'].show_render=False
    obj.modifiers['Drape'].show_viewport=False
    obj.show_wire=False
bpy.ops.object.camera_add(location=(0,-5,.54))
cam=scene.camera=ctx.object
cam.rotation_euler=(Vector((0,0,.018))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=2.24
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
ctx.preferences.filepaths.save_version=0
scene.render.filepath='//Knit.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Knit.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
