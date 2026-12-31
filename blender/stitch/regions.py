# SPDX-License-Identifier: GPL-3.0-or-later
"""Simulate only free vertices plus their pinned boundary on a separate mesh."""
import bpy
import bmesh
from mathutils import Matrix

KEY="atelier_free_region"


def transfer(proxy, name):
    tree=bpy.data.node_groups.new("Atelier • Partial cloth","GeometryNodeTree")
    for direction in ("INPUT","OUTPUT"):
        tree.interface.new_socket(name="Geometry",in_out=direction,socket_type="NodeSocketGeometry")
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    src=node("NodeGroupInput",-350,350)
    dst=node("NodeGroupOutput",420,350)
    move=node("GeometryNodeSetPosition",180,350)
    info=node("GeometryNodeObjectInfo",-620,0)
    info.transform_space='RELATIVE'
    info.inputs["Object"].default_value=proxy
    index=node("GeometryNodeInputNamedAttribute",-620,-320)
    index.data_type='INT'
    index.inputs["Name"].default_value=name
    sample=node("GeometryNodeSampleIndex",-250,30)
    sample.data_type='FLOAT_VECTOR'
    sample.domain='POINT'
    pos=node("GeometryNodeInputPosition",-620,-220)
    # Index zero in the stored map denotes frozen vertices. Map k+1 to k.
    sub=node("ShaderNodeMath",-420,-300)
    sub.operation='SUBTRACT'
    sub.inputs[1].default_value=1
    link(index.outputs[0],sub.inputs[0])
    link(sub.outputs[0],sample.inputs["Index"])
    link(pos.outputs[0],sample.inputs["Value"])
    link(info.outputs["Geometry"],sample.inputs["Geometry"])
    link(src.outputs[0],move.inputs[0])
    link(index.outputs[0],move.inputs["Selection"])
    link(sample.outputs["Value"],move.inputs["Position"])
    link(move.outputs[0],dst.inputs[0])
    return tree


def freeze(ctx,obj,cloth,locked):
    if not locked or len(locked)==len(obj.data.vertices):
        raise ValueError("Select the fixed part and leave some vertices free")
    if cloth.point_cache.is_baked:
        raise ValueError("Free the cloth bake first")
    if obj.data.users!=1:
        raise ValueError("Make the garment mesh single-user first")
    slot=obj.modifiers.find(cloth.name)
    if any(m.type not in {'ARMATURE','LATTICE','HOOK','SMOOTH','CORRECTIVE_SMOOTH',
                          'SURFACE_DEFORM','MESH_DEFORM','SHRINKWRAP','CAST','SIMPLE_DEFORM'}
           and not (m.type=='NODES' and m.node_group and 'atelier_anchor' in m.node_group)
           for m in list(obj.modifiers)[:slot]):
        raise ValueError("Keep only topology-preserving deformers before Cloth")
    keep=set(range(len(obj.data.vertices)))-locked
    for poly in obj.data.polygons:
        if any(i not in locked for i in poly.vertices):
            keep.update(poly.vertices)
    for edge in obj.data.edges:
        if any(i not in locked for i in edge.vertices):
            keep.update(edge.vertices)
    if len(keep)==len(obj.data.vertices):
        raise ValueError("Select a larger region with an interior beyond the pinned border")
    if not any(set(p.vertices)<=keep and not set(p.vertices)<=locked for p in obj.data.polygons):
        raise ValueError("Leave a panel of fabric free")
    if any(m.type=='MULTIRES' for m in obj.modifiers):
        raise ValueError("Apply or remove Multires before creating a reduced mesh")
    proxy=obj.copy()
    proxy.data=obj.data.copy()
    proxy.name=obj.name+" • Active cloth"
    ctx.collection.objects.link(proxy)
    if proxy.animation_data:proxy.animation_data_clear()
    proxy.constraints.clear()
    proxy.parent=obj
    proxy.parent_type='OBJECT'
    proxy.matrix_parent_inverse=Matrix.Identity(4)
    proxy.matrix_basis=Matrix.Identity(4)
    proxy.hide_render=True
    for m in list(proxy.modifiers)[slot+1:]:
        proxy.modifiers.remove(m)
    bm=bmesh.new()
    bm.from_mesh(proxy.data)
    original=bm.verts.layers.int.new("atelier_source_index")
    for v in bm.verts:v[original]=v.index
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
    bm.verts.index_update()
    lookup={v[original]:v.index for v in bm.verts}
    bm.verts.layers.int.remove(original)
    bm.to_mesh(proxy.data)
    bm.free()
    sim=proxy.modifiers[slot]
    pins=proxy.vertex_groups.get(sim.settings.vertex_group_mass)
    if not pins:
        pins=proxy.vertex_groups.new(name="Fixed border")
        sim.settings.vertex_group_mass=pins.name
    if keep & locked:
        pins.add([lookup[i] for i in keep & locked],1.,'REPLACE')
    attr=obj.data.attributes.new(KEY,'INT','POINT')
    for i,j in lookup.items():
        if i not in locked:attr.data[i].value=j+1
    nodes=obj.modifiers.new("Atelier • Free cloth only",'NODES')
    nodes.node_group=transfer(proxy,attr.name)
    obj.modifiers.move(obj.modifiers.find(nodes.name),slot+1)
    obj[KEY]=dict(proxy=proxy,attribute=attr.name,modifier=nodes.name,cloth=cloth.name,
                  viewport=cloth.show_viewport,render=cloth.show_render)
    cloth.show_render=cloth.show_viewport=False
    proxy.hide_set(True)
    ctx.scene.frame_set(ctx.scene.frame_start)
    return len(keep)


