# SPDX-License-Identifier: GPL-3.0-or-later
"""Contact queries for the interactive pattern solver."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_line_line_2d


def check_folds(lines):
    # Conservative swept widths include the outer edges of pleats.
    corridors = []
    for kind,start,end,width in lines:
        if kind=="Line":
            continue
        a,b = Vector(start),Vector(end)
        if (a-b).length<.001:
            raise ValueError("Give the fold a longer axis")
        def distance(p,u,v):
            d = v-u
            return (p-u.lerp(v,max(0,min(1,(p-u).dot(d)/d.length_squared)))).length
        for c,d,r in corridors:
            if intersect_line_line_2d(a,b,c,d) is not None or min(
                distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b))<width+r:
                raise ValueError("Fold overlaps another intake. Narrow it or move the stroke")
        corridors.append((a,b,width))


class Body:
    def __init__(self,ctx,body,previous=None):
        obj = body.evaluated_get(ctx.evaluated_depsgraph_get())
        mesh = obj.data
        co = np.empty((len(mesh.vertices),3),dtype='f')
        mesh.vertices.foreach_get("co",co.ravel())
        mat = np.asarray(obj.matrix_world)
        self.xyz = co @ mat[:3,:3].T + mat[:3,3]
        self._points=self._tree=self._tri_tree=None
        # Armature deformation cannot change triangle connectivity. Reuse
        # indices only for the same source mesh and a deform-only stack.
        self.source=body.data.as_pointer()
        self.rigid_topology=(len(mesh.loops)==3*len(mesh.polygons) and
            all(m.type=='ARMATURE' for m in body.modifiers))
        if (previous and self.rigid_topology and previous.rigid_topology and
                previous.source==self.source and len(previous.xyz)==len(self.xyz) and
                len(previous.faces)==len(mesh.polygons)):
            self.faces,self.tris,self.topology=previous.faces,previous.tris,previous.topology
            return
        indices=np.empty(len(mesh.loops),dtype=np.int32)
        # MeshLoop.vertex_index is an RNA accessor per corner. Read the
        # contiguous backing attribute directly on evaluated character meshes.
        corners=mesh.attributes.get(".corner_vert")
        if corners and len(corners.data)==len(indices):
            corners.data.foreach_get("value",indices)
        else:
            mesh.loops.foreach_get("vertex_index",indices)
        starts=np.empty(len(mesh.polygons),dtype=np.int32)
        if len(indices)==3*len(starts):
            starts[:]=np.arange(0,len(indices),3,dtype=np.int32)
        else:
            mesh.polygons.foreach_get("loop_start",starts)
        self.topology=(indices,starts)
        if previous and all(np.array_equal(a,b) for a,b in zip(self.topology,previous.topology)):
            self.faces=previous.faces
        else:
            self.faces=[tuple(f.vertices) for f in mesh.polygons]
        if len(indices)==3*len(starts):
            self.tris=indices.reshape(-1,3)
        else:
            self.tris=np.empty((len(mesh.loop_triangles),3),dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices",self.tris.ravel())

    @property
    def points(self):
        if self._points is None:self._points=list(map(Vector,self.xyz))
        return self._points

    @property
    def tree(self):
        if self._tree is None:self._tree=BVHTree.FromPolygons(self.points,self.faces)
        return self._tree

    @property
    def tri_tree(self):
        if self._tri_tree is None:
            self._tri_tree=BVHTree.FromPolygons(self.points,self.tris.tolist(),all_triangles=True)
        return self._tri_tree

    def find_nearest(self,*args):
        return self.tree.find_nearest(*args)

    def resolve_faces(self,x,faces,origin):
        # A body edge can pass between particles even when every vertex is clear.
        # Recheck after projection, especially near concave ears and underarms.
        for i,v in enumerate(x):
            q = Vector(v)+origin
            for _ in range(5):
                hit,n,_,dist = self.tree.find_nearest(q,.055)
                if hit is None or (q-hit).dot(n)>=.003:
                    break
                q = hit+n*.012
                x[i] = q-origin
        for _ in range(6):
            world = [Vector(v)+origin for v in x]
            surface = BVHTree.FromPolygons(world,faces,all_triangles=True)
            contacts = {i for i,_ in surface.overlap(self.tree)}
            if not contacts:
                break
            shifts = {}
            for i in contacts:
                tri = faces[i]
                center = sum((world[k] for k in tri),Vector())/3
                hit,n,_,_ = self.tree.find_nearest(center)
                lift = max(.004,min(.016,.009-(center-hit).dot(n)))
                for k in tri:
                    shifts.setdefault(k,[]).append(n*lift)
            for k,offsets in shifts.items():
                x[k] += sum(offsets,Vector())/len(offsets)
                q = Vector(x[k])+origin
                hit,n,_,_ = self.tree.find_nearest(q)
                if (q-hit).dot(n)<.009:
                    x[k] = hit+.012*n-origin

    def bind(self,x,origin):
        # Track the local frame of a nearby face, including its rotation.
        indices = [self.tree.find_nearest(Vector(v)+origin)[2] for v in x]
        return np.array([self.faces[i][:3] for i in indices])

    def frames(self,indices):
        a,b,c = self.xyz[indices].transpose(1,0,2)
        def unit(v):
            return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
        u = unit(b-a)
        n = unit(np.cross(u,c-a))
        return a,np.stack((u,np.cross(n,u),n),axis=1)


def separate(x,faces,exclude,gap=.005):
    """Resolve nonlocal vertex-to-triangle contacts on both sides."""
    verts = [Vector(v) for v in x]
    tree = BVHTree.FromPolygons(verts,faces,all_triangles=True)
    correction = np.zeros_like(x)
    counts = np.zeros(len(x))
    for k,p in enumerate(verts):
        for hit,n,j,distance in tree.find_nearest_range(p,gap):
            tri = faces[j]
            if not exclude[k].isdisjoint(tri):
                continue
            d = (p-hit).normalized() if distance>1e-8 else n*(1 if k<min(tri) else -1)
            shift = d*((gap-distance)*.6)
            correction[k] += shift
            counts[k] += 1
            for q in tri:
                correction[q] -= shift/3
                counts[q] += 1
    x += correction/np.maximum(1,counts[:,None])
