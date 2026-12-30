# SPDX-License-Identifier: GPL-3.0-or-later
"""Redistribute hood triangles across the welded crown and nape."""
import numpy as np
from mathutils import Vector


def round_crown(x, faces, hood, collider, scale):
    faces=np.asarray(faces,dtype=int)
    patch=faces[hood]
    if not len(patch):
        return x
    # Topology is shared across UV islands. Only the actual opening and
    # neckline are fixed boundaries, never the centre seam.
    edges=np.vstack((patch[:,[0,1]],patch[:,[1,2]],patch[:,[2,0]]))
    edges,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    ids=np.setdiff1d(patch,edges[count==1])
    a,b=np.vstack((edges,edges[:,::-1])).T
    degree=np.maximum(1,np.bincount(a,minlength=len(x)))
    points=x.astype(float).copy()
    original=points.copy()
    for step in range(10):
        mean=np.column_stack([np.bincount(a,weights=v[b],minlength=len(x))/degree for v in points.T])
        points[ids]+=.54*(mean[ids]-points[ids])+.042*(original[ids]-points[ids])
        if step%2==1:
            for i in ids:
                hit,n,_,distance=collider.find_nearest(Vector(points[i]))
                if hit is None:continue
                vec=Vector(points[i])-hit
                if vec.dot(n)<0 or distance<.009*scale:
                    # At an ear or ridge follow the closest-point direction.
                    normal=vec.normalized() if vec.dot(n)>0 else n
                    points[i]=hit+normal*.009*scale
    # Preserve the face opening and ear clearance. At the sides a large
    # triangle can span a protruding ear even if all vertices are outside.
    top=original[patch,2].max()
    cx=np.median(original[patch,0])
    rear=original[patch,1].max()
    center=np.clip(1-abs(original[:,0]-cx)/(.083*scale),0,1)
    center=center*center*(3-2*center)
    crown=np.clip((original[:,2]-top+.085*scale)/(.045*scale),0,1)
    back=np.clip((original[:,1]-rear+.067*scale)/(.045*scale),0,1)
    weight=np.maximum(center,np.maximum(crown,back))
    return original+(points-original)*weight[:,None]
