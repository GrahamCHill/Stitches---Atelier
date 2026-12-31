# SPDX-License-Identifier: GPL-3.0-or-later
"""Bind flat material coordinates once. Edit and sew the actual mesh thereafter."""
from collections import defaultdict
import bpy
import bmesh
from mathutils import Vector
from .tools import activate
from . import cut_seams


def correspondence(src, grid, strips, n, rows):
    ids=[grid[side,j,i] for side in (-1,1) for j in range(rows+1) for i in range(n+1)]
    if 'front_copy' in src:
        ids.extend(grid[0,j,n//2] for j in range(rows+1))
    for slot in (0,1):
        for row in strips.get(slot,()):
            ids.extend(row+[row[0]])
    if 2 in strips:
        for sign in (1,-1):
            for row in strips[2]:
                ids.extend(row[::sign][:len(row)//2+1])
    if len(ids)!=len(src.data.vertices):
        raise ValueError("Unexpected initial panel mapping")
    src['atelier_map']=ids


def preview_nodes(src,material):
    # Object Info in original space ignores the cutting table's location.
    tree=bpy.data.node_groups.new("Atelier • Live cut","GeometryNodeTree")
    for direction in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    link=tree.links.new
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    def field(name,y):
        n=node("GeometryNodeInputNamedAttribute",-960,y)
        n.data_type='FLOAT_VECTOR'
        n.inputs['Name'].default_value=name
        return n.outputs['Attribute']
    def op(kind,a,b,x,y):
        n=node('ShaderNodeVectorMath',x,y)
        n.operation=kind
        link(a,n.inputs[0])
        link(b,n.inputs['Scale'] if kind=='SCALE' else n.inputs[1])
        return n.outputs[0]
    pos=node('GeometryNodeInputPosition',-960,100)
    delta=op('SUBTRACT',pos.outputs[0],field('panel_rest',-50),-730,0)
    split=node('ShaderNodeSeparateXYZ',-530,0)
    link(delta,split.inputs[0])
    u=op('SCALE',field('cut_x',-250),split.outputs['X'],-300,0)
    v=op('SCALE',field('cut_z',-460),split.outputs['Z'],-300,-230)
    fitted=op('ADD',field('cut_base',-680),op('ADD',u,v,-90,0),120,0)
    source=node('GeometryNodeObjectInfo',75,360)
    source.inputs['Object'].default_value=src
    move=node('GeometryNodeSetPosition',340,240)
    link(source.outputs['Geometry'],move.inputs['Geometry'])
    link(fitted,move.inputs['Position'])
    smooth=node('GeometryNodeSetShadeSmooth',550,240)
    merge=node('GeometryNodeMergeByDistance',520,480)
    merge.inputs['Distance'].default_value=.00005
    link(move.outputs[0],merge.inputs[0])
    link(merge.outputs[0],smooth.inputs[0])
    mat=node('GeometryNodeSetMaterial',760,240)
    mat.inputs['Material'].default_value=material
    link(smooth.outputs[0],mat.inputs[0])
    link(mat.outputs[0],node('NodeGroupOutput',970,240).inputs[0])
    return tree


def bind(ctx,src,obj):
    mesh=src.data
    ids=src.pop('atelier_map')
    src.pop('atelier_binding')
    base=[obj.data.vertices[i].co.copy() for i in ids]
    flat=[v.co.copy() for v in mesh.vertices]
    neighbors=[[] for _ in ids]
    pairs=defaultdict(list)
    for e in mesh.edges:
        a,b=e.vertices
        neighbors[a].append(b)
        neighbors[b].append(a)
        pairs[tuple(sorted((ids[a],ids[b])))].append(e.index)
    # Keep paired material edges identifiable even after unilateral subdivision.
    seam=mesh.attributes.new('cut_seam','INT','EDGE')
    count=0
    for edges in pairs.values():
        if len(edges)==2:
            count+=1
            for e in edges:seam.data[e].value=count

    def vectors(name,values):
        layer=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
        layer.data.foreach_set('vector',[c for v in values for c in v])
    vectors('cut_base',base)
    vectors('stitch_layout',[obj.data.attributes['stitch_layout'].data[i].vector for i in ids])
    vectors('stitch_grain',[obj.data.attributes['stitch_grain'].data[i].vector for i in ids])
    # Local least squares material derivatives give sleeves their own axes.
    xs,zs=[],[]
    for i,adj in enumerate(neighbors):
        xx=xz=zz=0.
        u,v=Vector(),Vector()
        for j in adj:
            x,_,z=flat[j]-flat[i]
            d=base[j]-base[i]
            u+=d*x
            v+=d*z
            xx+=x*x
            zz+=z*z
            xz+=x*z
        det=max(xx*zz-xz*xz,1e-14)
        xs.append(((u*zz-v*xz)/det).normalized())
        zs.append(((v*xx-u*xz)/det).normalized())
    # The length direction follows the arm centreline, not local ribbing
    # or folds at the cuff. Average each ring before taking the derivative.
    if 'sleeve_steps' in src:
        n,rows,_,_,arm=map(int,src['draft'])
        first=2*(n+1)*(rows+1)+(rows+1 if 'front_copy' in src else 0)
        cols=2*arm+1
        steps=src['sleeve_steps']
        for side in range(2):
            centers=[]
            for j in range(steps+1):
                a=first+j*cols
                centers.append(sum(base[a:a+cols-1],Vector())/(cols-1))
            for j in range(steps+1):
                axis=(centers[max(0,j-3)]-centers[min(steps,j+3)]).normalized()
                a=first+j*cols
                zs[a:a+cols]=[axis]*cols
            first+=cols*(steps+1)
    if 'hood_start' in src:
        start=src['hood_start']
        down=sum(v.y for v in base[start:])>0 and max(v.z for v in base[start:])<obj['shoulder_height']+.16
        for i in range(start,len(base)):
            if down:
                zs[i]=Vector((0,.27,-.963))
                xs[i]=Vector((1,0,0))
            else:
                zs[i]=Vector((0,-.18,.984))
    vectors('cut_x',xs)
    vectors('cut_z',zs)
    # Store weight layers separately so the 2D piece selection groups survive.
    for group in obj.vertex_groups:
        weights=[next((g.weight for g in obj.data.vertices[i].groups if g.group==group.index),0.) for i in ids]
        if any(weights):
            mesh.attributes.new('cut_weight_'+str(group.index),'FLOAT','POINT').data.foreach_set('value',weights)
    obj.modifiers['Drape'].show_viewport=False
    mod=obj.modifiers.new('Live cut','NODES')
    mod.node_group=preview_nodes(src,obj.data.materials[0])
    obj.modifiers.move(len(obj.modifiers)-1,0)
    src['atelier_preview']=obj
    src.hide_set(False)
    src.hide_render=True
    obj.hide_select=True
    activate(ctx,src)
    ctx.view_layer.update()


def match_edges(bm):
    """Insert missing samples on a paired edge before welding the two sides."""
    seams=bm.edges.layers.int.get('cut_seam')
    base=bm.verts.layers.float_vector['cut_base']
    if not seams:return set(),[]
    runs=defaultdict(list)
    for edge in bm.edges:
        if edge[seams] and edge.is_boundary:runs[edge[seams]].append(edge)
    boundary=set()
    manual=[]
    for label,edges in runs.items():
        if label<0:
            manual.extend(cut_seams.paired(bm,edges))
            continue
        verts={v for e in edges for v in e.verts}
        if len(edges)<2:continue
        start=next(iter(verts))[base].copy()
        end=max(verts,key=lambda v:(v[base]-start).length_squared)[base].copy()
        start=max(verts,key=lambda v:(v[base]-end).length_squared)[base].copy()
        axis=end-start
        if axis.length<1e-6:continue
        axis/=axis.length_squared
        def t(v):return (v[base]-start).dot(axis)
        samples=sorted({round(t(v),5) for v in verts})
        boundary.update(verts)
        for e in edges:
            a,b=sorted(e.verts,key=t)
            lo,hi=t(a),t(b)
            for m in samples:
                if lo+1e-4<m<hi-1e-4:
                    _,a=bmesh.utils.edge_split(e,a,(m-lo)/(hi-lo))
                    boundary.add(a)
                    lo=m
    return boundary,manual


def assemble(src,obj):
    bm=bmesh.new()
    try:
        bm.from_mesh(src.data)
        if not bm.faces or any(not v.link_faces for v in bm.verts):
            raise ValueError('Fill the panels and remove loose points before sewing')
        boundary,manual=match_edges(bm)
        layers=bm.verts.layers.float_vector
        rest,base,x,z=[layers[name] for name in ('panel_rest','cut_base','cut_x','cut_z')]
        uv=bm.loops.layers.uv.verify()
        low=min(v.co.x for v in bm.verts),min(v.co.z for v in bm.verts)
        scale=max(max(v.co.x-low[0],v.co.z-low[1]) for v in bm.verts)
        if scale<1e-6:raise ValueError('The draft has no area')
        for f in bm.faces:
            for loop in f.loops:
                p=loop.vert.co
                loop[uv].uv=((p.x-low[0])/scale,(p.z-low[1])/scale)
            f.smooth=True
        deform=bm.verts.layers.deform.verify()
        weights=[(g.index,bm.verts.layers.float.get('cut_weight_'+str(g.index))) for g in obj.vertex_groups]
        joined=defaultdict(list)
        for v in bm.verts:
            dx,_,dz=v.co-v[rest]
            if v[x].length+v[z].length<1e-5:
                raise ValueError('Select the new island and use Place new panel at cursor')
            v.co=v[base]+v[x]*dx+v[z]*dz
            v[deform].clear()
            for index,layer in weights:
                if layer and v[layer]>0:v[deform][index]=v[layer]
            if v in boundary:
                joined[tuple(round(c,5) for c in v[base])].append(v)
        targets={}
        def root(v):
            while v in targets:v=targets[v]
            return v
        for group in joined.values():
            for v in group[1:]:targets[v]=group[0]
        for a,b in manual:
            a,b=root(a),root(b)
            if a!=b:targets[b]=a
        merges=defaultdict(list)
        for v in targets:
            targets[v]=root(v)
            merges[targets[v]].append(v)
        for key,vs in merges.items():
            key.co=sum((v.co for v in vs),key.co.copy())/(len(vs)+1)
        bmesh.ops.weld_verts(bm,targetmap=targets)
        if obj.get('cut')=='CUSHION' and any(e.is_boundary for e in bm.edges):
            raise ValueError('Close the cushion perimeter before enabling pressure')
        if any(len(e.link_faces)>2 for e in bm.edges):
            raise ValueError('Non-manifold seam. Check overlapping faces at the cut')
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if obj.get('cut')=='CUSHION':
            bm.normal_update()
            if bm.calc_volume(signed=True)<0:
                bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
                bm.normal_update()
            if bm.calc_volume(signed=True)<1e-8:
                raise ValueError('The cushion needs an enclosed volume')
        mesh=bpy.data.meshes.new('Sewn panels')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    if not mesh.materials:mesh.materials.append(obj.data.materials[0])
    (mesh.attributes.get('stitch_original') or mesh.attributes.new('stitch_original','FLOAT_VECTOR','POINT')).data.foreach_set(
        'vector',[c for v in mesh.vertices for c in v.co])
    mesh.update()
    return mesh


def finish(ctx,src):
    preview=src['atelier_preview']
    mesh=assemble(src,preview)
    obj=preview.copy()
    obj.data=mesh
    # Restore group indices before Cloth or the armature evaluates.
    for g in preview.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    obj.modifiers['Drape'].settings.vertex_group_mass=preview.modifiers['Drape'].settings.vertex_group_mass
    obj.modifiers.remove(obj.modifiers['Live cut'])
    obj['atelier_source']=src
    ctx.collection.objects.link(obj)
    preview.hide_set(True)
    preview.hide_render=True
    obj.modifiers['Drape'].show_viewport=True
    obj.hide_select=False
    obj.hide_render=False
    src.hide_set(True)
    activate(ctx,obj)
    ctx.scene.frame_set(ctx.scene.frame_start)


class STITCH_OT_place_panel(bpy.types.Operator):
    bl_idname='stitch.place_panel'
    bl_label='Place new panel at cursor'
    bl_description='Attach a disconnected filled island to the preview at the 3D cursor'
    bl_options={'REGISTER','UNDO'}
    angle:bpy.props.FloatProperty(name='Turn around Z',subtype='ANGLE')
    tilt:bpy.props.FloatProperty(name='Tilt around X',subtype='ANGLE')

    def execute(self,ctx):
        from mathutils import Euler
        src=ctx.object
        bm=bmesh.from_edit_mesh(src.data)
        verts=[v for v in bm.verts if v.select]
        if not verts or any(not v.link_faces or any(not e.other_vert(v).select for e in v.link_edges) for v in verts):
            self.report({'ERROR'},'Select an entire disconnected piece with filled faces')
            return {'CANCELLED'}
        preview=src['atelier_preview']
        center=sum((v.co for v in verts),Vector())/len(verts)
        origin=preview.matrix_world.inverted_safe() @ ctx.scene.cursor.location
        rotation=Euler((self.tilt,0,self.angle)).to_matrix()
        x=rotation @ Vector((1,0,0))
        z=rotation @ Vector((0,0,1))
        fields=bm.verts.layers.float_vector
        tag=bm.edges.layers.int['cut_seam']
        selected={e for v in verts for e in v.link_edges}
        unlink={e[tag] for e in selected if e[tag]<0}
        for e in bm.edges:
            if e in selected or e[tag] in unlink:
                e[tag]=0
                e.seam=False
        group=src.vertex_groups.new(name='Panel')
        deform=bm.verts.layers.deform.verify()
        for v in verts:
            v[deform].clear()
            v[deform][group.index]=1.
            for layer in bm.verts.layers.float.values():
                if layer.name.startswith('cut_weight_'):v[layer]=0.
            local=v.co-center
            v[fields['panel_rest']]=v.co
            v[fields['cut_base']]=origin+x*local.x+z*local.z
            v[fields['cut_x']]=x
            v[fields['cut_z']]=z
            v[fields['stitch_layout']]=Vector((0,0,9))
            v[fields['stitch_grain']]=local
        bmesh.update_edit_mesh(src.data)
        return {'FINISHED'}


class STITCH_OT_live_cut(bpy.types.Operator):
    bl_idname='stitch.live_cut'
    bl_label='Live panel draft'
    bl_options={'REGISTER','UNDO'}
    action:bpy.props.EnumProperty(items=[('FIT','Draft for avatar',''),('FLAT','Draft panels',''),('EDIT','Edit flat pieces',''),('SEW','Sew and simulate','')])

    def execute(self,ctx):
        try:
            if self.action=='EDIT':
                obj=ctx.object
                src=obj['atelier_source']
                preview=src['atelier_preview']
                obj.hide_set(True)
                obj.hide_render=True
                src.hide_set(False)
                preview.hide_set(False)
                preview.hide_render=False
                activate(ctx,src)
            elif self.action=='SEW':
                finish(ctx,ctx.object)
            else:
                fit=self.action=='FIT'
                if fit:bpy.ops.stitch.fit_avatar(draft_only=True)
                else:bpy.ops.stitch.build(action='DRAFT')
                src=ctx.object
                src['atelier_binding']=True
                if fit:bpy.ops.stitch.fit_avatar(use_draft=True)
                else:bpy.ops.stitch.build(action='SEW')
                obj=ctx.object
                if not fit:src.location.x-=src.dimensions.x*.5+1.1
                bind(ctx,src,obj)
        except (ValueError,RuntimeError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


classes=(STITCH_OT_place_panel,STITCH_OT_live_cut,cut_seams.STITCH_OT_cut_seam)
