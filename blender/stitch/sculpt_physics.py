# SPDX-License-Identifier: GPL-3.0-or-later
"""Material-space sculpting for the live pattern solver."""
import numpy as np
from .sculpt_field import frames


class SculptRest:
    """One rest state per cut. Never accumulate changes on top of old springs."""
    def __init__(self,sim):
        self.stepped=False
        self.map=sim.weld.index if sim.weld else np.arange(len(sim.x))
        self.reference=sim.x.copy()
        self.rest=[group[3].copy() for group in sim.groups]
        self.faces=np.asarray(sim.weld.faces if sim.weld else sim.faces,dtype=int)
        self.active=np.empty(0,dtype=int)
        self.count=int(self.map.max())+1
        self.delta=np.zeros((self.count,3))
        self.margin=np.zeros(len(sim.x))

    def project(self,sim,points,displacement):
        # Direct particle vertices are first. Transfer edits on subdivided
        # facing edges back to their two source vertices. Auxiliary trim
        # uses the nearest cloth particle as its physical support.
        result=displacement[:self.count].copy()
        extra=np.flatnonzero(np.linalg.norm(displacement[self.count:],axis=1)>1e-6)
        if not len(extra):return result
        weight=np.zeros(self.count)
        total=np.zeros_like(result)
        for i in extra:
            if hasattr(sim,'wrap') and i<len(sim.wrap.samples):
                a,b,t=sim.wrap.samples[i]
                anchors=((int(a),1-t),(int(b),t))
            elif hasattr(sim,'trim') and len(sim.trim.sources)>i+self.count:
                anchors=((int(sim.trim.sources[i+self.count]),1.),)
            else:
                near=np.argmin(np.sum((points[:self.count]-points[i+self.count])**2,axis=1))
                anchors=((near,1.),)
            for v,w in anchors:
                total[v]+=displacement[self.count+i]*w
                weight[v]+=w
        use=(weight>0)&(np.linalg.norm(result,axis=1)<1e-6)
        result[use]=total[use]/weight[use,None]
        return result

    def set_shape(self,sim,points,displacement):
        delta=self.project(sim,points,displacement)
        change=(delta-self.delta)[self.map]
        self.delta=delta
        sim.x+=change
        sim.old+=change
        sim.targets+=change
        target=self.reference+delta[self.map]
        for g,(a,b,_,rest,*_) in enumerate(sim.groups):
            # Preserve the designer's original ease and seam/closure constraints.
            if g>=sim.fabric_groups:break
            old=np.linalg.norm(self.reference[a]-self.reference[b],axis=1)
            new=np.linalg.norm(target[a]-target[b],axis=1)
            rest[:]=self.rest[g]*np.clip(new/np.maximum(old,1e-9),.40,2.5)
        # Repack constraints for the native solver on its next step.
        if hasattr(sim,'preview'):del sim.preview
        self.active=np.flatnonzero(np.linalg.norm(delta,axis=1)>1e-6)
        self.margin.fill(0)
        if not len(self.active):return
        ref=sim.weld.reduce(self.reference) if sim.weld else self.reference
        a,b,c=ref[self.faces].transpose(1,0,2)
        normal=np.cross(b-a,c-a)
        normals=np.zeros_like(ref)
        for axis in range(3):np.add.at(normals,self.faces[:,axis],normal)
        normals/=np.maximum(1e-10,np.linalg.norm(normals,axis=1,keepdims=True))
        # Signed body clearance changes with the fold. Indents retain at
        # least 4 mm of the standard 15 mm collision envelope.
        height=np.einsum('ij,ij->i',delta,normals)
        self.margin[:]=np.clip(height[self.map],-.011,.035)
        # Signed curvature constraint on each edited one-ring. Rest lengths
        # alone cannot distinguish a convex fold from its inverted shape.
        owners=np.full(self.count,-1,dtype=int)
        order=np.argsort(np.linalg.norm(normal,axis=1))
        owners[self.faces[order].ravel()]=np.repeat(order,3)
        self.tri=self.faces[owners[self.active]]
        edges=np.vstack((self.faces[:,[0,1]],self.faces[:,[1,2]],self.faces[:,[2,0]]))
        edges=np.unique(np.vstack((edges,edges[:,::-1])),axis=0)
        remap=np.full(self.count,-1,dtype=int)
        remap[self.active]=np.arange(len(self.active))
        src,dst=edges[remap[edges[:,0]]>=0].T
        self.rows=remap[src]
        self.other=dst
        self.degree=np.bincount(self.rows,minlength=len(self.active))[:,None]
        goal=ref+delta
        self.curve=np.einsum('nij,nj->ni',frames(goal,self.tri),self.laplacian(goal))

    def laplacian(self,x):
        center=np.zeros((len(self.active),3))
        np.add.at(center,self.rows,x[self.other])
        return x[self.active]-center/self.degree

    def bend(self,sim):
        self.stepped=True
        if not len(self.active):return
        x=sim.weld.reduce(sim.x) if sim.weld else sim.x
        goal=np.einsum('ni,nij->nj',self.curve,frames(x,self.tri))
        force=np.clip(.42*(goal-self.laplacian(x)),-.003,.003)
        correction=np.zeros_like(x)
        correction[self.active]=force
        np.add.at(correction,self.other,-(force/self.degree)[self.rows])
        sim.x+=correction[self.map]

