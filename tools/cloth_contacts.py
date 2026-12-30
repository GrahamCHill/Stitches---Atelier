# SPDX-License-Identifier: GPL-3.0-or-later
"""Discrete point/triangle contacts. Coordinates are in metres."""
import numpy as np
import kernel


def dot(a, b):
    return np.einsum('ij,ij->i',a,b)


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)


class Contacts:
    def __init__(self, count, faces, fabric=None):
        self.last=None
        self.swept=0
        self.all_faces=faces
        self.fabric=count if fabric is None else fabric
        self.faces=faces[faces[:,0]<self.fabric]
        self.count=count
        self.previous=None
        self.hits=np.zeros(2,dtype=int)
        self.adjacent=np.zeros((count,count),dtype=bool)
        a,b,c=faces.T
        for i,j in ((a,b),(b,c),(c,a)):
            self.adjacent[i,j]=self.adjacent[j,i]=True

    def project(self,x,body,skin):
        if kernel.lib:
            stats=kernel.sweep(x,self.previous,body,self.last,skin,self.all_faces,self.fabric)
            self.hits+=stats[:2]
            self.swept+=stats[2]
            self.previous=x.copy()
            self.last=body.copy()
            return
        self.solve(x,body,skin,False)
        self.solve(x[:self.fabric],x,self.faces,True)
        self.previous=x.copy()

    def solve(self,x,surface,faces,same):
        from scipy.spatial import cKDTree
        depth=.0011 if same else .005
        margin=.0011 if same else .0025
        # A sphere about each face centroid bounds its projected contacts.
        a,b,c=surface[faces].transpose(1,0,2)
        center=(a+b+c)/3
        r2=np.maximum.reduce([dot(p-center,p-center) for p in (a,b,c)])+depth**2
        queries=cKDTree(x)
        candidates=[]
        # Bin the radii so long triangles do not enlarge every search.
        bins=np.ceil(np.sqrt(r2)/.016).astype(int)
        for size in np.unique(bins):
            indices=np.flatnonzero(bins==size)
            pairs=queries.sparse_distance_matrix(cKDTree(center[indices]),size*.016,output_type='ndarray')
            f=indices[pairs['j']]
            keep=pairs['v']**2<=r2[f]
            candidates.append((pairs['i'][keep],f[keep]))
        if not candidates:return
        ids,which=(np.concatenate(t) for t in zip(*candidates))
        if same:
            keep=~self.adjacent[ids[:,None],faces[which]].any(axis=1)
            ids,which=ids[keep],which[keep]
        if not len(ids):return
        e=b[which]-a[which]
        f=c[which]-a[which]
        normal=unit(np.cross(e,f))
        p=x[ids]-a[which]
        d=dot(normal,p)
        mask=(d<margin)&(d>=-depth)&(dot(np.cross(e,p),normal)>=0)&(dot(np.cross(p,f),normal)>=0)&(dot(np.cross(f-e,p-e),normal)>=0)&(dot(normal,normal)>.5)
        if not mask.any():return
        ids,d,n=ids[mask],d[mask],normal[mask]
        side=1.
        if same:
            side=np.sign(d)
            if self.previous is not None:
                a,b,c=self.previous[faces[which[mask]]].transpose(1,0,2)
                side=np.sign(dot(np.cross(b-a,c-a),self.previous[ids]-a))
            side[side==0]=1
        delta=side*margin-d
        order=np.argsort(-abs(delta))
        selected=order[np.unique(ids[order],return_index=True)[1]]
        self.hits[int(same)]+=len(selected)
        x[ids[selected]]+=n[selected]*delta[selected,None]


def regression():
    if kernel.lib:kernel.regression()
    tri=np.array([[0,1,2]])
    patch=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])*.04
    x=np.vstack((patch,[.01,.01,.0002]))
    contacts=Contacts(4,tri)
    contacts.solve(x,x,tri,True)
    assert np.isclose(x[3,2],.0011)
    contacts.previous=x.copy()
    x[3,2]=-.0002
    contacts.solve(x,x,tri,True)
    assert np.isclose(x[3,2],.0011)
    x[3,2]=-.002
    contacts.solve(x[3:],patch,tri,False)
    assert np.isclose(x[3,2],.0025)
    assert list(contacts.hits)==[1,2]


if __name__=='__main__':
    regression()
