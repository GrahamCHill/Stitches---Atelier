# SPDX-License-Identifier: GPL-3.0-or-later
"""Mass-dependent pouch extension and removable, linked prop instances."""
import numpy as np
from mathutils import Matrix, Vector
import bpy


class Load:
    def __init__(self):
        self.sag = self.speed = 0.
        self.previous = None
        self.velocity = np.zeros(3)
        self.item = None

    def clear(self):
        if self.item is not None:
            bpy.data.objects.remove(self.item, do_unlink=True)
            self.item = None

    def step(self, x, start, scale, mass, dt):
        anchor = x[start+175]
        up = x[start+214]-anchor
        up /= max(np.linalg.norm(up), 1e-8)
        if dt:
            velocity = (anchor-self.previous)/dt if self.previous is not None else np.zeros(3)
            gravity = np.array([0.,0.,9.81])+(velocity-self.velocity)/dt
            self.previous, self.velocity = anchor.copy(), velocity
            goal = min(.016, mass*np.clip(gravity@up, 0, 19)/550)
            for _ in range(5):
                self.speed += ((goal-self.sag)*625-self.speed*50)*dt/5
                self.sag += self.speed*dt/5
        outer = x[start:start+169]
        inner = x[start+169:start+338]
        normal = outer-inner
        normal /= np.maximum(np.linalg.norm(normal, axis=1)[:,None],1e-8)
        j,i = np.indices((13,13))
        blend = np.exp(-((i-6)/4)**2-(j/5)**2).reshape(-1,1)
        outer += blend*(normal*((.012 if mass else 0)+self.sag*.65)-up*self.sag)*scale
        return (outer[19]+inner[19])*.5, up, normal[19]

    def display(self, owner, source, x, start, scale, kg, dt):
        if not source or not source.data.vertices:
            self.clear()
            self.step(x,start,scale,0.,dt)
            return
        if self.item is None or self.item.data != source.data:
            self.clear()
            self.item = bpy.data.objects.new('Atelier | Pocket load',source.data)
            owner.users_collection[0].objects.link(self.item)
            self.item.parent = owner
            self.item['atelier_load'] = True
            center = sum((Vector(v) for v in source.bound_box),Vector())/8
            radius = max((v.co-center).length for v in source.data.vertices)
            self.fit = Matrix.Scale(.006*scale/max(radius,1e-8),4) @ Matrix.Translation(-center)
        pos,up,normal = self.step(x,start,scale,kg,dt)
        tangent = Vector(up).cross(Vector(normal)).normalized()
        basis = Matrix((Vector(normal),tangent,Vector(normal).cross(tangent))).transposed()
        self.item.matrix_local = Matrix.Translation(Vector(pos)) @ basis.to_4x4() @ self.fit

