# SPDX-License-Identifier: GPL-3.0-or-later
"""Local displacements on a triangulated cloth surface, independent of Blender."""
import numpy as np


def frames(x,tri):
    a,b,c=x[tri].transpose(1,0,2)
    def unit(v):
        return v/np.maximum(1e-14,np.linalg.norm(v,axis=1,keepdims=True))
    u=unit(b-a)
    n=unit(np.cross(u,c-a))
    return np.stack((u,np.cross(n,u),n),axis=1)


class Field:
    def __init__(self,triangles):
        self.tris=np.asarray(triangles,dtype=np.int32)
        self.indices=np.empty(0,dtype=int)

    def encode(self,x,delta):
        # Use the largest incident triangle to avoid unstable frames on
        # narrow bevels. Freeze that choice across the entire animation.
        ids=np.flatnonzero(np.linalg.norm(delta,axis=1)>1e-6)
        if not len(ids):
            self.indices=ids
            return
        a,b,c=x[self.tris].transpose(1,0,2)
        order=np.argsort(np.linalg.norm(np.cross(b-a,c-a),axis=1))
        owners=np.full(len(x),-1,dtype=int)
        owners[self.tris[order].ravel()]=np.repeat(order,3)
        if np.any(owners[ids]<0):raise ValueError("Sculpt only connected cloth vertices")
        self.indices=ids
        self.tri=self.tris[owners[ids]]
        basis=frames(x,self.tri)
        self.coeff=np.einsum('nij,nj->ni',basis,delta[ids])

    def deform(self,x):
        if not len(self.indices):return x
        out=x.copy()
        out[self.indices]+=np.einsum('ni,nij->nj',self.coeff,frames(x,self.tri))
        return out

    def dab(self,x,current,hit,normal,j,ray,radius,invert=False,erase=False):
        # Follow connected faces so the brush cannot paint through the sash
        # into the underlap or across the gap between sleeve and chest.
        d=np.linalg.norm(current-np.asarray(hit),axis=1)
        near=self.tris[(d[self.tris]<radius).any(axis=1)]
        active=np.zeros(len(x),dtype=bool)
        active[self.tris[j]]=True
        while True:
            old=active.sum()
            active[near[active[near].any(axis=1)]]=True
            active[d>=radius]=False
            if active.sum()==old:break
        weight=np.maximum(0,1-(d/radius)**2)**2*active
        delta=current-x
        if erase:delta[active]=0
        else:
            n=np.asarray(normal)
            if np.dot(normal,ray)>0:n=-n
            delta+=weight[:,None]*n*radius*(-.065 if invert else .065)
        self.encode(x,delta)
