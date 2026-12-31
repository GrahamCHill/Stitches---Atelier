# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a new background Blender process from the repository root."""
import bpy,sys
from mathutils import Vector
from pathlib import Path

if not bpy.app.background:
    raise RuntimeError("Use a new Blender background process for this example")
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender'))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
scene=ctx.scene
scene.world=bpy.data.worlds.new('Window')
scene.world.color=(.12,.13,.16)

def block(at,dims,col,r):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=ctx.object
    o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mat=bpy.data.materials.new('Studio')
    mat.diffuse_color=(*col,1)
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
    o.data.materials.append(mat)
    bevel=o.modifiers.new('Soft edge','BEVEL')
    bevel.width=r
    bevel.segments=6
    return o

def fabric(kind,pos,col,w,h,d,spacing,folds=6):
    scene.cursor.location=pos
    bpy.ops.stitch.interior(kind=kind,width=w,height=h,depth=d,spacing=spacing,folds=folds,color=col)
    bpy.ops.stitch.live_cut(action='SEW')
    return ctx.object

block((0,1,1.5),(10,.12,4),(.61,.53,.41),.01)
block((0,0,-.045),(9,9,.09),(.38,.25,.16),.01)
block((.36,0,.34),(2.14,.94,.22),(.54,.44,.33),.07).modifiers.new('Seat','COLLISION')
block((.36,.41,.68),(2.14,.18,.82),(.52,.43,.33),.08).modifiers.new('Back','COLLISION')
for x in (-.56,1.26):
    for y in (-.36,.33):
        block((x,y,.12),(.07,.07,.24),(.095,.045,.022),.016)
fabric('CURTAIN',(-1.02,.74,2.35),(.048,.21,.19),1.46,2.31,.14,.035,8)
for x,w,h,col,tilt in [(-.23,.64,.58,(.43,.116,.043),-.09),(.42,.51,.47,(.82,.53,.25),.11)]:
    o=fabric('CUSHION',(x,.055,.458+h/2),col,w,h,.21,.018)
    o.rotation_euler=(1.17,tilt,tilt)
    cloth=o.modifiers['Drape'].settings
    cloth.effector_weights.gravity=.28
    cloth.uniform_pressure_force=4
    cloth.bending_stiffness=2
o=fabric('THROW',(1.025,-.27,.51),(.105,.232,.25),.55,1.1,.1,.023)
o.rotation_euler.z=-.13

def face(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for loc,energy,size in [((3,-1,3.7),285,2.0),((-2.7,-1.8,2.2),140,2.4)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    lamp=ctx.object
    lamp.data.energy=energy
    lamp.data.shape='DISK'
    lamp.data.size=size
    face(lamp,(0,0,.7))
bpy.ops.object.camera_add(location=(2.1,-4.23,1.86))
scene.camera=ctx.object
face(scene.camera,(-.06,0,.76))
scene.camera.data.lens=48
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=1440
scene.render.resolution_y=800
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=93
(root/'frames').mkdir(exist_ok=True)
scene.render.filepath=str(root/'frames'/'room-textiles.jpg')
import bmesh
for frame in range(1,16):
    scene.frame_set(frame)
    ctx.view_layer.update()
    for obj in scene.objects:
        if not obj.hide_get() and obj.get('cut')=='CUSHION':
            shell=bmesh.new()
            shell.from_mesh(obj.evaluated_get(ctx.evaluated_depsgraph_get()).data)
            volume=shell.calc_volume(signed=True)
            shell.free()
            assert volume>.015,(frame,obj.name,volume)
            print(frame,obj.name,round(volume,5),flush=True)
bpy.ops.render.render(write_still=True)
