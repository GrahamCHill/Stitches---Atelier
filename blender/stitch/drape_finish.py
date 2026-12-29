# SPDX-License-Identifier: GPL-3.0-or-later
"""Cut-specific ease, compression and surface-bound construction pieces."""
from math import exp,sin,cos,pi
import bpy
from mathutils import Vector as V
from . import tools,closures as c
from .accessories import Builder
from .autofit import clamp

def bell(t,w):
    return exp(-(t/w)**2)

def shape(o,s):
    cut=o['cut']
    mesh=o.data
    layout=mesh.attributes['stitch_layout'].data
    scale=o['shoulder_height']/.38
    amount=s.wrinkle
    pins=o.vertex_groups['Anchors']
    lower=min(v.co.z for v,l in zip(mesh.vertices,layout) if abs(l.vector.z)<=1)
    normals=[v.normal.copy() for v in mesh.vertices]
    # Recover the sewn neckline in strip order, including the front tips.
    neckline={}
    if cut=='HOODIE' and s.hood_down:
        for edge in mesh.edges:
            i,j=edge.vertices
            if layout[j].vector.z==5:i,j=j,i
            if layout[i].vector.z==5 and layout[j].vector.z!=5:
                neckline[layout[i].vector.y]=mesh.vertices[j].co.copy()
    for v,l,n in zip(mesh.vertices,layout,normals):
        u,t,part=l.vector
        x,y,z=v.co
        a=2*pi*t
        d=0
        if part==5:
            if neckline:
                # Cross the shoulder, balloon behind the neck and return inwards
                # at the bound lip. Keep the rim clear of the back panel.
                b=(t-.5)*pi
                back=cos(b)**1.35
                arc=sin(pi*u)
                rim=V((.144*sin(1.64*b),
                       .054+.127*cos(1.78*b)+.009*sin(3*b),
                       .024-.25*back+.012*sin(2*b)))
                rim=scale*rim+V((0,0,o['shoulder_height']))
                crown=V((.018*sin(1.65*b),.09*back,.064+.022*back))
                v.co=neckline[t].lerp(rim,u)+scale*arc*crown
                pins.add([v.index],.9-.29*u*back,'REPLACE')
            else:pins.add([v.index],.62,'REPLACE')
        elif part in (3,4):
            # Local excess length at the elbow and just above the rib cuff.
            # A pair of tapered creases on the inside of the bent elbow.
            k=u+.047*cos(a-.5)+.016*sin(2*a)
            d=(.007*bell(k-.56,.05)-.004*bell(k-.625,.034))*(.52+.48*cos(a))
            if cut in {'JACKET','HOODIE'}:
                d+=.007*bell(u-.80,.1)-.004*clamp((u-.86)*26)
            if u<.95:pins.add([v.index],.23+.43*clamp((u-.56)*3.5),'REPLACE')
        elif part in (6,7):
            k=u+.048*sin(a+u*3)
            d=.006*(bell(k-.44,.06)-.5*bell(k-.51,.04))*(.5+.5*cos(a))
            d+=.005*bell(k-.87,.065)-.006*clamp((u-.93)*20)
            pins.add([v.index],.40+.42*clamp((u-.82)*6)+.22*bell(u-.4,.14),'REPLACE')
        elif abs(part)<=1:
            if cut in {'HOODIE','JACKET'}:
                h=(z-lower)/scale
                k=h+.03*sin(4*u+part)+.012*cos(9*u-3*h)
                d=.009*bell(k-.106,.039)-.003*bell(k-.152,.029)
                d+=.004*sin(10*u+z*6)*bell(h-.18,.12)
                d*=clamp((h-.036)*36)
                d-=.009*clamp((.055-h)*80)
                if o.get('split') and part==-1:d*=clamp(abs(u)*5)
                if h<.044:pins.add([v.index],.37,'REPLACE')
            elif cut in {'GOWN','DRESS','HIGHLOW'}:
                phase=pi*s.pleats*u+.45*sin(8*u+z*6)+.6*part
                d=.007*clamp(-z*6)*(sin(phase)+.4*sin(2*phase+.4))
                d+=.006*bell(z-.056,.07)*sin(23*u+12*z)
                if z<-.027:pins.remove([v.index])
                if abs(z)<.027:pins.add([v.index],.8,'REPLACE')
            elif cut=='CARGO':
                d=.005*sin(19*u+z*9)
                pins.add([v.index],.8 if z>-.085 else .44,'REPLACE')
        v.co+=n*d*amount*scale
    mesh.update()
    # Keep a small fraction of the rest folds in the final deformed surface.
    group=o.vertex_groups.new(name='Fold relief')
    for v,l in zip(mesh.vertices,layout):
        u,t,part=l.vector
        a=t*2*pi
        relief=0
        if part in (3,4,6,7):
            k=u+.032*sin(a+u*6)+.025*cos(a*2)
            relief=sin(k*(68 if part>4 else 55)+sin(2*a))*min(1,bell(k-.53,.14)+bell(k-.805,.13))
        elif abs(part)<=1 and cut in {'HOODIE','JACKET'}:
            h=v.co.z-lower
            relief=sin(104*h+2*sin(8*u)+cos(16*u))*bell(h-.1,.055)
            if part==-1:relief*=clamp(abs(u)*4)
        group.add([v.index],.5+.49*relief,'REPLACE')
    for v,d in zip(mesh.vertices,mesh.attributes['stitch_original'].data):d.vector=v.co

