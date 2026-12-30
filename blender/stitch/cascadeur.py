# SPDX-License-Identifier: GPL-3.0-or-later
"""Exchange skinned garments and joint animation via FBX."""
from pathlib import Path
import bpy
from bpy_extras.io_utils import ExportHelper, ImportHelper


def restore(ctx, selected, active):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in selected:
        obj.select_set(True)
    ctx.view_layer.objects.active = active


def send(ctx, path, animation):
    selected, active = list(ctx.selected_objects), ctx.object
    meshes = [obj for obj in selected if obj.type == 'MESH']
    rigs = {obj.find_armature() for obj in meshes}
    if len(rigs) != 1 or None in rigs:
        raise ValueError('Select skinned meshes sharing one armature')
    rig = rigs.pop()
    if not rig.visible_get():
        raise ValueError('Unhide the armature before export')
    for obj in meshes:
        deform = {g.index for g in obj.vertex_groups if g.name in rig.data.bones}
        if not any(g.group in deform and g.weight > 0 for v in obj.data.vertices for g in v.groups):
            raise ValueError('Missing bone weights on ' + obj.name)
    try:
        restore(ctx, [*meshes, rig], rig)
        result = bpy.ops.export_scene.fbx(filepath=path, use_selection=True,
            object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, add_leaf_bones=False,
            axis_forward='-Z', axis_up='Y', apply_unit_scale=True, bake_anim=animation,
            bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
            bake_anim_step=1., bake_anim_simplify_factor=0.)
        if 'FINISHED' not in result:
            raise ValueError('FBX export failed')
    finally:
        restore(ctx, selected, active)


def hierarchy(rig):
    return {b.name: b.parent.name if b.parent else None for b in rig.data.bones}


def receive(ctx, path, motion_only):
    selected, active = list(ctx.selected_objects), ctx.object
    target = active if active and active.type == 'ARMATURE' else active.find_armature() if active else None
    if motion_only and not target:
        raise ValueError('Activate the original armature or a skinned garment')
    before = set(bpy.data.objects)
    frame = ctx.scene.frame_current
    keep = False
    try:
        result = bpy.ops.import_scene.fbx(filepath=path, use_anim=True,
            automatic_bone_orientation=False, ignore_leaf_bones=False, anim_offset=0.)
        if 'FINISHED' not in result:
            raise ValueError('FBX import failed')
        if not motion_only:
            keep = True
            return
        rigs = [o for o in bpy.data.objects if o not in before and o.type == 'ARMATURE']
        if len(rigs) != 1 or hierarchy(rigs[0]) != hierarchy(target):
            raise ValueError('Bone names and parents must match. Import as a new scene instead')
        src = rigs[0].animation_data
        if not src or not src.action:
            raise ValueError('The returned rig has no joint animation')
        dst = target.animation_data_create()
        old, old_slot = dst.action, dst.action_slot
        try:
            dst.action = src.action
            if src.action_slot:
                dst.action_slot = src.action_slot
        except Exception:
            dst.action = old
            if old_slot:
                dst.action_slot = old_slot
            raise
        if old:
            old.use_fake_user = True
        dst.action.name = Path(path).stem + ' • Cascadeur'
    finally:
        if not keep:
            for obj in set(bpy.data.objects) - before:
                bpy.data.objects.remove(obj, do_unlink=True)
            restore(ctx, selected, active)
            ctx.scene.frame_set(frame)


class STITCH_OT_send(bpy.types.Operator, ExportHelper):
    bl_idname = 'stitch.to_cascadeur'
    bl_label = 'Export selection for Cascadeur'
    filename_ext = '.fbx'
    filter_glob: bpy.props.StringProperty(default='*.fbx', options={'HIDDEN'})
    animation: bpy.props.BoolProperty(name='Include scene range', default=True)

    def execute(self, ctx):
        try:
            send(ctx, self.filepath, self.animation)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_OT_receive(bpy.types.Operator, ImportHelper):
    bl_idname = 'stitch.from_cascadeur'
    bl_label = 'Import Cascadeur FBX'
    bl_options = {'UNDO'}
    filter_glob: bpy.props.StringProperty(default='*.fbx', options={'HIDDEN'})
    motion_only: bpy.props.BoolProperty(name='Apply motion to active rig', default=False)

    def execute(self, ctx):
        try:
            receive(ctx, self.filepath, self.motion_only)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_exchange(bpy.types.Panel):
    bl_label = 'Cascadeur • FBX'
    bl_category = 'Stitches — Atelier'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    def draw(self, ctx):
        ui = self.layout
        ui.enabled = ctx.mode == 'OBJECT'
        ui.operator('stitch.to_cascadeur')
        ui.operator('stitch.from_cascadeur')


classes = (STITCH_OT_send, STITCH_OT_receive, STITCH_PT_exchange)
