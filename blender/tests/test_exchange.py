# SPDX-License-Identifier: GPL-3.0-or-later
import json
import sys
import tempfile
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stitch
stitch.register()
ctx = bpy.context
scene = ctx.scene
scene.frame_end = 4
bpy.ops.object.armature_add()
rig = ctx.object
bone = rig.pose.bones[0]
bone.keyframe_insert('location', frame=1)
bone.location.x = .12
bone.keyframe_insert('location', frame=4)
scene.frame_set(1)
bpy.ops.mesh.primitive_cube_add(size=.2, location=(0, 0, 1))
pad = ctx.object
bpy.ops.object.empty_add(location=(0, .1, 1))
second = ctx.object
bpy.ops.mesh.primitive_grid_add(x_subdivisions=5, y_subdivisions=5, size=.5)
obj = ctx.object
group = obj.vertex_groups.new(name=bone.name)
group.add(list(range(len(obj.data.vertices))), 1., 'REPLACE')
obj.modifiers.new('Rig', 'ARMATURE').object = rig
pins = obj.vertex_groups.new(name='Prior')
pins.add([2], .35, 'REPLACE')
cloth = obj.modifiers.new('Drape', 'CLOTH')
cloth.settings.vertex_group_mass = pins.name
scene.stitch.rigid_target = pad
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.object.mode_set(mode='OBJECT')
for v in obj.data.vertices:
    v.select = v.index in (0, 1)
bpy.ops.object.mode_set(mode='EDIT')
assert bpy.ops.stitch.rigid_anchor() == {'FINISHED'}
bpy.ops.object.mode_set(mode='OBJECT')
assert obj.vertex_groups[cloth.settings.vertex_group_mass].weight(0) == 1.
scene.stitch.rigid_target = second
for v in obj.data.vertices:
    v.select = v.index == 3
assert bpy.ops.stitch.rigid_anchor() == {'FINISHED'}
second.location.y += .05
local = pad.matrix_world.inverted() @ obj.data.vertices[0].co
pad.location.x = .18
pad.rotation_euler.z = .45
ctx.view_layer.update()
scene.frame_set(2)
ev = obj.evaluated_get(ctx.evaluated_depsgraph_get())
assert abs(ev.data.vertices[3].co.y - obj.data.vertices[3].co.y - .05) < .001
assert (ev.data.vertices[0].co - pad.matrix_world @ local).length < .001, ev.data.vertices[0].co
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    scene.stitch.folder = folder
    scene.stitch.engine_format = 'GLB'
    assert bpy.ops.stitch.engine_export() == {'FINISHED'}
    assert len(list(root.glob('*.glb'))) == 1 and not list(root.glob('*.stc'))
    scene.stitch.engine_physics = True
    assert bpy.ops.stitch.engine_export() == {'FINISHED'}
    stc, = root.glob('*.stc')
    assert stc.with_suffix('.glb').exists()
    metadata = json.loads(stc.with_suffix('.skin.json').read_text())
    assert [t['target'] for t in metadata['rigid_blender_local']] == [pad.name, second.name]
    assert float(stc.read_text().splitlines()[1].split()[-1]) == 1.
    for fmt, label in [('UNITY', 'Unity'), ('UNREAL', 'Unreal')]:
        scene.stitch.engine_format = fmt
        for skinned in (False, True):
            setting = scene.stitch
            setting.engine_skin = skinned
            setting.engine_physics = skinned
            setting.engine_clip = skinned
            prior = set((root/label).glob('*'))
            assert bpy.ops.stitch.engine_export() == {'FINISHED'}
            package, = set((root/label).glob('*')) - prior
            meta = json.loads((package/'atelier.json').read_text())
            assert meta['engine']==label and bool(meta['simulation'])==skinned
            for part in meta['simulation']:
                assert (package/part['mesh']).exists() and (package/part['binding']).exists()
            model = package/meta['model']
            before = set(bpy.data.objects)
            frame = scene.frame_current
            assert bpy.ops.import_scene.fbx(filepath=str(model), anim_offset=0.)=={'FINISHED'}
            added = set(bpy.data.objects) - before
            garment, = [o for o in added if o.type=='MESH']
            assert bool(garment.find_armature())==skinned
            if skinned:
                returned=garment.find_armature()
                assert returned.animation_data.action and returned.data.bones.get(bone.name)
                assert len(garment.vertex_groups)>0
                scene.frame_set(1)
                assert abs(garment.dimensions.x-.5)<.001, garment.dimensions
            else:
                assert len(garment.data.vertices)==len(obj.data.vertices)
            for o in added:bpy.data.objects.remove(o,do_unlink=True)
            scene.frame_set(frame)
            stitch.cascadeur.restore(ctx,[obj],obj)
        print(label,'FBX round trip passed')
    assert bpy.ops.stitch.rigid_anchor(remove=True) == {'FINISHED'}
    assert cloth.settings.vertex_group_mass == 'Prior'
    assert abs(pins.weight(2)-.35) < .001
    path = str(root / 'garment.fbx')
    assert bpy.ops.stitch.to_cascadeur(filepath=path) == {'FINISHED'}
    original = rig.animation_data.action
    count = len(bpy.data.objects)
    assert bpy.ops.stitch.from_cascadeur(filepath=path, motion_only=True) == {'FINISHED'}
    assert len(bpy.data.objects) == count and original != rig.animation_data.action
    scene.frame_set(4)
    assert abs(bone.location.x-.12) < .001, bone.location
    assert bpy.ops.stitch.from_cascadeur(filepath=path) == {'FINISHED'}
    assert any(o.type == 'MESH' and o != obj and o.find_armature() for o in scene.objects)
print('Rigid attachments and garment exchange passed')
