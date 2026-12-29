# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable shoe lasts and coordinated uppers. Model dimensions below are in mm."""
from math import sin, cos, pi, copysign, exp
from types import SimpleNamespace
import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, FloatVectorProperty, BoolProperty
from . import foot_fit
from mathutils import Vector as V
from .accessories import Builder, rounded

STYLES = [('TRAINER','Court trainer'), ('BOOT','Lace-up boot'), ('LOAFER','Penny loafer'),
          ('SANDAL','Strap sandal'), ('SLIDE','Pool slide'), ('SOCKS','Ribbed socks')]
X,Y,Z = V((1,0,0)), V((0,1,0)), V((0,0,1))


def last(style, side, cuff, sole, rows, fit=None):
    b = Builder(SimpleNamespace(sides=8, metal='GOLD', kind=style))
    boot = style == 'BOOT'
    sock = style == 'SOCKS'
    open_toe = style in ('SANDAL','SLIDE')
    if sock:
        sole = 0
    def square(v):
        return copysign(abs(v)**.79, v)

    # Width follows the ball, narrow waist and heel of the foot.
    def point(a, z, w=1., depth=1., shift=0., rise=0.):
        if fit:
            return fit.point(a,z,w)
        t = square(cos(a))
        u = square(sin(a))
        y = shift-135*depth*t
        span = 51*w*(1+.095*t-.13*exp(-((t+.25)/.38)**2)*depth)
        x = span*u-side*(5*t+3*t*t)*depth
        return V((x, y-69, z+rise*max(t,0)**5))

    def ring(*args):
        return [point(2*pi*k/48,*args) for k in range(48)]

    def layer(profile, slot):
        b.surface([ring(*r) for r in profile],slot,False,True)

    if not sock:
        # Rolled outsole, inset midsole and contrasting welt.
        layer([(0,.955,.98,0,9),(2,1.01,1,0,9),(sole*.30,1.01,1,0,9),
               (sole*.32,.994,.996,0,9)],1)
        layer([(sole*.32,.99,.995,0,9),(sole*.41,1.01,1,0,9),
               (sole-2,1.01,1,0,8),(sole,.97,.99,0,8)],2)
        b.tube(ring(sole-3,1.011,1,0,8),.9,Z,3)
        if boot or style=='LOAFER':
            b.tube(ring(sole, .975,.992,0,8),1.1,Z,4)

    if open_toe:
        layer([(sole,.966,.985,0,8),(sole+3,.95,.976,0,8),(sole+5,.91,.958,0,8)],0)
        def strap(y, width, radius, height, tilt):
            # Rectangular section with a rounded edge and two piped seams.
            loops=[]
            arch=fit.strap(y,width,tilt) if fit else None
            for k in range(33):
                a=pi*k/32
                path=V((radius*cos(a)-2,y+tilt*cos(a),sole+2+height*sin(a)**.78))
                if arch:path=arch(a)
                normal=V((cos(a),0,sin(a)))
                loops.append([path+Y*(width*u*.5)+normal*(2.2*v) for u,v in rounded(1,1,.25,3)])
            b.surface(loops,3,False,True)
            for i in (0,len(loops[0])//2):
                b.tube([r[i] for r in loops],.85,Y,4,False)
        if style=='SLIDE':
            strap(-120,76,51,64,4*side)
        else:
            strap(-146,30,53,48,-6*side)
            strap(-73 if fit else -61,28,46,81,13*side)
            # Back strap with a brass keeper.
            heel=fit.heel() if fit else lambda a: V((43*cos(a),-14+68*sin(a),sole+54+12*sin(a)))
            b.surface([[heel(a)+
                        Z*(11*u)+V((cos(a),sin(a),0))*(2*v)
                        for u,v in rounded(1,1,.25,3)]
                       for a in [-.62+(pi+1.24)*j/32 for j in range(33)]],3,False,True)
            center=heel(-.32 if side>0 else pi+.32)+X*(side*2) if fit else V((side*42,-40,sole+54))
            b.oval(center,Y,Z,10,12,1.65,5)
        return b

    # The front of each successive ring recedes into the instep. The opening
    # rolls over into a separate dark lining instead of a flat ankle cap.
    high = cuff if sock else (180 if boot else 88 if style=='LOAFER' else 103)
    profile=[(sole,.95,.98,0,7),(sole+7,.962,.98,0,8),
             (sole+30,.96,.966,1,6),(sole+40,.925,.91,7,4),
             (sole+48,.88,.79,21,2),(sole+62,.85,.62,41,0),
             (sole+77,.81,.48,57,0)]
    if not sock:
        # Low toe box, rising smoothly toward the instep.
        profile[2:5]=[(sole+21,.96,.966,1,6),(sole+29,.925,.91,7,4),
                      (sole+38,.88,.79,21,2)]
    if sock:
        profile[:2]=[(1,.90,.95,0,7),(6,.96,.98,0,7)]
    if sock or boot:
        profile.extend([(sole+90,.82,.415,64,0),(sole+high-20,.88,.405,65,0)])
    profile.extend([(sole+high-5,.86,.409,65,0),(sole+high,.84,.396,65,0)])
    base=len(b.pts)
    b.surface([ring(*r) for r in profile],0,False,False)
    lip=sole+high
    # Share the rolled edge with the outside and close both ends of the lining.
    start=len(b.pts)-48
    if fit:
        # Follow the entire foot cavity. A cap across the ankle cuts through the foot.
        lining=[]
        for row in reversed(profile):
            loop=ring(*row)
            center=sum(loop,V())/len(loop)
            dz=1 if row==profile[0] else (-2 if row[0]<sole+82 else 0)
            lining.append([p-(p-center).normalized()*2+Z*dz for p in loop])
    else:
        lining=[ring(*r) for r in [(lip+1,.79,.38,65),(lip-2,.74,.36,65),(lip-18,.73,.355,65),(sole+14,.71,.35,65)]]
    for loop in lining:
        b.pts.extend(loop)
        for j in range(48):
            k=(j+1)%48
            b.faces.append([start+j,start+k,start+48+k,start+48+j])
            b.styles.append((1,True))
            b.uv.extend((b.islands,u,v) for u,v in [(j/48,0),((j+1)/48,0),((j+1)/48,1),(j/48,1)])
        b.islands+=1
        start+=48
    for idx in (base,start):
        b.faces.append(list(range(idx,idx+48)))
        b.styles.append((1,False))
        b.uv.extend((b.islands,.5+.48*cos(k*pi/24),.5+.48*sin(k*pi/24)) for k in range(48))
        b.islands+=1
    if sock:
        for z in (lip-18,lip-10):
            b.tube(ring(z,.88,.41,65),2.2,Z,3)
        for k in range(40):
            a=k*pi/20
            b.tube([point(a,*r) for r in profile[7:]],.85,X,0,False,5)
        return b
    b.tube(ring(lip-3,.856,.406,65),1.9,Z,3)
    def vamp(t,a):
        idx=int(t)
        return point(a,*profile[idx]).lerp(point(a,*profile[idx+1]),t-idx)
    # Toe seam and two curved quarter panels.
    b.tube([point(a,*profile[3]) for a in [-1.43+i*2.86/40 for i in range(41)]],1,Z,4,False)
    for sign in (-1,1):
        panel=[]
        for k in range(21):
            v=k/20
            a=sign*(1.03+1.87*v)
            strip=[]
            for j in range(9):
                u=j/8
                t=1.4+u*(1.3+3.3*v)
                q=vamp(t,a)
                strip.append(q+V((sign*1.2,1.1*v,0)))
            panel.append(strip)
        # Thin overlay with a closed return surface.
        b.surface([r+[p-X*sign*1.6 for p in reversed(r)] for r in panel],3,False,True)
        b.tube([r[-1] for r in panel],.75,Z,4,False)
    if style=='LOAFER':
        b.surface([[vamp(t,a)+Z*d for t,d in [(4.84,0),(5.24,0),(5.24,3),(4.84,3)]]
                   for a in [-1.32+2.64*j/28 for j in range(29)]],3,False,True)
        b.oval(vamp(5.05,0)+Z*3,X,Y,12,4,1.5,5)
    else:
        # Tongue curves across the instep, underneath the crossed laces.
        end=7.95 if boot else 6.44
        tongue=[]
        for j in range(23):
            t=3.74+(end+.25-3.74)*j/22
            tongue.append([vamp(t,k*.105)+V((0,-d,d)) for d,seq in
                           [(1.2,range(-4,5)),(-.5,range(4,-5,-1))] for k in seq])
        b.surface(tongue,3,False,True)
        if boot:
            b.tube(ring(lip-14,.88,.408,65),3.4,Z,3)

        def eye(i):return 4.08+(end-4.08)*i/(rows-1)
        for i in range(rows):
            for sign in (-1,1):
                q=vamp(eye(i),sign*.53)
                b.oval(q+Z*1.6,X,V((0,.7,.714)),3.3,3.3,.95,5,12)
                if i+1<rows:
                    path=[]
                    for j in range(15):
                        u=j/14
                        t=eye(i+u)
                        q=vamp(t,sign*.53*(1-2*u))
                        path.append(q+V((0,-2,2.4))*(1+(.6 if sign==1 else 0)*sin(pi*u)))
                    b.tube(path,1.55,Z,4,False,6)
    return b


class STITCH_OT_footwear(bpy.types.Operator):
    bl_idname='stitch.footwear'
    bl_label='Create footwear'
    bl_options={'REGISTER','UNDO'}
    style: EnumProperty(name='Style',items=[(k,label,'') for k,label in STYLES])
    foot: EnumProperty(name='Feet',items=[('PAIR','Pair',''),('L','Left',''),('R','Right','')])
    fit_avatar: BoolProperty(name='Fit to avatar',default=True)
    clearance: FloatProperty(name='Clearance (mm)',default=6,min=2,max=25)
    length: FloatProperty(name='Length (mm)',default=270,min=120,max=420)
    width: FloatProperty(name='Width (mm)',default=108,min=55,max=190)
    spacing: FloatProperty(name='Ankle spacing (mm)',default=210,min=0,max=800)
    sole: FloatProperty(name='Sole (mm)',default=23,min=12,max=55)
    cuff: FloatProperty(name='Sock height (mm)',default=235,min=120,max=500)
    rows: IntProperty(name='Lace rows',default=5,min=3,max=9)
    upper: FloatVectorProperty(name='Upper',size=3,subtype='COLOR',default=(.105,.16,.14),min=0,max=1)
    accent: FloatVectorProperty(name='Panels',size=3,subtype='COLOR',default=(.032,.055,.045),min=0,max=1)
    trim: FloatVectorProperty(name='Thread and laces',size=3,subtype='COLOR',default=(.82,.73,.55),min=0,max=1)

    def draw(self,ctx):
        for key in ('style','foot','fit_avatar'):
            self.layout.prop(self,key)
        if self.fit_avatar and ctx.scene.stitch.body:
            self.layout.prop(self,'clearance')
        else:
            self.layout.prop(self,'length')
            self.layout.prop(self,'width')
            if self.foot=='PAIR':self.layout.prop(self,'spacing')
        self.layout.prop(self,'cuff' if self.style=='SOCKS' else 'sole')
        if self.style in ('BOOT','TRAINER'):self.layout.prop(self,'rows')
        for key in ('upper','accent','trim'):self.layout.prop(self,key)

    def execute(self,ctx):
        body=ctx.scene.stitch.body if self.fit_avatar else None
        if body and not body.find_armature():
            self.report({'ERROR'},'Choose a skinned avatar for automatic rigging or clear Avatar for cursor placement')
            return {'CANCELLED'}
        ctx.view_layer.update()
        made=[]
        try:
            for code,side in [('L',1),('R',-1)]:
                if self.foot not in ('PAIR',code):continue
                fit=foot_fit.Fit(body,side,self.style,0 if self.style=='SOCKS' else self.sole,self.clearance) if body else None
                b=last(self.style,side,self.cuff,self.sole,self.rows,fit)
                if fit:
                    b.pts=[fit.local(p) for p in b.pts]
                else:
                    for p in b.pts:
                        p.x*=self.width/108000
                        p.y*=self.length/270000
                        p.z*=.001
                ob=self.build_piece(ctx,b,code,side)
                made.append(ob)
                if body:
                    foot_fit.skin(ctx,ob,body)
        except ValueError as exc:
            for ob in made:bpy.data.objects.remove(ob,do_unlink=True)
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        for ob in made:ob.select_set(True)
        return {'FINISHED'}

    def build_piece(self,ctx,b,code,side):
        ob=b.build(ctx,name=dict(STYLES)[self.style]+' '+code,materials=[
            ('Knit' if self.style=='SOCKS' else 'Leather',self.upper,0,.62),
            ('Outsole',(.021,.018,.016),0,.74),('Midsole',(.64,.565,.43),0,.57),
            ('Quarter',self.accent,0,.55),('Cord',self.trim,0,.65),('Brass',(.67,.32,.073),.87,.27)])
        ob.location=ctx.scene.cursor.location
        if self.foot=='PAIR':ob.location.x+=side*self.spacing*.0005
        ob['foot_side']=code
        return ob


class STITCH_OT_leg_rig(bpy.types.Operator):
    bl_idname='stitch.leg_rig'
    bl_label='Create lower-body rig'
    bl_description='Add a pelvis, legs, feet and skin weights to an unrigged standing avatar'
    bl_options={'REGISTER','UNDO'}

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT' and ctx.scene.stitch.body is not None

    def execute(self,ctx):
        try:
            foot_fit.leg_rig(ctx,ctx.scene.stitch.body)
        except ValueError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_footwear(bpy.types.Panel):
    bl_label='Footwear'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Stitches — Atelier'
    bl_options={'DEFAULT_CLOSED'}
    def draw(self,ctx):
        self.layout.enabled=ctx.mode=='OBJECT'
        self.layout.prop(ctx.scene.stitch,'body')
        if ctx.scene.stitch.body and not ctx.scene.stitch.body.find_armature():
            self.layout.operator('stitch.leg_rig')
            return
        self.layout.label(text='Fit and skin to avatar' if ctx.scene.stitch.body else 'Place cursor at ground level')
        for style,label in STYLES:
            self.layout.operator('stitch.footwear',text=label).style=style
        self.layout.label(text='F9 to adjust size and finish')

classes=(STITCH_OT_leg_rig,STITCH_OT_footwear,STITCH_PT_footwear)
