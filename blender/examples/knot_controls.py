# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a fresh background Blender from repository root. Use -- --render to capture."""
import bpy,sys,os,math
sys.path.insert(0, os.path.abspath("blender"))
from mathutils import Vector

import stitch
from stitch.tools import activate
from stitch.presentation import mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc=ctx.scene

sc.frame_end=48
sc.render.fps=12
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
# Select a render device for this process only, without saving user preferences.
prefs=ctx.preferences.addons['cycles'].preferences
if 'OPTIX' in {item[0] for item in prefs.get_device_types(ctx)}:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for device in prefs.devices:
            device.use=device.type=='OPTIX'
        sc.cycles.device='GPU'
        sc.cycles.denoiser='OPTIX'
sc.render.resolution_x=720
sc.render.resolution_y=640
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.035,.046,.063)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.27,.31,1)
for pos,power,size,color in [
    ((-1.5,-1.65,1.7),100,1.3,(1,.87,.71)),
    ((1.3,-1.4,.66),50,1.2,(.75,.86,1)),
    ((.2,.43,1.45),100,.85,(1,.87,.68))]:
    bpy.ops.object.light_add(type='AREA', location=pos)
    lamp=ctx.object
    lamp.rotation_euler=(Vector((0,0,.25))-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy=power
    lamp.data.size=size
    lamp.data.color=color
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,.64,.25),rotation=(math.pi/2,0,0))
ctx.object.data.materials.append(mat('Charcoal',(.028,.037,.042)))

verts=[]
faces=[]
for line in open('blender/assets/mannequin.obj'):
    if line.startswith('v '):
        x,y,z=map(float,line.split()[1:4])
        u=max(0,min(1,(abs(x)-1.65)/1.45)) if y>0 else 0
        side=1 if x>0 else -1
        verts.append((x*.094+side*u*.018,(.35-z)*.084+u*max(0,abs(x)-3)*.067,(y-1.23)*.096-u*.018))
    if line.startswith('g helper'): break
    if line.startswith('f '):faces.append([int(a.split('/')[0])-1 for a in line.split()[1:]])
verts_body=verts
scene=ctx.scene
scene.cursor.location.z=.468
assert bpy.ops.stitch.wrap(kind='SCARF',width=.157,depth=.166,band=.083,length=.088,simulate=True)=={'FINISHED'}
scarf=ctx.object
assert len(scarf.data.materials)==2 and scarf.data.uv_layers
body=stitch.create(ctx,'Mannequin',verts_body[:max(map(max,faces))+1],faces,(0,0,0))
body.data.materials.append(mat('Graphite mannequin',(.16,.145,.135)))
for face in body.data.polygons:face.use_smooth=True

body.modifiers.new('Torso','COLLISION')
body.collision.thickness_outer=.003
bpy.ops.object.camera_add(location=(.19,-4,.43))
cam=sc.camera=ctx.object
cam.rotation_euler=(Vector((0,-.11,.29))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=.618
root=scarf['atelier_knot']
left,right=[m.object for m in scarf.modifiers if m.type=='HOOK']
for pin,col in zip((root,left,right),((1,.87,.57),(.06,.42,.85),(.12,.74,.49))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.006,location=pin.matrix_world.translation+Vector((0,-.066,0)))
    marker=ctx.object
    marker.name="Demo marker "+pin.name
    marker.parent=pin
    marker.matrix_parent_inverse=pin.matrix_world.inverted()
    marker.data.materials.append(mat('Control',col))
    marker.hide_set(True)
for pin,keys in [(root,[(1,0,0),(13,.036,-.023),(30,.036,-.023),(46,0,0)]),
                 (left,[(13,0,0),(23,.012,.01),(34,0,0)]),
                 (right,[(22,0,0),(32,-.012,-.011),(43,0,0)])]:
    activate(ctx,pin)
    rest=pin.location.copy()
    for frame,x,z in keys:
        sc.frame_set(frame)
        pin.location=rest+Vector((x,0,z) if pin==root else (x,z,0))
        if pin==root:pin.rotation_euler.y=x*9
        bpy.ops.stitch.pin_action(action='KEY')
activate(ctx,root)
sc.frame_set(1)
if '--render' in sys.argv:
    sc.render.filepath=os.path.abspath('frames/knot_pins/pose###')
    bpy.ops.render.render(animation=True)
