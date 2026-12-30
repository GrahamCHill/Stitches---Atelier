# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixed seam topology with independent UV corners."""
import numpy as np


class Weld:
    def __init__(self, count, links, faces):
        if not links:
            raise ValueError("Sew the edges and let them settle before joining")
        parent = list(range(count))
        def root(i):
            while parent[i]!=i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a,b in links:
            parent[root(a)] = root(b)
        ids = {}
        self.index = np.array([ids.setdefault(root(i),len(ids)) for i in range(count)])
        self.size = np.bincount(self.index)
        self.faces = []
        self.corners = []
        edges = {}
        seen = set()
        for source in faces:
            f = tuple(int(self.index[i]) for i in source)
            if len(set(f))<3:
                continue
            key = tuple(sorted(f))
            if key in seen:
                raise ValueError("Seams would duplicate a face. Check pairing")
            seen.add(key)
            for i,j in zip(f,f[1:]+f[:1]):
                edge = tuple(sorted((i,j)))
                edges[edge] = edges.get(edge,0)+1
                if edges[edge]>2:
                    raise ValueError("More than two panels meet on one edge")
            self.faces.append(f)
            self.corners.extend(source)
        self.neighbors = [set() for _ in ids]
        for a,b in edges:
            self.neighbors[a].add(b)
            self.neighbors[b].add(a)
        if len({i for f in self.faces for i in f})!=len(ids):
            raise ValueError("Seam collapses a panel. Check pairing")

    def reduce(self,x):
        return np.column_stack([np.bincount(self.index,weights=v)/self.size for v in x.T])

    def project(self,x):
        x[:] = self.reduce(x)[self.index]

    def relax_contacts(self,x,body,origin):
        """Locally unfold buckled triangles, then restore avatar clearance."""
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        for _ in range(9):
            tree = BVHTree.FromPolygons(x.tolist(),self.faces,all_triangles=True)
            contacts = set()
            for a,b in tree.overlap(tree):
                if a<b and set(self.faces[a]).isdisjoint(self.faces[b]):
                    contacts.update(self.faces[a])
                    contacts.update(self.faces[b])
            if not contacts:
                return
            region = contacts.union(*(self.neighbors[i] for i in contacts))
            updates = {}
            for i in region:
                weight = .68 if i in contacts else .26
                center = x[list(self.neighbors[i])].mean(axis=0)
                q = origin+Vector(x[i]*(1-weight)+weight*center)
                if body:
                    hit,n,_,_ = body.find_nearest(q)
                    if (q-hit).dot(n)<.006:
                        q = hit+n*.007
                updates[i] = q-origin
            for i,q in updates.items():
                x[i] = q
