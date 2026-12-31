# SPDX-License-Identifier: GPL-3.0-or-later
"""User-paired edge chains. Resample only the temporary sewing mesh."""
from collections import defaultdict
import bpy
import bmesh


def chains(edges):
    adjacent=defaultdict(list)
    for edge in edges:
        if not edge.is_boundary:
            raise ValueError('Select only boundary edges')
        for v in edge.verts:adjacent[v].append(edge)
    if any(len(row)>2 for row in adjacent.values()):
        raise ValueError('Seam paths cannot branch')
    pending=set(edges)
    paths=[]
    for v,row in adjacent.items():
        if len(row)!=1 or row[0] not in pending:continue
        path=[v]
        while True:
            edge=next((e for e in adjacent[v] if e in pending),None)
            if edge is None:break
            pending.remove(edge)
            v=edge.other_vert(v)
            path.append(v)
        paths.append(path)
    if len(paths)!=2 or pending:
        raise ValueError('Select two disconnected open edge chains')
    return paths


def paired(bm,edges):
    a,b=chains(edges)
    base=bm.verts.layers.float_vector['cut_base']
    if (a[0][base]-b[-1][base]).length+(a[-1][base]-b[0][base]).length < (
        (a[0][base]-b[0][base]).length+(a[-1][base]-b[-1][base]).length):
        b.reverse()
    def distance(path):
        ts=[0.]
        for p,q in zip(path,path[1:]):
            length=(q.co-p.co).length
            if length<1e-6:raise ValueError('Remove zero length seam edges')
            ts.append(ts[-1]+length)
        return [round(t/ts[-1],5) for t in ts]
    ta,tb=distance(a),distance(b)
    samples=sorted(set(ta+tb))
    def sample(path,ts):
        vertices=[path[0]]
        k=1
        for p,q,lo,hi in zip(path,path[1:],ts,ts[1:]):
            edge=bm.edges.get((p,q))
            while k<len(samples) and samples[k]<hi:
                t=samples[k]
                _,p=bmesh.utils.edge_split(edge,p,(t-lo)/(hi-lo))
                vertices.append(p)
                lo=t
                k+=1
            k+=1
            vertices.append(q)
        return vertices
    return zip(sample(a,ta),sample(b,tb))


class STITCH_OT_cut_seam(bpy.types.Operator):
    bl_idname='stitch.cut_seam'
    bl_label='Pair panel edges'
    bl_options={'UNDO'}
    release:bpy.props.BoolProperty(default=False)

    def execute(self,ctx):
        mesh=ctx.object.data
        bm=bmesh.from_edit_mesh(mesh)
        tag=bm.edges.layers.int.get('cut_seam')
        selected=[e for e in bm.edges if e.select]
        if not tag or not selected:return {'CANCELLED'}
        if not self.release:
            try:chains(selected)
            except ValueError as error:
                self.report({'ERROR'},str(error))
                return {'CANCELLED'}
        old={e[tag] for e in selected if e[tag]}
        number=min(0,min(e[tag] for e in bm.edges))-1
        for e in bm.edges:
            if e[tag] in old:
                e[tag]=0
                e.seam=False
        if not self.release:
            for e in selected:
                e[tag]=number
                e.seam=True
        bmesh.update_edit_mesh(mesh,destructive=False)
        return {'FINISHED'}