def restore(obj):
    data=obj[KEY]
    cloth=obj.modifiers.get(data['cloth'])
    if not cloth:
        raise ValueError("Restore the original Cloth modifier name first")
    cloth.show_viewport=bool(data['viewport'])
    cloth.show_render=bool(data['render'])
    mod=obj.modifiers.get(data['modifier'])
    if mod:
        tree=mod.node_group
        obj.modifiers.remove(mod)
        if tree and not tree.users:bpy.data.node_groups.remove(tree)
    attr=obj.data.attributes.get(data['attribute'])
    if attr:obj.data.attributes.remove(attr)
    proxy=data.get('proxy')
    del obj[KEY]
    if proxy and proxy.parent==obj:
        mesh=proxy.data
        bpy.data.objects.remove(proxy,do_unlink=True)
        if not mesh.users:bpy.data.meshes.remove(mesh)


class STITCH_OT_freeze_region(bpy.types.Operator):
    bl_idname='stitch.freeze_region'
    bl_label="Freeze selected cloth"
    bl_options={'REGISTER','UNDO'}
    release:bpy.props.BoolProperty(default=False)

    def execute(self,ctx):
        obj=ctx.object
        if not obj or obj.type!='MESH':return {'CANCELLED'}
        edit=ctx.mode=='EDIT_MESH'
        if edit:bpy.ops.object.mode_set(mode='OBJECT')
        try:
            if self.release and KEY in obj:
                restore(obj)
                ctx.scene.frame_set(ctx.scene.frame_start)
            else:
                cloth=next((m for m in obj.modifiers if m.type=='CLOTH'),None)
                if not cloth or KEY in obj:raise ValueError("Select a garment with an unused Cloth modifier")
                n=freeze(ctx,obj,cloth,{v.index for v in obj.data.vertices if v.select})
                self.report({'INFO'},f"Simulating {n} of {len(obj.data.vertices)} vertices including the pinned border")
        except ValueError as err:
            if edit:bpy.ops.object.mode_set(mode='EDIT')
            self.report({'ERROR'},str(err))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_regions(bpy.types.Panel):
    bl_label="Simulation regions"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="Stitches — Atelier"
    def draw(self,ctx):
        if ctx.object and KEY in ctx.object:
            self.layout.operator("stitch.freeze_region",text="Restore full simulation").release=True
        else:
            self.layout.label(text="Select fixed vertices in Edit Mode")
            row=self.layout.row()
            row.enabled=ctx.mode=='EDIT_MESH' and len(ctx.objects_in_mode)==1
            row.operator("stitch.freeze_region")


classes=(STITCH_OT_freeze_region,STITCH_PT_regions)
