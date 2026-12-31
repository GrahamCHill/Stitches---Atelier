# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with Blender --background --factory-startup --python-exit-code 1 -P blender/examples/coat_hangers.py"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender'))
import stitch
stitch.register()
ctx=bpy.context
scene=ctx.scene
for obj in list(scene.objects):
    obj.hide_render=True
    obj.hide_set(True)
s=scene.atelier
s.pattern='PLAIN'
s.stamp="STITCHES"
s.frames=12
s.peg=True
scene.stitch.length=66
for i,cut in enumerate(['TEE','GOWN']):
    scene.cursor.location=(.82*i-.41,0,0)
    s.base=[(.035,.092,.135),(.31,.038,.063)][i]
    before=scene.stitch.style,s.hanger
    assert bpy.ops.stitch.rack(cut=cut)=={'FINISHED'}
    obj=ctx.active_object
    assert obj['atelier_hung'] and obj['atelier_source'].hide_render
    assert any(child.name.startswith('Hanger') for child in obj.children)
    assert before==(scene.stitch.style,s.hanger)
    print('Hanging',obj.name,obj.dimensions[:])
bpy.ops.mesh.primitive_plane_add(size=10,location=(0,.18,0),rotation=(1.5707963,0,0))
wall=bpy.data.materials.new('Limestone')
wall.diffuse_color=(.56,.51,.45,1)
ctx.object.data.materials.append(wall)
bpy.ops.object.camera_add(location=(.17,-4,.06))
scene.camera=ctx.object
scene.camera.rotation_euler=(Vector((0,0,-.035))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.type='ORTHO'
scene.camera.data.ortho_scale=1.86
for loc,energy,size in [((-1.4,-1.6,1.9),155,1.35),((1.5,-1,.55),55,1)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    ctx.object.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    ctx.object.data.energy=energy
    ctx.object.data.size=size
scene.world.color=(.31,.31,.31)
scene.render.engine='CYCLES'
scene.cycles.samples=10
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.resolution_x=1440
scene.render.resolution_y=1120
out=root/'artifacts'
out.mkdir(exist_ok=True)
scene.render.filepath=str(out/'coat-hangers.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'coat-hangers.blend'))
bpy.ops.render.render(write_still=True)
