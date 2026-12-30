# SPDX-License-Identifier: GPL-3.0-or-later
"""Maintain a continuous skirt envelope around both moving legs."""
import numpy as np


class Skirt:
    def __init__(self,sim,flat,k):
        self.k = k
        self.ids = np.flatnonzero(flat[:,2]<-.31)
        x,y,z = flat[self.ids].T
        width = np.interp(-z,[.167,.376,.735],[.184,.254,.365])
        t = np.clip(x/width,-1,1)*np.pi*.5
        self.direction = np.column_stack((np.sin(t),np.sign(y)*np.cos(t)))
        self.drop = np.clip((-z-.31)/.425,0,1)
        self.z=z*k
        self.weight = ((.10-.082*self.drop)*np.clip(self.drop*4,0,1))[:,None]
        self.levels = np.rint(self.drop*16).astype(int)
        points = (np.array(sim.collider.points)-np.asarray(sim.origin))/k
        self.legs = np.flatnonzero((points[:,2]<-.26)&(abs(points[:,0])<.275))
        self.hip = np.flatnonzero((points[:,2]<-.26)&(points[:,2]>-.34)&(abs(points[:,0])<.235))
        self.center = points[self.hip].mean(axis=0)*k

    def guide(self,sim,body):
        p = np.array(body.points)-np.asarray(sim.origin)
        root = p[self.hip].mean(axis=0)-self.center
        leg = p[self.legs]
        previous=getattr(self,"goal",None)
        lower=leg[leg[:,2]<root[2]-.62]
        left=lower[lower[:,0]<root[0]]
        right=lower[lower[:,0]>=root[0]]
        stride=0 if not len(left)*len(right) else np.clip((left[:,1].mean()-right[:,1].mean())/(.4*self.k),-1,1)
        self.goal=np.empty((len(self.ids),3))
        for level in range(17):
            mask = self.levels==level
            if not mask.any():
                continue
            h = self.z[mask]+root[2]
            band = leg[abs(leg[:,2]-h.mean())<.05*self.k,:2]
            if len(band)<3:
                band = leg[np.argsort(abs(leg[:,2]-h.mean()))[:20],:2]
            low,high=band.min(axis=0),band.max(axis=0)
            center=(low+high)*.5
            delta=self.direction[mask]
            # Round out the front and rear arcs without tying either to a knee.
            radius=(high-low)*.5+(.032+.048*level/16)*self.k
            radius=np.maximum(radius,np.array([.209,.137])*self.k)
            r=delta*radius
            theta=np.arctan2(delta[:,0],delta[:,1])
            d=level/16
            wave=np.sin(11*theta+.65*d+.65*stride)+.36*np.sin(6*theta+1.1*stride)
            r*=(1+(.018+.115*d)*wave)[:,None]
            self.goal[mask,:2]=center+r
            # Lift and tilt the fabric over the advancing knee. The hem
            # trails behind the guide and can ripple between its folds.
            advance=np.clip((root[1]-low[1])/self.k-.115,0,.32)
            front=np.maximum(0,-delta[:,1])
            lead=np.sign(band[band[:,1].argmin(),0]-root[0])
            lift=advance*front*(.34+.20*lead*delta[:,0])
            self.goal[mask,2]=h+self.k*d*d*(lift+.026*wave+.034*stride*delta[:,0]-.024*delta[:,1])
        if previous is not None:
            self.goal=.56*self.goal+.44*(previous+root-self.last_root)
        self.last_root=root

    def apply(self,x):
        delta=self.goal-x[self.ids]
        # No hard vertical ring. Preserve independent edge velocity.
        delta[:,2]*=1-.75*self.drop
        x[self.ids]+=delta*self.weight
