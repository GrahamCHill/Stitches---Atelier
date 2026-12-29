# SPDX-License-Identifier: GPL-3.0-or-later
"""Build padded lasts in the avatar's rest space, in millimetres."""
from math import pi, sin, cos
import numpy as np
import bpy
from mathutils import Vector
from . import tools

ANGLES = np.arange(64)*pi/32
NORMALS = np.stack([np.sin(ANGLES), -np.cos(ANGLES)],axis=1)


def section(points, edges, axis, low, high):
    # Include intersections of long edges with the slab on sparse game meshes.
    z = points[:,axis]
    parts = [points[(z>=low)&(z<=high)]]
    for level in (low,high):
        a,b = edges.T
        crossing = (z[a]<level)!=(z[b]<level)
        a,b = a[crossing],b[crossing]
        u = (level-z[a])/(z[b]-z[a])
        parts.append(points[a]+(points[b]-points[a])*u[:,None])
    return np.concatenate(parts)


class Outline:
    """Convex cross section with a rounded offset. Sample using an elliptical ray."""
    def __init__(self, points, padding, ground=None):
        if len(points)<3:
            raise ValueError("Incomplete foot or calf. Check avatar and cuff height")
        support = (points @ NORMALS.T).max(axis=0)+padding
        self.center = (points.min(axis=0)+points.max(axis=0))*.5
        if ground is not None:
            self.center[1]=ground
        self.extent = np.ptp(points,axis=0)*.5+padding
        self.planes = NORMALS/(support-NORMALS@self.center)[:,None]

    def at(self, x,y):
        ray = self.extent*(x,y)
        return self.center+ray/(self.planes@ray).max()


class Fit:
    def __init__(self,body,side,style,sole,clearance):
        if not body or body.type!='MESH' or not body.data.edges:
            raise ValueError("Choose a full standing avatar mesh")
        mesh=body.data
        # Rest data avoids fitting to the current walk pose.
        scale=np.abs(body.matrix_world.to_scale()[:])*1000
        if scale.min()<1.e-6:
            raise ValueError("Avatar has zero scale")
        self.scale=scale
        p=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',p)
        p=p.reshape(-1,3)*scale
        ground=p[:,2].min()
        h=np.ptp(p[:,2])
        if not 450<h<4000:
            raise ValueError("Use an upright avatar in metres, local Z up and facing -Y")
        # Split at the gap between the ankles rather than the object origin.
        feet=p[p[:,2]<ground+h*.055]
        mid=(feet[:,0].min()+feet[:,0].max())*.5
        self.mid=mid
        self.height=h
        mask=((p[:,0]-mid)*side>0)&(p[:,2]<ground+.37*h)
        ids=np.full(len(p),-1)
        ids[mask]=np.arange(mask.sum())
        edges=np.empty(len(mesh.edges)*2,dtype=np.int32)
        mesh.edges.foreach_get('vertices',edges)
        edges=ids[edges.reshape(-1,2)]
        self.edges=edges[(edges>=0).all(axis=1)]
        self.points=p[mask]
        bottom=self.points[:,2].min()
        self.points[:,2]-=bottom
        self.bottom=bottom
        footprint=self.points[self.points[:,2]<.05*h]
        if len(footprint)<12:
            raise ValueError("Use a standing rest pose with two distinct feet")
        self.front=footprint[:,1].min()
        self.back=footprint[:,1].max()
        self.length=self.back-self.front
        if self.length<.08*h or self.length>.24*h:
            raise ValueError("Could not separate feet. Use a standing rest pose facing -Y")
        self.sock=style=='SOCKS'
        self.floor=sole+(7 if style in ('SANDAL','SLIDE') else 4)
        self.ease=clearance
        self.outlines={}
        self.base=Outline(footprint[:,:2],clearance+(1 if self.sock else 5))

    def point(self,a,z,w):
        level=z-self.floor
        if level<1:
            outline=self.base
            factor=1+(w-.96)*.48
        else:
            if z not in self.outlines:
                r=14 if self.sock else 11
                band=section(self.points,self.edges,2,level-r,level+r)
                self.outlines[z]=Outline(band[:,:2],self.ease+(0 if self.sock else 3))
            outline=self.outlines[z]
            factor=1
        x,y=outline.at(sin(a),-cos(a))
        x,y=outline.center+factor*(np.array([x,y])-outline.center)
        return Vector((x,y,level))

    def strap(self,y,width,tilt):
        center=self.front+(y+204)/270*self.length
        extent=width*.5+4
        band=section(self.points,self.edges,1,center-extent,center+extent)
        band=band[band[:,2]<self.length*.48]
        # Extend the cross section down to the footbed at both roots.
        arch=band[:,[0,2]]
        if len(arch)<3:
            raise ValueError("Cannot find the instep. Check foot orientation and mesh density")
        arch=np.vstack((arch,[arch[:,0].min(),-5],[arch[:,0].max(),-5]))
        outline=Outline(arch, self.ease+2, ground=-5)
        def point(a):
            x,z=outline.at(cos(a),sin(a))
            return Vector((x,center+tilt*cos(a)*.25,z))
        return point

    def heel(self):
        band=section(self.points,self.edges,2,29,83)
        band=band[band[:,1]>self.back-self.length*.50]
        outline=Outline(band[:,:2], self.ease+3)
        def point(a):
            x,y=outline.at(cos(a),sin(a))
            return Vector((x,y,47+12*sin(a)))
        return point

    def local(self,p):
        return Vector((p.x/self.scale[0],p.y/self.scale[1],(p.z+self.bottom)/self.scale[2]))


