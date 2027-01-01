# SPDX-License-Identifier: GPL-3.0-or-later
"""Project simple planar islands into the studio without applying object transforms."""
import bmesh
from mathutils import Vector
from .freeform import check


def _islands(obj):
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.normal_update()
        if not bm.faces or any(e.is_wire or len(e.link_faces)>2 for e in bm.edges):
            raise ValueError(f'{obj.name}: select filled planar meshes')
        remaining=set(bm.faces)
        for seed in bm.faces:
            if seed not in remaining:continue
            stack=[seed]
            remaining.remove(seed)
            vertices=set()
            border={}
            while stack:
                f=stack.pop()
                vertices.update(f.verts)
                for edge in f.edges:
                    if edge.is_boundary:
                        a,b=edge.verts
                        border.setdefault(a,[]).append(b)
                        border.setdefault(b,[]).append(a)
                    for other in edge.link_faces:
                        if other in remaining:
                            remaining.remove(other)
                            stack.append(other)
            if not border or any(len(row)!=2 for row in border.values()):
                raise ValueError(f'{obj.name}: each island needs a simple boundary')
            start=min(border,key=lambda v:v.index)
            path=[start]
            prev=None
            while True:
                nxt=next(v for v in border[path[-1]] if v!=prev)
                if nxt==start:break
                prev=path[-1]
                path.append(nxt)
            if len(path)!=len(border):
                raise ValueError(f'{obj.name}: holes require a live panel draft')
            n=seed.normal.copy()
            if n.length<.99 or any(abs((v.co-start.co).dot(n))>1e-5 for v in vertices):
                raise ValueError(f'{obj.name}: flatten each panel before importing')
            # Prefer world up on walls and world Y on horizontal sheets.
            y=Vector((0,0,1)) if abs(n.z)<.99 else Vector((0,1,0))
            x=y.cross(n).normalized()
            y=n.cross(x)
            pts=[Vector((v.co.dot(x),v.co.dot(y))) for v in path]
            # One selectable seam per straight side, including subdivided planes.
            def corner(i):
                a=(pts[i]-pts[i-1]).normalized()
                b=(pts[(i+1)%len(pts)]-pts[i]).normalized()
                return (a-b).length>1e-4
            pts=[v for i,v in enumerate(pts) if corner(i)]
            check(pts)
            if sum(p.cross(q) for p,q in zip(pts,pts[1:]+pts[:1]))<0:pts.reverse()
            center=Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in (0,1)])
            origin=x*center.x+y*center.y+n*start.co.dot(n)
            yield dict(points=[list(p-center) for p in pts],handles={},lines=[],angle=0,
                       depth=0.,warp=.96,weft=.72,basis=[list(origin),list(x),list(y)])
    finally:
        bm.free()


def design(objects,spacing):
    pieces=[p for obj in objects for p in _islands(obj)]
    if not pieces:raise ValueError('Select one or more mesh planes')
    origin=sum((Vector(p['basis'][0]) for p in pieces),Vector())/len(pieces)
    extent=0.
    span=0.
    for p in pieces:
        b=p['basis']
        b[0]=list(Vector(b[0])-origin)
        r=max(Vector(v).length for v in p['points'])
        extent=max(extent,Vector(b[0]).length+r)
        span=max(span,r)
    return origin,dict(pieces=pieces,seams=[],spacing=spacing,plane_extent=extent,plane_span=span)
