# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate a render surface while retaining the original cloth and trim binds."""
import bpy

def proxy(o,name):
    ob=bpy.data.objects.new(name,bpy.data.meshes.new(name))
    o.users_collection[0].objects.link(ob)
    ob.matrix_world=o.matrix_world.copy()
    ob.parent=o
    ob.matrix_parent_inverse=o.matrix_world.inverted()
    group=bpy.data.node_groups.new(name,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    source=group.nodes.new('GeometryNodeObjectInfo')
    source.inputs['Object'].default_value=o
    source.transform_space='RELATIVE'
    output=group.nodes.new('NodeGroupOutput')
    output.location.x=300
    group.links.new(source.outputs['Geometry'],output.inputs['Geometry'])
    ob.modifiers.new('Evaluated surface','NODES').node_group=group
    return ob

def voxel(ob,size):
    rem=ob.modifiers.new('Continuous shell','REMESH')
    rem.mode='VOXEL'
    rem.voxel_size=size
    rem.use_smooth_shade=True
    return rem

def expand(ob,d):
    mod=ob.modifiers.new('Margin','DISPLACE')
    mod.mid_level=0
    mod.strength=d

def surface(o,hem=.027):
    body=o.modifiers['Fit | Clearance'].target
    ob=proxy(o,'Shell '+o['cut'])
    ob['shell']=o['cut']
    if o['cut']=='TEE':
        group=ob.modifiers[0].node_group
        def node(kind):return group.nodes.new(kind)
        def link(a,b):group.links.new(a,b)
        pos=node('GeometryNodeInputPosition').outputs[0]
        axes=node('ShaderNodeSeparateXYZ')
        link(pos,axes.inputs[0])
        flat=node('ShaderNodeVectorMath')
        flat.operation='MULTIPLY'
        link(pos,flat.inputs[0])
        flat.inputs[1].default_value=(1,1,0)
        unit=node('ShaderNodeVectorMath')
        unit.operation='NORMALIZE'
        link(flat.outputs[0],unit.inputs[0])
        falloff=node('ShaderNodeMapRange')
        link(axes.outputs[2],falloff.inputs[0])
        for i,v in enumerate((-.05,.13,hem,0),1):falloff.inputs[i].default_value=v
        offset=node('ShaderNodeVectorMath')
        offset.operation='SCALE'
        link(unit.outputs[0],offset.inputs[0])
        link(falloff.outputs[0],offset.inputs['Scale'])
        move=node('GeometryNodeSetPosition')
        link(offset.outputs[0],move.inputs['Offset'])
        link(next(n for n in group.nodes if n.type=='OBJECT_INFO').outputs['Geometry'],move.inputs['Geometry'])
        link(move.outputs[0],next(n for n in group.nodes if n.type=='GROUP_OUTPUT').inputs[0])
    if o.data.materials and o.data.materials[0]:ob.data.materials.append(o.data.materials[0])
    sol=ob.modifiers.new('Fabric','SOLIDIFY')
    sol.thickness=.009
    sol.offset=-.25
    guard=ob.modifiers.new('Lining clearance','SHRINKWRAP')
    guard.target=body
    guard.wrap_mode='OUTSIDE'
    guard.offset=.0035
    voxel(ob,.0048)
    smooth=ob.modifiers.new('Finish','SMOOTH')
    smooth.factor=.6
    smooth.iterations=2
    mask=proxy(body,'Lining limit')
    mask['stitch_mask']=True
    mask.hide_render=True
    mask.hide_set(True)
    expand(mask,.0016)
    boolean=ob.modifiers.new('Lining cut','BOOLEAN')
    boolean.operation='DIFFERENCE'
    boolean.solver='FLOAT'
    boolean.object=mask
    weld=ob.modifiers.new('Join cut edges','WELD')
    weld.merge_threshold=.000035
    ob['stitch_render_surface']=True
    ob['source_render_hidden']=o.hide_render
    ob['source_hidden']=o.hide_get()
    o.hide_render=True
    o.hide_set(True)
    return ob

def contacts(o,dg,layer=None):
    """Count non-adjacent face pairs, body pairs and optional layer pairs."""
    from mathutils.bvhtree import BVHTree
    ev=o.evaluated_get(dg)
    mesh=ev.data
    if not mesh.polygons:
        raise ValueError('Empty render surface')
    bvh=BVHTree.FromObject(o,dg)
    def other_tree(ob):
        target=ob.evaluated_get(dg)
        mat=ev.matrix_world.inverted()@target.matrix_world
        return BVHTree.FromPolygons([mat@v.co for v in target.data.vertices],
                                    [p.vertices[:] for p in target.data.polygons])
    pairs=sum(a<b and set(mesh.polygons[a].vertices).isdisjoint(mesh.polygons[b].vertices)
              for a,b in bvh.overlap(bvh))
    body=o.modifiers['Lining clearance'].target
    return pairs,len(bvh.overlap(other_tree(body))),len(bvh.overlap(other_tree(layer))) if layer else 0


class STITCH_OT_surface(bpy.types.Operator):
    bl_idname='stitch.render_surface'
    bl_label='Create render surface'
    bl_description='Keep the source cloth, add a variable-topology surface for rendering only'
    bl_options={'REGISTER','UNDO'}

    def execute(self,ctx):
        from .tools import activate
        o=ctx.active_object
        if not o or not o.get('stitch_fitted') or not o.modifiers.get('Fit | Clearance'):
            self.report({'ERROR'},'Select a fitted garment with a clearance modifier')
            return {'CANCELLED'}
        if any(c.get('stitch_render_surface') for c in o.children):
            self.report({'ERROR'},'This garment already has a render surface')
            return {'CANCELLED'}
        ob=surface(o,ctx.scene.stitch.layer_hem*.001)
        activate(ctx,ob)
        return {'FINISHED'}


class STITCH_OT_source(bpy.types.Operator):
    bl_idname='stitch.restore_source'
    bl_label='Remove render surface'
    bl_options={'REGISTER','UNDO'}

    def execute(self,ctx):
        from .tools import activate
        ob=ctx.active_object
        if not ob or not ob.get('stitch_render_surface') or not ob.parent:
            return {'CANCELLED'}
        source=ob.parent
        mod=ob.modifiers.get('Lining cut')
        mask=mod.object if mod else None
        source.hide_render=bool(ob.get('source_render_hidden',False))
        source.hide_set(False)
        for part in (ob,mask):
            if part is None:continue
            if part==mask and not part.get('stitch_mask'):continue
            mesh=part.data
            groups=[m.node_group for m in part.modifiers if m.type=='NODES' and m.node_group]
            bpy.data.objects.remove(part,do_unlink=True)
            if not mesh.users:bpy.data.meshes.remove(mesh)
            for g in groups:
                if not g.users:bpy.data.node_groups.remove(g)
        activate(ctx,source)
        return {'FINISHED'}


class STITCH_OT_contacts(bpy.types.Operator):
    bl_idname='stitch.check_surface'
    bl_label='Check current frame'
    bl_description='Count non-adjacent surface and avatar intersections for the active render mesh'

    def execute(self,ctx):
        o=ctx.active_object
        if not o or not o.get('stitch_render_surface'):return {'CANCELLED'}
        try:
            layer=ctx.scene.stitch.layer_check
            if layer and (layer.type!='MESH' or layer==o):raise ValueError('Choose a different mesh')
            a,b,c=contacts(o,ctx.evaluated_depsgraph_get(),layer)
        except (ValueError,RuntimeError,KeyError) as error:
            self.report({'ERROR'},str(error))
            return {'CANCELLED'}
        message=f'Frame {ctx.scene.frame_current} | Self {a} | Body {b}'
        if layer:message+=f' | Layer {c}'
        self.report({'WARNING'} if a+b+c else {'INFO'},message)
        return {'FINISHED'}

classes=(STITCH_OT_surface,STITCH_OT_source,STITCH_OT_contacts)

