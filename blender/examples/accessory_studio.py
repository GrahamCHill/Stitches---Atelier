import sys,os,bpy,math
from mathutils import Vector,Euler
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
scene=ctx.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Soft fill")
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.28,.29,.34,1)
scene.view_settings.look='AgX - Medium High Contrast'
def light(pos,energy,width,height,color):
    bpy.ops.object.light_add(type='AREA',location=pos)
    ob=ctx.object
    ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=energy
    ob.data.color=color
    ob.data.shape='RECTANGLE'
    ob.data.size=width
    ob.data.size_y=height
light((-.38,-.26,.43),6,.32,.48,(1,.89,.76))
light((.28,.42,.47),9,.32,.12,(.83,.91,1))
light((.52,-.21,.17),4,.06,.40,(1,.86,.68))
def platform(x,y,z,w,d,h,color):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z-h/2))
    ob=ctx.object
    ob.dimensions=(w,d,h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bevel=ob.modifiers.new('Soft edge','BEVEL')
    bevel.width=.002
    bevel.segments=4
    mat=bpy.data.materials.new('Slate')
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=.67
    ob.data.materials.append(mat)
platform(0,0,0,2,2,.035,(.025,.036,.047))
platform(0,.28,.035,1,.58,.04,(.041,.053,.068))
s=scene.stitch_accessory
def add(kind,pos,rot=(0,0,0),**settings):
    s.kind=kind
    s.sides=12
    s.metal='GOLD'
    s.jewel=True
    s.size=13
    for k,v in settings.items():
        setattr(s,k,v)
    scene.cursor.location=pos
    bpy.ops.stitch.accessory(action='CREATE')
    obj=ctx.object
    obj.rotation_euler=rot
    s.path.rotation_euler=rot
    s.path.hide_set(True)
    return obj
add('BELT',(-.007,.117,.0595),(0,0,-.22),width=35)
add('CHAIN',(-.104,-.124,.005),(0,0,.09),length=49,drop=0,width=6.2,size=17,tilt=1.57)
add('BEADS',(-.104,-.118,.004),(0,0,.09),length=36,drop=0,width=6,jewel=False)
add('BRACELET',(.093,-.077,.005),(0,0,-.42),length=24,width=10,metal='SILVER')
add('RING',(.055,-.152,.010),(-.52,0,.32),length=7.2,width=4.3)
add('HOOP',(.122,-.164,.002),(math.pi/2,0,0),length=12,width=3.2)
add('HOOP',(.149,-.159,.006),(1.37,.09,0),length=12,width=3.2)
bpy.ops.object.camera_add(location=(0,-.78,.88))
cam=scene.camera=ctx.object
cam.rotation_euler=(Vector((0,.016,.028))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=.539
cam.data.clip_start=.002
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
        space.clip_start=.001
ctx.preferences.filepaths.save_version=0
scene.render.filepath='//Accessories.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Accessories.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
