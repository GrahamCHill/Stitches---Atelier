# SPDX-License-Identifier: GPL-3.0-or-later
"""Two separate front allowances, six independently constrained fastening sites."""
import numpy as np
from .live_zip import Zipper


class ButtonFront(Zipper):
    def __init__(self,rest,ids,scale):
        super().__init__(rest,ids,scale)
        self.slots = np.rint(np.linspace(2,len(self.t)-3,6)).astype(int)
        self.fastened = np.ones(6)
        self.rest = rest
        self.ids = np.asarray(ids)

    def constrain(self,x):
        a,b = self.edges
        gap = x[a]-x[b]
        path = .5*(x[a]+x[b])
        tangent = np.gradient(path,axis=0)
        right = np.cross(tangent,[0,-1,0])
        right /= np.maximum(np.linalg.norm(right,axis=1)[:,None],1e-9)
        # Each button acts only on its matching pair. The neighbouring fabric
        # transfers tension through the existing stretch and shear springs.
        lock = np.zeros(len(a))
        lock[self.slots] = self.fastened
        release = np.interp(self.t,self.t[self.slots],1-self.fastened)
        ease = self.scale*(.001+.060*release)
        tension = (.055+.945*lock)[:,None]
        change = tension*(right*ease[:,None]-gap)*.5
        x[a] += change
        x[b] -= change


class Placket:
    sides = 20
    def __init__(self,sim):
        self.solver = sim
        self.scale = sim.scale
        self.faces = list(sim.weld.faces)
        self.base = len(sim.weld.size)
        self.sources = list(range(self.base))
        self.row = [sim.weld.index[e] for e in sim.zip.edges]
        self.strips = []
        for slot,sign in [(0,1),(2,-1)]:
            mask = (sim.zip.ids==slot)&(abs(sim.zip.rest[:,0])<.115)
            dist = abs(sim.zip.rest[mask,0])
            fade = np.clip(1-dist/.115,0,1)
            self.strips.append((sim.weld.index[mask],sign,fade*fade*(3-2*fade)))
        for slot in sim.zip.slots:
            n=len(self.sources)
            self.sources.extend([self.row[1][slot]]*(self.sides*4+2))
            for k in range(self.sides):
                j=(k+1)%self.sides
                for level in range(3):
                    a=n+level*self.sides
                    self.faces.extend([(a+k,a+j,a+j+self.sides),(a+k,a+j+self.sides,a+k+self.sides)])
                self.faces.extend([(n+4*self.sides,n+j,n+k),
                    (n+4*self.sides+1,n+3*self.sides+k,n+3*self.sides+j)])
        self.neighbors=[set() for _ in self.sources]
        for face in self.faces:
            for k in face:
                self.neighbors[k].update(set(face)-{k})

    def positions(self,x):
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        x=x.copy()
        a,b=self.row
        closure=self.solver.zip
        # Keep the outside flap forward of the underlap. The allowance
        # fades into the panel over 115 mm rather than pinching one edge.
        for indices,sign,weight in self.strips:
            shift=np.array([-.015*sign,-(.013 if sign>0 else .002),0.])*self.scale
            x[indices]+=weight[:,None]*shift
        cloth=BVHTree.FromPolygons(x.tolist(),self.faces[:len(self.solver.weld.faces)],all_triangles=True)
        result=[x]
        angles=np.arange(self.sides)*2*np.pi/self.sides
        for i,slot in enumerate(closure.slots):
            tangent=x[b[slot+1]]-x[b[slot-1]]
            tangent/=max(np.linalg.norm(tangent),1e-9)
            right=np.cross(tangent,[0,-1,0])
            right/=max(np.linalg.norm(right),1e-9)
            outward=np.cross(right,tangent)
            # A button stays on the underlap when released.
            center=x[b[slot]]-right*.015*self.scale
            ray=Vector(center+outward*.045*self.scale)
            hit,normal,_,_=cloth.ray_cast(ray,Vector(-outward),.085*self.scale)
            if hit is not None:
                center=np.asarray(hit)
                outward=np.asarray(normal)
                if outward[1]>0:outward=-outward
                right=np.cross(tangent,outward)
                right/=max(np.linalg.norm(right),1e-8)
                tangent=np.cross(outward,right)
            radial=np.cos(angles)[:,None]*right+np.sin(angles)[:,None]*tangent
            ring=[center+(radial*r+outward*d)*self.scale for r,d in
                  ((.0075,.0016),(.009,.0028),(.008,.005),(.0055,.004))]
            result.extend(ring+[center+outward*.0016*self.scale,center+outward*.004*self.scale])
        return np.vstack(result)
