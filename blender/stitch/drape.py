# SPDX-License-Identifier: GPL-3.0-or-later
"""Rest placement and isolated Blender Cloth playback for presentation copies."""
import bpy
from math import pi, sin, cos, sqrt, isfinite, exp
from mathutils import Vector,Matrix

LOWER={'SKIRT','FLUTE','BIAS','CARGO'}
DRESSES={'GOWN','DRESS','HIGHLOW'}
SKIRTS=LOWER-{'CARGO'}


def clamp(x):
    return max(0,min(1,x))


def gathered(obj,s,u,z,bottom):
    t=clamp(-z/bottom)
    phase=pi*obj.get('pleats',6)*u+.24*sin(6*u+.7)+.24*t
    depth=obj.get('gathers',.026)*s.volume*(1.5 if obj.get('cut')=='FLUTE' else 1)
    return depth*t**.63*(cos(phase)+.25*cos(2*phase))*(1-u*u)**.5


def sleeve(obj,s,t,b,sign,height,length):
    # Rotate the cross section from the vertical armhole to the cuff plane.
    transition=clamp(t*length/.145)
    radius=(.071-.016*t)*(1-(1-obj.get('cuff',.79))*clamp((t-.84)*22))
    radial=-cos(b)*radius
    tilt=.11+.26*(1-t)**2
    x=s.span/200+.046+.046*(1-exp(-t*7))+.103*t
    x+=radial*cos(tilt)*transition
    y=-radius*sin(b)*(.83-.18*t)-.051*clamp((t-.42)/.58)**1.4
    z=height-.125-(length-.01)*t+radial*(1-transition+transition*sin(tilt))
    z+=.008*sin(b+sign*.5)*exp(-((t-.58)/.16)**2)
    return Vector((sign*x,y,z))


def place(obj,s):
    mesh=obj.data
    layout=mesh.attributes.get("stitch_layout")
    rest=mesh.attributes.get("stitch_original")
    custom=layout is None or rest is None or 'panels' in obj
    cut=obj.get('cut','CUSTOM')
    lower=cut in LOWER
    top=max(v.co.z for v in mesh.vertices)
    height=obj.get("shoulder_height",.44)
    pin=obj.vertex_groups.get('Anchors') or obj.vertex_groups.new(name='Anchors')
    if custom or s.keep_shape:
        # Keep the designer's panel arrangement and anchors intact.
        if not any(g.group==pin.index and g.weight>.05 for v in mesh.vertices for g in v.groups):
            pin.add([v.index for v in mesh.vertices if v.co.z>top-.012],1,'REPLACE')
        return top,lower
    pin.remove(list(range(len(mesh.vertices))))
    grain=mesh.attributes['stitch_grain']
    span=s.span/200
    bottom=max(.1,-min(v.co.z for v in mesh.vertices))
    for v in mesh.vertices:
        u,lift,part=layout.data[v.index].vector
        x,y,z=rest.data[v.index].vector
        edit=v.co-Vector((x,y,z))
        a=abs(u)
        anchor=False
        if part in (3,4):
            t=u
            b=lift*2*pi
            length=obj.get('sleeve_length',{'TEE':.235,'GOWN':.31}.get(cut,.54))
            radius=1 if cut=='TEE' else 1-.34*t
            xx=span+.082+.138*t*length/.235-.066*t*cos(b)*radius
            yy=-.063*sin(b)*radius
            zz=height-.141-.211*t*length/.235-.063*cos(b)*radius
            xx*=(-1 if part==3 else 1)
            if length>.36:
                xx,yy,zz=sleeve(obj,s,t,b,(-1 if part==3 else 1),height,length)
        elif part==5:
            # Lay the hood behind the bar, leaving the hook and neckline clear.
            t=u
            back=sin(pi*lift)
            xx=x*(1+.28*t)+.017*sin(pi*lift*2)*sin(pi*t)
            yy=.028*back+.12*t+.018*sin(4*pi*lift)*t-.105*(1-back)
            zz=height-.06+.055*back+.061*sin(pi*t)-(.07+.17*back)*t*t
            zz+=s.hood_roll*(.034*sin(pi*t)+.038*(1-back)*t)
            zz-=.046*(1-back)**1.6*sin(pi*t)
            xx+=.012*(1-back)*sin(pi*t)
            anchor=.28<t<.49 and back>.18
        elif lower:
            xx,yy,zz=x,y,z
            if part<=1:
                blend=max(0,1+z/.22)
                xx=x*(1-blend)+blend*u*min(span, .24)
                yy=y*(1-.90*blend)
                anchor=z>-.012
                if cut in SKIRTS:
                    t=clamp(-z/bottom)
                    width=min(span,.24)+(abs(grain.data[v.index].vector.x)/max(a,.001)*.77-min(span,.24))*t**.74
                    xx=u*width
                    yy=part*(.014+.10*t+gathered(obj,s,u,z,bottom))*sqrt(max(0,1-a*a))
        else:
            sign=part if part else (1 if y>0 else -1)
            depth=(.065-.047*lift)*max(0,1-a**4)**.52
            fold=(.013*sin(13*u+.9*sin(6*z))+.007*cos(24*u+3*z+.3*sign))*(1-lift)*(1-a**4)
            wide=cut in {'TEE','JACKET','HOODIE'}
            flat=abs(grain.data[v.index].vector.x)/max(a,.001)
            half=.916*flat
            xx=u*(half*(1-lift)+(span+(.068 if wide else .016))*lift)
            if obj.get('split',cut=='JACKET') and sign<0:
                xx+=(obj.get('opening',.028)/2+.026*lift**2)*(1-a)**2*(1 if x>0 else -1)
            yy=sign*(depth+fold+.055*a**4*sin(lift*pi))
            zz=z-.040*a*lift-.009*sin(4*u+1)*max(0,-z*3)
            if cut in DRESSES:
                xx*=1-s.cinch*.19*exp(-(z/.14)**2)
                yy+=sign*gathered(obj,s,u,z,bottom)
                if z<0:
                    xx*=1-.14*clamp(-z/bottom)
                    yy+=sign*.04*clamp(-z/bottom)*(1-a*a)
            if lift>.999 and part==0:
                yy=0
                zz=height+.002-.265*abs(xx)-.041*max(0,a-.68)
                anchor=abs(xx)<span+.018
            elif lift>.999:
                yy=sign*.026*sqrt(max(0,1-(u/(.30 if wide else .40))**2))
                zz-=.013
        v.co=Vector((xx,yy,zz))+edit
        if anchor:
            pin.add([v.index],1,'REPLACE')
    mesh.update()
    return 0 if lower else height,lower


