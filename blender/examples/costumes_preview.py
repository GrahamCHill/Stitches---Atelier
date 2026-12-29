"""Render the seven editable costume blocks from a factory-startup Blender scene."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "blender"))
import stitch

bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.resolution_x = 1800
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Softbox fill")
scene.world.color = (.22, .23, .25)

steel = (.105, .135, .15)
brass = (.56, .31, .095)
for kind, x, z, color in [
    ("KIMONO", -1.78, .14, (.015, .095, .10)),
    ("SURCOAT", -.56, .14, (.21, .037, .035)),
    ("SOCKS", -.56, .23, (.065, .043, .035)),
    ("CUIRASS", .57, .14, steel),
    ("BRACERS", .57, -.52, steel),
    ("PAULDRONS", 1.65, .10, steel),
    ("GREAVES", 1.65, .42, steel),
]:
    scene.cursor.location = (x, 0, z)
    bpy.ops.stitch.costume(style=kind, cloth=color, border=brass)
    bpy.context.object.rotation_euler.z = .27

bpy.ops.mesh.primitive_plane_add(size=12, location=(0, .56, 1), rotation=(1.570796, 0, 0))
wall = bpy.data.materials.new("Warm stone")
wall.diffuse_color = (.31, .27, .22, 1)
bpy.context.object.data.materials.append(wall)
target = Vector((0, 0, 1.00))
for pos, power, width, height, color in [
    ((-2.9, -2.3, 3.6), 420, 2.2, 2.8, (1, .88, .74)),
    ((2.9, -1.4, 2.9), 215, .65, 3.2, (.77, .86, 1)),
    ((.25, .28, 2.7), 105, 3.2, .26, (1, .9, .72)),
]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    lamp = bpy.context.object
    lamp.data.shape = "RECTANGLE"
    lamp.data.size, lamp.data.size_y = width, height
    lamp.data.energy, lamp.data.color = power, color
    lamp.rotation_euler = (target-lamp.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add(location=(0, -10, 2.6))
cam = scene.camera = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 5.36
cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = str(root / "frames" / "costume-studio.png")
bpy.ops.render.render(write_still=True)
stitch.unregister()
