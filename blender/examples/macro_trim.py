# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional static high-poly trim for Cycles product photography. Z up."""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def fabric(name,tint,scale=840):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    graph=mat.node_tree
    shader=graph.nodes.get('Principled BSDF')
    shader.inputs['Sheen Weight'].default_value=.135
    shader.inputs['Sheen Roughness'].default_value=.68
    shader.inputs['Roughness'].default_value=.81
    coords=graph.nodes.new("ShaderNodeTexCoord")
    source=coords.outputs['Object']
    previous=None
    for freq,depth,power in ((28,.002,.4),(163,.00094,.43),(scale,.00044,.63)):
        grain=graph.nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value=freq
        grain.inputs['Detail'].default_value=3.
        grain.inputs['Roughness'].default_value=.67
        graph.links.new(source,grain.inputs['Vector'])
        bump=graph.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=power
        bump.inputs['Distance'].default_value=depth
        graph.links.new(grain.outputs['Fac'],bump.inputs['Height'])
        if previous: graph.links.new(previous.outputs[0],bump.inputs['Normal'])
        previous=bump
    graph.links.new(previous.outputs[0],shader.inputs['Normal'])
    ramp=graph.nodes.new('ShaderNodeValToRGB')
    for stop,factor in zip(ramp.color_ramp.elements,(.42,1.55)):
        stop.color=(*[v*factor for v in tint],1)
    graph.links.new(grain.outputs['Fac'],ramp.inputs[0])
    graph.links.new(ramp.outputs[0],shader.inputs['Base Color'])
    return mat