def support(obj,s,pts):
    """Blend the simulated result with the cut's construction lines at stiff edges."""
    mesh=obj.data
    layout=mesh.attributes.get("stitch_layout")
    marked=obj.vertex_groups.get("Front support")
    tags=mesh.attributes.get("stitch_fastener")
    closed=bool(tags and any(d.value for d in tags.data))
    if marked:
        # Blend into neighbouring fabric over a short falloff, excluding sewing springs.
        weights=[max((g.weight for g in v.groups if g.group==marked.index),default=0.) for v in mesh.vertices]
        for _ in range(3):
            prev=weights[:]
            for e in mesh.edges:
                if e.is_loose:
                    continue
                i,j=e.vertices
                weights[i]=max(weights[i],prev[j]*.55)
                weights[j]=max(weights[j],prev[i]*.55)
        for v,p,w in zip(mesh.vertices,pts,weights):
            p.x+=(v.co.x-p.x)*w*s.support
            p.y+=(v.co.y-p.y)*w*s.support
    if s.keep_shape or layout is None or 'panels' in obj:
        return
    cut=obj.get('cut')
    bottom=max(.1,-min(v.co.z for v in mesh.vertices))
    for v,p in zip(mesh.vertices,pts):
        u,lift,part=layout.data[v.index].vector
        a=abs(u)
        if part in (3,4) and obj.get('sleeve_length',.235)>.36:
            t=u
            weight=s.arm_relax*clamp(t*4)*.78
            p.xyz=p.lerp(v.co,weight)
        elif part==5:
            p.xyz=p.lerp(v.co,.67*s.hood_roll)
        elif not closed and part==-1 and obj.get('split',cut=='JACKET'):
            side=-1 if v.co.x<0 else 1
            w=s.support*(1-a)**3
            p.x=p.x*(1-w)+v.co.x*w
            p.y=p.y*(1-w)+v.co.y*w
            p.x=side*max(side*p.x,.36*obj.get('opening',.028)*(1-a))
        if cut in SKIRTS|DRESSES and abs(part)<=1:
            if cut in DRESSES:
                w=.74*s.cinch*exp(-(v.co.z/.16)**2)
                p.x=p.x*(1-w)+v.co.x*w
            if v.co.z<0:
                w=.57*clamp(-v.co.z/bottom)**.5
                p.y=p.y*(1-w)+v.co.y*w
                p.x=p.x*(1-w)+v.co.x*w


def settle(ctx,obj,s):
    """Run in a temporary scene. Original cache, timeline and collision objects stay untouched."""
    top,lower=place(obj,s)
    if not s.frames:
        return top,lower
    temp=bpy.data.scenes.new('Stitches — Atelier | Drape calculation')
    sim=obj.copy()
    sim.data=obj.data
    temp.collection.objects.link(sim)
    sim.parent=None
    sim.matrix_world=Matrix.Identity(4)
    sim.animation_data_clear()
    sim.constraints.clear()
    sim.modifiers.clear()
    try:
        cloth=sim.modifiers.new("Drape",'CLOTH')
        cloth.settings.vertex_group_mass='Anchors'
        cloth.settings.quality=s.quality
        cloth.settings.mass=s.mass
        cloth.settings.tension_stiffness=35
        cloth.settings.compression_stiffness=30
        cloth.settings.shear_stiffness=20
        cloth.settings.bending_stiffness=s.bend
        cloth.settings.air_damping=3
        cloth.settings.use_sewing_springs=any(e.is_loose for e in sim.data.edges)
        cloth.settings.sewing_force_max=5
        cloth.collision_settings.use_self_collision=True
        cloth.collision_settings.self_distance_min=.0025
        cloth.collision_settings.self_friction=3
        with ctx.temp_override(scene=temp,view_layer=temp.view_layers[0]):
            for frame in range(1,s.frames+1):
                temp.frame_set(frame)
                evaluated=sim.evaluated_get(ctx.evaluated_depsgraph_get())
            pts=[v.co.copy() for v in evaluated.data.vertices]
        if len(pts)!=len(obj.data.vertices) or any(not isfinite(p.length) or p.length>10 for p in pts):
            raise ValueError("Unstable cloth. Increase quality or check panel placement")
        support(obj,s,pts)
        for v,p in zip(obj.data.vertices,pts):
            if not lower and not s.keep_shape and 'stitch_layout' in obj.data.attributes:
                if top-.15<p.z and abs(p.x)<s.span/200+.025:
                    part=obj.data.attributes['stitch_layout'].data[v.index].vector.z
                    if abs(part)==1:
                        p.y=part*max(abs(p.y),.016*min(1,(p.z-top+.15)/.065))
            v.co=p
        obj.data.update()
    finally:
        bpy.data.objects.remove(sim,do_unlink=True)
        bpy.data.scenes.remove(temp)
    return top,lower
