# SPDX-License-Identifier: GPL-3.0-or-later
"""Rigid object constraints upstream of the cloth solver."""
import bpy
from . import closures

KEY = 'atelier_anchor'


def bindings(obj):
    for m in obj.modifiers:
        if m.type == 'NODES' and m.node_group and KEY in m.node_group:
            yield m, m.node_group[KEY]


def metadata(obj):
    result = []
    for mod, key in bindings(obj):
        target = mod.node_group.nodes['Rigid target'].inputs['Object'].default_value
        if not target:
            raise ValueError('Missing rigid target on ' + obj.name)
        mask = obj.data.attributes[key].data
        local = obj.data.attributes[key + '_local'].data
        result.append(dict(target=target.name, vertices=[
            [i, *local[i].vector] for i, flag in enumerate(mask) if flag.value]))
    return result


def make_nodes(target, key):
    tree = bpy.data.node_groups.new('Atelier • ' + target.name, 'GeometryNodeTree')
    tree[KEY] = key
    for direction in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        return n
    link = tree.links.new
    src = node('NodeGroupInput', -600, 250)
    dst = node('NodeGroupOutput', 320, 250)
    move = node('GeometryNodeSetPosition', 40, 250)
    info = node('GeometryNodeObjectInfo', -620, -320)
    info.name = 'Rigid target'
    info.transform_space = 'RELATIVE'
    info.inputs['Object'].default_value = target
    transform = node('FunctionNodeTransformPoint', -240, -140)
    for name, dtype, socket, y in [(key, 'BOOLEAN', move.inputs['Selection'], 80),
            (key + '_local', 'FLOAT_VECTOR', transform.inputs[0], -120)]:
        attr = node('GeometryNodeInputNamedAttribute', -620, y)
        attr.data_type = dtype
        attr.inputs['Name'].default_value = name
        link(attr.outputs['Attribute'], socket)
    link(info.outputs['Transform'], transform.inputs[1])
    link(transform.outputs[0], move.inputs['Position'])
    link(src.outputs[0], move.inputs[0])
    link(move.outputs[0], dst.inputs[0])
    return tree


def attach(ctx, obj, cloth, target):
    parent = target
    while parent:
        if parent == obj:
            raise ValueError('Choose a target independent of the garment')
        parent = parent.parent
    if not target or target not in list(ctx.scene.objects):
        raise ValueError('Choose a rigid object in this scene')
    ids = [v.index for v in obj.data.vertices if v.select]
    if not ids:
        raise ValueError('Select cloth vertices in Edit Mode')
    if obj.data.users > 1:
        raise ValueError('Make the garment mesh single-user before binding')
    for _, key in bindings(obj):
        if any(obj.data.attributes[key].data[i].value for i in ids):
            raise ValueError('Selection already includes rigid pins')
    evaluated = obj.evaluated_get(ctx.evaluated_depsgraph_get())
    if len(evaluated.data.vertices) != len(obj.data.vertices):
        raise ValueError('Disable topology-changing modifiers before binding')
    matrix = target.matrix_world.inverted() @ evaluated.matrix_world
    points = [matrix @ evaluated.data.vertices[i].co for i in ids]
    mask = obj.data.attributes.new('.atelier_pin', 'BOOLEAN', 'POINT')
    key = mask.name
    obj.data.attributes.new(key + '_local', 'FLOAT_VECTOR', 'POINT')
    for i, point in zip(ids, points):
        obj.data.attributes[key].data[i].value = True
        obj.data.attributes[key + '_local'].data[i].vector = point
    tree = make_nodes(target, key)
    m = obj.modifiers.new('Atelier • ' + target.name, 'NODES')
    m.node_group = tree
    obj.modifiers.move(obj.modifiers.find(m.name), obj.modifiers.find(cloth.name))
    if 'atelier_pin_group' not in obj:
        old = cloth.settings.vertex_group_mass
        obj['atelier_previous_pins'] = old
        group = obj.vertex_groups.new(name='Atelier rigid pins')
        obj['atelier_pin_group'] = group.name
        if old:
            source = obj.vertex_groups[old].index
            weights = [(v.index, g.weight) for v in obj.data.vertices for g in v.groups if g.group == source]
            for i, weight in weights:
                group.add([i], weight, 'REPLACE')
        cloth.settings.vertex_group_mass = group.name
    obj.vertex_groups[obj['atelier_pin_group']].add(ids, 1., 'REPLACE')
    obj.data.update()


def detach(obj, cloth):
    for m, key in list(bindings(obj)):
        tree = m.node_group
        obj.modifiers.remove(m)
        if not tree.users:
            bpy.data.node_groups.remove(tree)
        for name in [key, key + '_local']:
            attr = obj.data.attributes.get(name)
            if attr:
                obj.data.attributes.remove(attr)
    if 'atelier_pin_group' in obj:
        group = obj.vertex_groups.get(obj['atelier_pin_group'])
        cloth.settings.vertex_group_mass = obj['atelier_previous_pins']
        if group:
            obj.vertex_groups.remove(group)
        del obj['atelier_pin_group'], obj['atelier_previous_pins']


class STITCH_OT_anchor(bpy.types.Operator):
    bl_idname = 'stitch.rigid_anchor'
    bl_label = 'Attach selected vertices'
    bl_options = {'REGISTER', 'UNDO'}
    remove: bpy.props.BoolProperty(default=False)

    def execute(self, ctx):
        obj = ctx.object
        cloth = closures.cloth(obj) if obj and obj.type == 'MESH' else None
        if not cloth or cloth.point_cache.is_baked or ctx.mode not in ('EDIT_MESH', 'OBJECT'):
            self.report({'ERROR'}, 'Use a cloth mesh with an unbaked cache')
            return {'CANCELLED'}
        edit = obj.mode == 'EDIT'
        if edit:
            bpy.ops.object.mode_set(mode='OBJECT')
        try:
            if self.remove:
                detach(obj, cloth)
            else:
                attach(ctx, obj, cloth, ctx.scene.stitch.rigid_target)
        except (ValueError, RuntimeError, KeyError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if edit:
                bpy.ops.object.mode_set(mode='EDIT')
        return {'FINISHED'}


class STITCH_PT_anchor(bpy.types.Panel):
    bl_label = 'Armour and rigid attachments'
    bl_category = 'Stitches — Atelier'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    def draw(self, ctx):
        ui = self.layout
        ui.prop(ctx.scene.stitch, 'rigid_target')
        ui.label(text='Select cloth vertices in Edit Mode')
        row = ui.row()
        row.enabled = ctx.mode == 'EDIT_MESH'
        row.operator('stitch.rigid_anchor')
        if ctx.object and 'atelier_pin_group' in ctx.object:
            ui.operator('stitch.rigid_anchor', text='Detach all rigid pins').remove = True


classes = (STITCH_OT_anchor, STITCH_PT_anchor)
