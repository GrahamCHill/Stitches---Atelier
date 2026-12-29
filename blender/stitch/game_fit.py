# SPDX-License-Identifier: GPL-3.0-or-later
"""Topology-preserving correction of sampled game cloth. Coordinates in metres."""
import numpy as np
from mathutils.bvhtree import BVHTree

def tree(p,t):
    return BVHTree.FromPolygons(p.tolist(),t,all_triangles=True)

def pairs(bv,t):
    return [(i,j) for i,j in bv.overlap(bv) if i<j and set(t[i]).isdisjoint(t[j])]

def fit(p,t,body,layer=None,iterations=14):
    p=p.copy()
    T=np.asarray(t)
    a,b=T.ravel(),np.roll(T,1,axis=1).ravel()
    i,j=np.r_[a,b],np.r_[b,a]
    deg=np.maximum(1,np.bincount(i,minlength=len(p)))
    best=float('inf')
    for k in range(iterations+1):
        bv=tree(p,t)
        self_hits=pairs(bv,t)
        hit=[a for a,b in bv.overlap(body)]
        layers=[] if layer is None else [a for a,b in bv.overlap(layer)]
        cost=len(self_hits)+2*(len(hit)+len(layers))
        if not k:before=[len(self_hits),len(hit),len(layers)]
        if cost<best:
            best=cost
            saved=p.copy()
        if not cost or k==iterations:break
        w=np.zeros(len(p))
        w[T[np.asarray(self_hits,dtype=int).ravel().tolist()+hit+layers]]=1
        for _ in range(3):
            w=np.maximum(w,np.bincount(i,w[j],minlength=len(p))/deg)
        active=w[i]>.03
        m,n=i[active],j[active]
        ids=np.unique(m)
        rate=np.minimum(.72,w[ids]*1.3)[:,None]
        for _ in range(12 if k<4 else 2):
            avg=np.stack([np.bincount(m,p[n,c],minlength=len(p))[ids] for c in range(3)],1)
            p[ids]+=rate*(avg/deg[ids,None]-p[ids])
        if k<4 and self_hits:continue
        corr=np.zeros_like(p)
        for v in ids:
            point,normal,_,dist=body.find_nearest(p[v])
            depth=normal.dot(p[v]-np.asarray(point))
            if depth<.0025 and dist<.046:
                corr[v]=np.asarray(normal)*(.0025-depth)
        for _ in range(1):
            avg=np.stack([np.bincount(m,corr[n,c],minlength=len(p))[ids] for c in range(3)],1)
            corr[ids]=.50*corr[ids]+.5*avg/deg[ids,None]
        p+=1.20*corr
        if layers:
            for v in np.unique(T[layers]):
                point,normal,_,dist=layer.find_nearest(p[v])
                p[v]=np.asarray(point)+np.asarray(normal)*.006
    return saved,before


def topology(mesh):
    """Include polygon boundaries and indices, even when vertex counts match."""
    loops=np.empty(len(mesh.loops),np.int32)
    starts=np.empty(len(mesh.polygons),np.int32)
    mesh.loops.foreach_get('vertex_index',loops)
    mesh.polygons.foreach_get('loop_start',starts)
    return len(mesh.vertices),loops.tobytes(),starts.tobytes()


def audit_selection(ctx):
    import bpy,json
    from itertools import combinations
    scene=ctx.scene
    objects=list(dict.fromkeys(o for root in ctx.selected_objects
             for o in [root,*root.children_recursive] if o.type=='MESH' and not o.hide_render))
    if not objects:raise ValueError('Select meshes to check, including the avatar')
    original=scene.frame_current
    reference={}
    results={}
    try:
        for f in range(scene.frame_start,scene.frame_end+1):
            scene.frame_set(f)
            dg=ctx.evaluated_depsgraph_get()
            trees={}
            row={}
            for o in objects:
                ev=o.evaluated_get(dg)
                m=ev.data
                sig=topology(m)
                if reference.setdefault(o,sig)!=sig:
                    raise ValueError(f'{o.name} changes connectivity at frame {f}')
                t=[tr.vertices[:] for tr in m.loop_triangles]
                bv=BVHTree.FromPolygons([ev.matrix_world@v.co for v in m.vertices],t,all_triangles=True)
                trees[o.name]=bv
                row[o.name]=len(pairs(bv,t))
            for a,b in combinations(trees,2):
                row[a+' / '+b]=len(trees[a].overlap(trees[b]))
            results[f]=row
    finally:
        scene.frame_set(original)
    report=bpy.data.texts.new('Stitches — Atelier triangle contacts.json')
    report.write(json.dumps(results,indent=2))
    return report.name,sum(any(row.values()) for row in results.values())