def trim(obj,cut,metal):
    ctx=bpy.context
    ctx.view_layer.update()
    surface=BVHTree.FromObject(obj,ctx.evaluated_depsgraph_get())
    thread=fabric('Waxed thread',(.53,.38,.20),1600)
    seam=fabric('Binding',{'HOODIE':(.023,.051,.08),'CARGO':(.065,.085,.042),
                            'JACKET':(.205,.045,.012),'DRESS':(.088,.013,.033)}[cut])
    cord=fabric('Cord',(.32,.285,.236))
    dark=fabric('Recess',(.011,.009,.009))
    objects=[]
    curves={}

    def path(points,r,material,loop=False):
        key=(material.name,r)
        if key not in curves:
            data=bpy.data.curves.new(material.name,'CURVE')
            data.dimensions='3D'
            data.bevel_depth=r
            data.bevel_resolution=3
            data.use_fill_caps=True
            data.materials.append(material)
            ob=bpy.data.objects.new(material.name,data)
            ctx.collection.objects.link(ob)
            objects.append(ob)
            curves[key]=data
        spline=curves[key].splines.new('POLY')
        spline.points.add(len(points)-1)
        for p,v in zip(spline.points,points): p.co=(*v,1)
        spline.use_cyclic_u=loop

    def circle(center,r,tube,mat,normal):
        u=normal.orthogonal().normalized()
        v=normal.cross(u).normalized()
        path([center+r*(u*math.cos(t)+v*math.sin(t)) for t in np.arange(64)*math.pi/32],tube,mat,True)

    def stitch(points,mat=thread):
        for a,b in zip(points,points[1:]):
            if (a-b).length>.008:continue
            path([a.lerp(b,s)+axis*(.00032*math.sin(math.pi*s)) for s in (.04,.25,.5,.75,.96)],.00032,mat)

    def sample(u,z,raise_by=.001):
        start=axis*2+across*u+Vector((0,0,z))
        p=surface.ray_cast(start,-axis)[0]
        if p is None:raise ValueError((cut,u,z))
        return p+axis*raise_by

    axis=Vector((0,-1,0))
    across=Vector((1,0,0))
    if cut=='HOODIE':
        for sign in (-1,1):
            p=sample(sign*.067,1.467,.0016)
            circle(p,.008,.00155,metal,axis)
            circle(p+.00035*axis,.0057,.00145,dark,axis)
            # Several helices wrap a curved core, with unequal hanging lengths.
            def center(t):
                u=p.x+sign*(.008*math.sin(4.8*t)+.006*t)
                z=p.z-(.125+sign*.010)*t
                return sample(u,z,.002+.009*(1-math.exp(-26*t))+.002*math.sin(5*t))
            path([center(t) for t in np.linspace(0,1,80)],.0033,cord)
            for i in range(8):
                pts=[]
                for t in np.linspace(0,1,600):
                    a=math.pi*(i/4+t*46)
                    pts.append(center(t)+Vector((.003*math.sin(a),.003*math.cos(a),0)))
                path(pts,.00072,cord)
            end=center(1)
            path([end,end+Vector((0,0,-.019))],.0039,metal)
            for dz in (.003,.005,.017):
                circle(end+Vector((0,0,-dz)),.004,.00035,dark,Vector((0,0,1)))
            for zoff in (0,.005):
                pts=[sample(sign*u,1.448+u*.72-zoff) for u in np.linspace(.0,.109,34)]
                if not zoff:path(pts,.0023,seam)
                else:stitch(pts)
        # Follow the actual rear seam instead of drawing a straight dark stripe.
        axis=Vector((0,1,0))
        for u in (-.005,0,.005):
            pts=[sample(u,z) for z in np.linspace(1.520,1.668,35)]
            for angle in np.linspace(.03,2.25,90):
                direction=Vector((0,math.cos(angle),math.sin(angle)))
                start=Vector((u,0,1.668))+direction*.5
                hit=surface.ray_cast(start,-direction)[0]
                if hit is not None: pts.append(hit+direction*.00065)
            if u:stitch(pts,seam)
            else:path(pts,.00115,seam)
        path([sample(u,1.52+.22*abs(u)) for u in np.linspace(-.084,.084,66)],.00145,seam)
    elif cut=='JACKET':
        # The actual buttons are part of the garment mesh. Do not cast
        # stitches onto them.
        for u in (-.016,.019):
            path([sample(u,z) for z in np.linspace(1.105,1.443,94)],.00135,seam)
            stitch([sample(u+.003,z) for z in np.linspace(1.105,1.443,77)])
        for offset in (-.006,.006):
            pts=[sample(u,1.356+offset+.035*u,.0023) for u in np.linspace(.06,.161,25)]
            path(pts,.004,seam)
            stitch([p+axis*.00395 for p in pts])
    elif cut=='CARGO':
        # The grid is bottom first, on the positive X thigh.
        axis=Vector((1,0,0))
        outer=np.array([v.co[:] for v in obj.data.vertices[-338:-169]]).reshape(13,13,3)
        def strip(points):
            pts=[Vector(p)+axis*.0012 for p in points]
            path(pts,.0027,seam)
            stitches=[]
            for a,b in zip(pts,pts[1:]):
                for t in (0,1/3,2/3):
                    stitches.append(a.lerp(b,t)+axis*.0025)
            stitch(stitches)
        strip(outer[:,0])
        strip(outer[:,-1])
        strip(outer[0])
        strip(outer[-1])
        strip(outer[-2])
        for j in (2,10):
            p=Vector(outer[11,j])+axis*.003
            circle(p,.004,.002,metal,axis)
    else:
        # Wrapped velvet sash, hand-stitched edges and rounded brass buckle.
        # Complete waist cross-sections. Cast from inside to avoid the sleeves.
        def ring(z,offset):
            origin=Vector((0,-.025,z))
            result=[]
            for a in np.arange(256)*math.tau/256:
                d=Vector((math.sin(a),-math.cos(a),0))
                hit=surface.ray_cast(origin,d)[0]
                if hit is None:raise ValueError("Open waist section")
                result.append(hit+offset*d)
            return result
        for z in np.linspace(1.106,1.147,18):
            path(ring(z,.0045),.0019,seam,True)
        for z in (1.108,1.145):
            row=ring(z,.0065)
            stitch(row+[row[0]])
        buckle=[]
        for x,z,a in ((.024,1.14,0),(-.024,1.14,math.pi/2),(-.024,1.113,math.pi),(.024,1.113,math.pi*1.5)):
            for t in np.linspace(a,a+math.pi/2,12):
                buckle.append(sample(x+.006*math.cos(t),z+.006*math.sin(t),.011))
        path(buckle,.003,metal,True)
        path([sample(.0,z,.011) for z in (1.107,1.146)],.0019,metal)
        path([sample(u,1.126,.012) for u in (0,.031)],.00135,metal)
        for u in (-.073,.075):
            path([sample(u,z,.011) for z in np.linspace(1.102,1.152,18)],.004,seam)
    return objects