def leg_rig(ctx,body):
    """Optional lower-body FK rig for a standing mesh without an armature."""
    if body.find_armature() or any(m.type=='ARMATURE' for m in body.modifiers):
        raise ValueError("Use the existing armature and its deform weights")
    if body.data.users!=1 or not body.is_editable or not body.data.is_editable:
        raise ValueError("Use an editable, single-user body mesh")
    fits={code:Fit(body,sign,'SOCKS',0,6) for code,sign in [('L',1),('R',-1)]}
    f=fits['L']
    h=f.height
    ground=min(ff.bottom for ff in fits.values())
    joints={}
    for side,fit in fits.items():
        def joint(z):
            band=section(fit.points,fit.edges,2,(z-.009)*h,(z+.009)*h)
            if len(band)<3:
                raise ValueError("Could not locate the lower leg")
            x,y,_=(band.min(axis=0)+band.max(axis=0))*.5
            return fit.local(Vector((x,y,h*z)))
        knee=joint(.275)
        ankle=joint(.055)
        hip=Vector((knee.x*.75+.25*f.mid/f.scale[0],knee.y,(ground+h*.51)/f.scale[2]))
        toe=Vector((ankle.x,(fit.front+fit.length*.18)/f.scale[1],(fit.bottom+.015*h)/f.scale[2]))
        joints[side]=[hip,knee,ankle,toe]
    pelvis=(joints['L'][0]+joints['R'][0])*.5
    bones=[('Pelvis',pelvis,pelvis+Vector((0,0,.075*h/f.scale[2])),None)]
    for side,j in joints.items():
        parent='Pelvis'
        for name,a,b in zip(('Thigh','Shin','Foot'),j,j[1:]):
            name+='.'+side
            bones.append((name,a,b,parent))
            parent=name
    if any(body.vertex_groups.get(name) for name,*_ in bones):
        raise ValueError("Leg weight groups already exist. Assign their armature first")
    data=bpy.data.armatures.new('Atelier legs')
    arm=bpy.data.objects.new(data.name,data)
    ctx.collection.objects.link(arm)
    arm.matrix_world=body.matrix_world
    tools.activate(ctx,arm)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,a,b,parent in bones:
        bone=data.edit_bones.new(name)
        bone.head,bone.tail=a,b
        if parent:bone.parent=data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={name:body.vertex_groups.new(name=name) for name,*_ in bones}
    def smooth(x):
        t=min(1,max(0,x))
        return t*t*(3-2*t)
    for v in body.data.vertices:
        x=v.co.x*f.scale[0]-f.mid
        side='L' if x>0 else 'R'
        z=(v.co.z*f.scale[2]-ground)/h
        leg=smooth((.54-z)/.11)*smooth(abs(x)*40/h)
        shin=smooth((.316-z)/.082)
        foot=smooth((.086-z)/.051)
        for name,w in [('Pelvis',1-leg),('Thigh.'+side,leg*(1-shin)),
                       ('Shin.'+side,leg*shin*(1-foot)),('Foot.'+side,leg*shin*foot)]:
            if w>0:groups[name].add([v.index],w,'REPLACE')
    mod=body.modifiers.new('Atelier legs','ARMATURE')
    mod.object=arm
    mod.use_deform_preserve_volume=True
    tools.activate(ctx,body)
    return arm


def skin(ctx,ob,body):
    ob.parent=body
    ob.location=(0,0,0)
    ctx.view_layer.update()
    tools.rig(ctx,ob,body)
    mod=ob.modifiers[0]
    source=next((m for m in body.modifiers if m.type=='ARMATURE' and m.object==mod.object),None)
    if source:
        mod.use_deform_preserve_volume=source.use_deform_preserve_volume