def simulate(o,s):
    mod=c.cloth(o)
    cut=o['cut']
    cloth=mod.settings
    cloth.quality=7
    contact=mod.collision_settings
    contact.use_self_collision=True
    contact.self_distance_min=.0025
    contact.self_friction=3
    contact.collision_quality=4
    cloth.mass={'GOWN':.17,'DRESS':.17,'HOODIE':.38,'CARGO':.32}.get(cut,.25)
    cloth.air_damping=2
    cloth.tension_stiffness=26
    cloth.compression_stiffness=24
    cloth.shear_stiffness=9
    cloth.bending_stiffness={'GOWN':.19,'DRESS':.19,'JACKET':1.15,'HOODIE':.93,'CARGO':.82}.get(cut,.26)
    cloth.bending_damping=1.4
    surface=o.modifiers.new('Tailoring | Fold relief','DISPLACE')
    surface.vertex_group='Fold relief'
    surface.mid_level=.5
    surface.strength=.003*s.wrinkle
    idx=o.modifiers.find('Fit | Refine')
    if idx>=0:o.modifiers.move(len(o.modifiers)-1,idx+1)

    # Relax the coarse simulated cage before clearance. A second check after
    # subdivision and displacement catches vertices displaced into the avatar.
    guard=o.modifiers.get('Fit | Clearance')
    if guard:
        smooth=o.modifiers.new('Motion | Relax','SMOOTH')
        smooth.iterations=4
        smooth.factor=.55
        o.modifiers.move(len(o.modifiers)-1,o.modifiers.find(guard.name))
        final=o.modifiers.new('Motion | Clearance','SHRINKWRAP')
        final.target=guard.target
        final.wrap_mode='OUTSIDE'
        final.offset=.004
        # A concave quad can invalidate the surface-deform bind for a collar.
        if cut in {'JACKET','HOODIE','CARGO','GOWN'}:
            o.modifiers.new('Consistent faces','TRIANGULATE')

