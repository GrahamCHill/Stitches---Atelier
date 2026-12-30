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
        if len({i for f in self.faces for i in f})!=len(ids):
            raise ValueError("Seam collapses a panel. Check pairing")

    def reduce(self,x):
        return np.column_stack([np.bincount(self.index,weights=v)/self.size for v in x.T])

    def project(self,x):
        x[:] = self.reduce(x)[self.index]
