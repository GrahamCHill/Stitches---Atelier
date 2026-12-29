# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional woven preview finish, independent of the simulation cage."""
import heapq
import bpy
import bmesh
from .tools import duplicate


def seam_distance(mesh):
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    dist=[1.0]*len(bm.verts)
    heap=[]
    for v in bm.verts:
        if v.is_boundary:
            dist[v.index]=0.
            heap.append((0.,v.index))
    heapq.heapify(heap)
    while heap:
        d,i=heapq.heappop(heap)
        if d>dist[i] or d>.09:
            continue
        v=bm.verts[i]
        for e in v.link_edges:
            if not e.is_wire:
                j=e.other_vert(v).index
                step=d+e.calc_length()
                if step<dist[j]:
                    dist[j]=step
                    heapq.heappush(heap,(step,j))
    bm.free()
    attr=mesh.attributes.get('hem_distance') or mesh.attributes.new('hem_distance','FLOAT','POINT')
    attr.data.foreach_set("value",dist)


def fabric(color,width):
    mat=bpy.data.materials.new("Stitches — Atelier | Knit")
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    tree=mat.node_tree
    bs=tree.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=.78
    bs.inputs["Sheen Weight"].default_value=.22
    def node(kind,x,y):
        ob=tree.nodes.new("ShaderNode"+kind)
        ob.location=(x,y)
        return ob
    link=tree.links.new
    attr=node('Attribute',-1100,400)
    attr.attribute_name='hem_distance'
    scale=node('Math',-870,400)
    scale.operation='DIVIDE'
    scale.inputs[1].default_value=width
    link(attr.outputs['Fac'],scale.inputs[0])
    def ramp(y,levels):
        ob=node('ValToRGB',-600,y)
        r=ob.color_ramp
        r.elements.remove(r.elements[1])
        for i,(pos,shade) in enumerate(levels):
            e=r.elements.new(pos) if i else r.elements[0]
            e.color=(*shade,1)
        link(scale.outputs[0],ob.inputs[0])
        return ob.outputs[0]
    edge=[(0,.52),(.10,.74),(.72,.74),(.76,.42),(.79,.89),(.84,.72),(.9,.36),(1,1)]
    link(ramp(620,[(p,[v*k for v in color]) for p,k in edge]),bs.inputs["Base Color"])
    profile=ramp(280,[(p,[k]*3) for p,k in [(0,.65),(.72,.72),(.76,.36),(.80,.78),(.87,.66),(.92,0),(1,.18)]])
    noise=node('TexNoise',-850,-170)
    noise.inputs['Scale'].default_value=580
    noise.inputs['Detail'].default_value=2
    grain=node('Bump',-550,-120)
    grain.inputs['Strength'].default_value=.42
    grain.inputs['Distance'].default_value=.00052
    link(noise.outputs['Fac'],grain.inputs['Height'])
    bump=node('Bump',-260,10)
    bump.inputs['Distance'].default_value=.0021
    bump.inputs['Strength'].default_value=.86
    link(profile,bump.inputs['Height'])
    link(grain.outputs[0],bump.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat


def finish(ctx,src):
    s=ctx.scene.stitch
    obj=duplicate(ctx,src,"Knit")
    mesh=obj.data
    seam_distance(mesh)
    mesh.materials.clear()
    mesh.materials.append(fabric(s.fabric,s.hem/1000))
    for f in mesh.polygons:
        f.material_index=0
        f.use_smooth=True
    smooth=obj.modifiers.new("Relax joins",'SMOOTH')
    smooth.factor=.62
    smooth.iterations=4
    sub=obj.modifiers.new("Fabric surface",'SUBSURF')
    sub.levels=1
    sub.render_levels=1
    solid=obj.modifiers.new("Fabric thickness",'SOLIDIFY')
    solid.thickness=.0018
    solid.offset=-.6
    src.hide_set(True)
    src.hide_render=True
    return obj