def pockets(ctx,o):
    cut=o.get('cut')
    ctx.view_layer.update()
    ev=o.evaluated_get(ctx.evaluated_depsgraph_get())
    base=tuple(o.data.materials[0].diffuse_color[:3]) if o.data.materials else (.15,.15,.15)
    mats=[('Pocket',tuple(.91*c for c in base),0,.85),('Topstitch',tuple(min(1,1.6*c+.02) for c in base),0,.7),
          ('Antique brass',(.56,.31,.10),.84,.28),('Fold',tuple(.54*c for c in base),0,.78)]
    b=Builder(ctx.scene.stitch_closures)
    out=V((0,-1,0))
    zaxis=V((0,0,1))
    def sample(x,z,depth,side=0):
        axis=V((.78*side,-.626,0)) if side else out
        right=V((-axis.y,axis.x,0))
        center=V((side*.115,0,z))+right*x
        ok,p,n,_=ev.ray_cast(center+axis*.46,-axis)
        if not ok:raise ValueError('Pocket extends off the garment')
        return p+axis*depth
    def patch(side,z0,z1,widths,m,relief,flap=False):
        rings=[]
        for i in range(13):
            t=i/12
            z=z0+(z1-z0)*t
            w=widths(t)
            line=[]
            for j in range(19):
                u=j/9-1
                lift=relief*min(1,(1-abs(u))*8)*(.85+.15*sin(t*5))
                if side and not flap:lift+=.0035*cos(3*pi*u)*sin(pi*t)
                line.append(sample(w*u,z+(.014*abs(u)**3*(1-t) if flap else 0),.004+lift+(relief if flap else 0),side))
            rings.append(line+[p-out*.002 for p in reversed(line)])
        b.surface(rings,m,False,True)
        for j in (1,17):
            b.tube([r[j]+out*.0007 for r in rings],.0008,out,1,False,6)
        for ring in (rings[1],rings[-2]):
            b.tube([p+out*.001 for p in ring[:19]],.00065,zaxis,1,False,6)
        if flap:
            p=rings[4][9]
            normal=V((.78*side,-.626,0))
            b.tube([p,p+normal*.004],.006,zaxis,2,False,12)
    if cut=='HOODIE':
        bottom=min(v.co.z for v,l in zip(o.data.vertices,o.data.attributes['stitch_layout'].data) if abs(l.vector.z)<=1)
        patch(0,bottom+.052,bottom+.209,lambda t:.149-.063*clamp((t-.29)*1.48),0,.008)
    elif cut=='CARGO':
        for side in (-1,1):
            patch(side,-.487,-.318,lambda t:.082-.008*(1-t)**7,0,.016)
            patch(side,-.362,-.298,lambda t:.084,3,.012,True)
    elif cut=='JACKET':
        for side in (-1,1):
            x=side*.088
            z0=o['shoulder_height']*.41
            rings=[]
            for i in range(12):
                z=z0+.102*i/11
                line=[sample(x+.047*(j/7-1),z,.004+.003*sin(pi*j/14)) for j in range(15)]
                rings.append(line+[p-out*.002 for p in reversed(line)])
            b.surface(rings,0,False,True)
            for j in (1,13):b.tube([r[j]+out*.001 for r in rings],.0008,out,1,False,6)
            flap=[]
            for i in range(6):
                line=[sample(x+.051*(j/7-1),z0+.073+i*.007+.009*abs(j/7-1),.012) for j in range(15)]
                flap.append(line+[p-out*.003 for p in reversed(line)])
            b.surface(flap,3,False,True)
            b.tube([flap[2][7],flap[2][7]+out*.004],.005,zaxis,2,False,12)
    else:raise ValueError('Select a hoodie, cargo trousers or jacket')
    trim=b.build(ctx,name='Pocket construction',materials=mats)
    trim.matrix_world=o.matrix_world.copy()
    trim['accessory']='POCKET'
    if c.bind(ctx,trim,o,True)!='FLEX':
        bpy.data.objects.remove(trim,do_unlink=True)
        tools.activate(ctx,o)
        raise ValueError('Pocket surface bind failed')
    tools.activate(ctx,o)

class STITCH_OT_patch(bpy.types.Operator):
    bl_idname='stitch.add_pockets'
    bl_label='Attach tailored pockets'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        try:
            o=ctx.object
            if not o or not c.cloth(o):raise ValueError('Select fitted cloth')
            c.editable(ctx,o)
            pockets(ctx,o)
        except (ValueError,RuntimeError) as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        return {'FINISHED'}
