# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional tailoring details, modelled in local front view (-Y)."""
from math import sin,cos,pi,exp
import bpy
from bpy.props import BoolProperty,EnumProperty,IntProperty,FloatProperty
from mathutils import Vector
from .accessories import Builder,rounded
from .atelier import color
from .tools import activate

X=Vector((1,0,0))
Z=Vector((0,0,1))
OUT=Vector((0,-1,0))
V=Vector
TAU=pi*2
KINDS={'BUTTON':'Sewn button','SNAP':'Press stud','CUFF':'Cufflinks','TIE':'Necktie',
       'BOW':'Bow tie','RIBBON':'Ribbon bow','BOLO':'Bolo tie','BAR':'Tie bar','CORD':'Hood cords'}


class TrimSettings(bpy.types.PropertyGroup):
    custom_button: bpy.props.PointerProperty(name='Button mesh',type=bpy.types.Object,
        poll=lambda self,ob:ob.type=='MESH',description='Optional mesh facing local -Y. Copies include evaluated modifiers and materials')
    kind: EnumProperty(name="Piece",items=[(k,v,"") for k,v in KINDS.items()])
    placement: EnumProperty(name="Place",items=[('CURSOR','At cursor',''),('GARMENT','On selected garment','')])
    diameter: FloatProperty(name="Diameter (mm)",default=16,min=4,max=55)
    count: IntProperty(name="Count",default=1,min=1,max=30)
    start: FloatProperty(name="Below shoulder (cm)",default=18,min=-50,max=150)
    align_links: BoolProperty(name="Snap to fastening vertices",default=False,
        description="Align each button centre with its fastening vertex instead of using exact spacing")
    spacing: FloatProperty(name="Spacing (mm)",default=85,min=5,max=240)
    inset: FloatProperty(name="From edge (mm)",default=17,min=3,max=80)
    edge: EnumProperty(name="Row",items=[('AUTO','Automatic','Centre the fastened row in the animated opening'),
        ('LEFT','Left',''),('RIGHT','Right',''),('CENTER','Center','')])
    holes: EnumProperty(name="Holes",items=[('4','Four',''),('2','Two','')])
    length: FloatProperty(name="Tie length (cm)",default=44,min=12,max=80)
    width: FloatProperty(name="Blade (mm)",default=74,min=25,max=115)
    bow: FloatProperty(name="Bow width (cm)",default=12,min=5,max=24)
    tails: FloatProperty(name="Ribbon tails (cm)",default=14,min=4,max=48)
    cord: FloatProperty(name="Cord length (cm)",default=18,min=6,max=42)
    sides: IntProperty(name="Round detail",default=10,min=6,max=24)
    face: EnumProperty(name="Face",items=[('ROUND','Round',''),('SQUARE','Rounded square','')])
    metal: EnumProperty(name="Hardware",items=[('GOLD','Brass',''),('SILVER','Silver',''),('BLACK','Gunmetal','')])
    cloth: color("Fabric",(.16,.013,.026))
    stripes: BoolProperty(name="Diagonal stripe",default=False)
    stripe_color: color("Stripe",(.59,.42,.22))
    repeat: FloatProperty(name="Repeat (mm)",default=30,min=5,max=100)
    enamel: color("Face",(.028,.052,.06))
    yarn: color("Thread",(.68,.54,.32))
    bar: BoolProperty(name="Include tie bar",default=False)
    dx: FloatProperty(name="Horizontal (mm)",default=0,min=-600,max=600)
    dy: FloatProperty(name="Forward (mm)",default=0,min=-500,max=500)
    dz: FloatProperty(name="Raise (mm)",default=0,min=-1000,max=1000)


def disk(b,c,r,depth,m,square=False):
    section=rounded(1,1,.24,5) if square else [(cos(i*TAU/36),sin(i*TAU/36)) for i in range(36)]
    rings=[]
    for t,k in [(0,.92),(.16,1),(.79,1),(1,.92)]:
        rings.append([c+OUT*(depth*t)+r*k*(x*X+z*Z) for x,z in section])
    b.surface(rings,m,False,True)


def button(b,s):
    r=s.diameter/2000
    disk(b,-OUT*.00065,r*.155,.0008,3)
    disk(b,V(),r,.27*r,2)
    b.oval(OUT*.28*r,X,Z,.84*r,.84*r,.081*r,2,32)
    for row in ([-.24,.24] if s.holes=='4' else [0]):
        for side in [-1,1]:
            disk(b,r*(OUT*.269+X*side*.285+Z*row),r*.127,r*.02,4)
        for strand in [-1,1]:
            b.tube([r*(OUT*(.29+.105*sin(pi*i/10))+X*(i/10-.5)*.57+Z*(row+.037*strand)) for i in range(11)],.034*r,Z,3,False,6)


def cuff(b,s):
    r=s.diameter/2000
    square=s.face=='SQUARE'
    disk(b,V(),r,r*.28,1,square)
    disk(b,OUT*r*.26,r*.79,r*.12,2,square)
    b.tube([V((0,.0003,0)),V((0,.014,0))],.0016,X,1,False)
    b.tube([V((-.008,.014,0)),V((.008,.014,0))],.002,Z,1,False)


def necktie(b,s):
    length=s.length/100
    w=s.width/2000
    rings=[]
    # Folded blade with the central dimple immediately below the knot.
    for i in range(41):
        t=i/40
        half=.011+(w-.011)*t**1.19
        ring=[]
        for sign in (-1,1):
            for j in range(17):
                u=(1-j/8)*sign
                dip=.006*exp(-((u/.29)**2+(t/.105)**2))
                z=-.02-length*t+.72*w*abs(u)*t**8
                y=.0016*sign-.004*(1-u*u)+dip-.003*sin(t*pi)
                ring.append(V((half*u,y,z)))
        rings.append(ring)
    b.surface(rings,0,False,True)
    knot=[]
    for z,a,d in [(.012,.017,.006),(.008,.021,.011),(-.002,.020,.012),(-.024,.013,.010),(-.028,.011,.007)]:
        knot.append([V((u*a,-.005+v*d,z+.003*u)) for u,v in rounded(1,1,.6,5)])
    b.surface(knot,0,False,True)
    if s.bar:
        clip(b,V((0,-.011,-.49*length)),w*1.23)


def bow(b,s):
    span=s.bow/200
    for side in [-1,1]:
        rings=[]
        for j in range(19):
            t=j/18
            h=span*(.14+.34*t**.8)
            ring=[]
            for i in range(32):
                a=TAU*i/32
                z=h*cos(a)
                x=side*span*(.07+.93*t-.056*t**6*cos(a)**2)
                y=span*(.105*sin(a)+(.053+.033*(1-t))*cos(2*pi*cos(a))-.04*t)
                ring.append(V((x,y,z+side*t*.038*span)))
            rings.append(ring)
        b.surface(rings,0,False,True)
        if s.kind=='RIBBON':
            rings=[]
            for j in range(25):
                t=j/24
                rings.append([V((side*(span*.65*t+u*.011),.004+.005*sin(t*8)+v*.001,
                                 -t*s.tails*.01*(1+.08*side)+.011*abs(u)*t**8))
                              for u,v in [(1,1),(0,1),(-1,1),(-1,-1),(0,-1),(1,-1)]])
            b.surface(rings,0,False,True)
    b.surface([[span*V((x,-.034+.176*v,.25*u)) for u,v in rounded(1,1,.62,5)]
               for x in [-.157,-.135,0,.135,.157]],0,False,True)


def clip(b,c,width=.047):
    b.surface([[c+V((t*width,.0014*v,.0031*u)) for u,v in rounded(1,1,.45,3)]
               for t in [-.5,.5]],1,False,True)


def cords(b,s):
    bolo=s.kind=='BOLO'
    if bolo:
        disk(b,V(),.018,.005,1)
        disk(b,OUT*.004,.015,.004,2)
    for side in (-1,1):
        p=V((side*(.005 if bolo else .044),0,0))
        if not bolo:
            disk(b,p,.006,.002,1)
            disk(b,p+OUT*.002,.004,.001,4)
        else:
            b.tube([p,V((side*.059,0,.101))],.0022,OUT,0,False)
        path=[]
        for i in range(33):
            t=i/32
            x=side*((.022 if bolo else -.01)*t+.004*sin(t*6))
            path.append(p+V((x,-.003-.005*sin(pi*t),-s.cord*.01*t*(1+.06*side))))
        b.tube(path,.0025,OUT,3 if not bolo else 0,False)
        b.tube([path[-1]+.004*Z,path[-1]-.013*Z],.003,OUT,1,False)


def geometry(s):
    b=Builder(s)
    if s.kind=='BUTTON':
        button(b,s)
    elif s.kind=='SNAP':
        r=s.diameter/2000
        disk(b,V(),r,.32*r,1)
        disk(b,OUT*.31*r,r*.63,.06*r,2)
    elif s.kind=='CUFF':
        cuff(b,s)
    elif s.kind=='TIE':
        necktie(b,s)
    elif s.kind in {'BOW','RIBBON'}:
        bow(b,s)
    elif s.kind=='BAR':
        clip(b,V())
    else:
        cords(b,s)
    return b


def placements(ctx,src,s):
    count=s.count if s.kind in {'BUTTON','SNAP'} else 1
    offset=V((s.dx,-s.dy,s.dz))*.001
    if not src:
        for i in range(2 if s.kind=='CUFF' else count):
            yield ctx.scene.cursor.location+offset+V((.04*i if s.kind=='CUFF' else 0,0,
                  -i*s.spacing/1000 if s.kind!='CUFF' else 0)),OUT,None
        return
    ctx.view_layer.update()
    ev=src.evaluated_get(ctx.evaluated_depsgraph_get())
    verts=ev.data.vertices
    layout=ev.data.attributes.get('stitch_layout')
    def hit(x,z):
        yes,p,n,_=ev.ray_cast((x,-3,z),(0,1,0))
        if yes:
            return p,n if n.y<0 else -n
        return None
    if s.kind=='CUFF':
        if layout is None:
            raise ValueError("Use cursor placement for hand-built sleeves")
        for part in (3,4):
            candidates=[v.co.copy() for v,d in zip(verts,layout.data)
                        if abs(d.vector.z-part)<.2 and .89<d.vector.x<.99]
            if not candidates:
                raise ValueError("No cuff region found. Use cursor placement")
            center=sum(q.z for q in candidates)/len(candidates)
            p=min(candidates,key=lambda p:p.y+.42*abs(p.z-center))
            yield p+offset+OUT*.002,OUT,None
        return
    top=src.get('shoulder_height',max(v.co.z for v in verts))
    split=bool(src.get('stitch_opening') or src.get('split',src.get('cut')=='JACKET'))
    if s.kind in {'BUTTON','SNAP','BAR'}:
        from .closures import pairs, cloth
        sign=-1 if s.edge=='LEFT' else 1
        on_edge=s.edge!='CENTER' and (split or s.edge!='AUTO')
        # Follow the actual placket, even when the opening is off centre or curved.
        paths=None
        if split:
            rows=pairs(src)
            source=verts if len(verts)==len(src.data.vertices) else src.data.vertices
            paths=[[source[j].co.copy() for j in dict.fromkeys(row[k] for row in rows)] for k in (0,1)]
        def crossing(path,z):
            for a,b in zip(path,path[1:]):
                if min(a.z,b.z)<=z<=max(a.z,b.z) and abs(b.z-a.z)>1e-7:
                    return a.lerp(b,(z-a.z)/(b.z-a.z))
            raise ValueError("Button row extends beyond the opening. Adjust height or spacing")
        snap_to_seam=(s.align_links and paths and on_edge and s.kind in {'BUTTON','SNAP'}
                      and ctx.scene.stitch_closures.fasten and cloth(src) is not None)
        radius=s.diameter*.0005 if s.kind!='BAR' else 0
        for i in range(count):
            z=top-s.start/100-i*s.spacing/1000+offset.z
            x=offset.x
            edge=None
            if paths:
                if on_edge:
                    path=paths[int(sign>0)]
                    edge=crossing(path,z)
                    if snap_to_seam:
                        edge=min(path,key=lambda v:abs(v.z-z))
                        z=edge.z
                    x+=edge.x
                else:
                    left,right=[crossing(path,z) for path in paths]
                    edge=right
                    x+=(left.x+right.x)*.5
                    if left.x+.0001<x<right.x-.0001:
                        raise ValueError("The centre is open. Choose Left or Right to seat the row on fabric")
            if on_edge:
                x+=sign*max(s.inset*.001,radius+.0006)
            result=hit(x,z)
            if not result:
                raise ValueError("Row misses the cloth. Adjust row height, side or spacing")
            p,n=result
            if edge is not None and p.y-edge.y>max(.035,abs(x-edge.x)*2):
                raise ValueError("The row hits the lining or back. Adjust the edge or inset")
            # A single face normal flips abruptly across folds and coarse triangles.
            # Fit two tangents through opposite points on the button footprint.
            if radius:
                rim=[hit(x+dx*radius,z+dz*radius) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))]
                if all(q and (q[0]-p).length<radius*2 for q in rim):
                    tangent=(rim[0][0]-rim[1][0]).cross(rim[2][0]-rim[3][0]).normalized()
                    if tangent.dot(n)>.5:n=tangent
            clearance=.00105 if s.kind in {'BUTTON','SNAP'} else .00045
            for j in range(16):
                a=TAU*j/16
                contact=hit(x+radius*cos(a),z+radius*sin(a))
                if contact:
                    delta=contact[0]-p
                    if delta.length<radius*2+.001:
                        clearance=max(clearance,n.dot(delta)+.00025)
            yield p+n*(clearance-offset.y),n,None
        return
    z=top-({'CORD':.087,'BOLO':.17}.get(s.kind,.078))+offset.z
    profile=[]
    for i in range(38):
        h=z+.11-i*.021
        contacts=[hit(offset.x+x,h) for x in (0,-.04,.04,-.068,.068)]
        profile.append(min([p[0].y for p in contacts if p]+[0.0]))
    # Keep a continuous fall across openings instead of dropping onto the back panel.
    profile=[min(profile[max(0,i-1):i+2]) for i in range(len(profile))]
    for _ in range(3):
        profile=[(profile[max(i-1,0)]+2*y+profile[min(i+1,len(profile)-1)])/4 for i,y in enumerate(profile)]
    def depth(dz):
        t=max(0,min(len(profile)-1.01,(.11-dz)/.021))
        k=int(t)
        return profile[k]+(t-k)*(profile[k+1]-profile[k])
    yield V((offset.x,depth(0)-.006+offset.y,z)),OUT,depth


def custom_mesh(ctx,s):
    src=s.custom_button.evaluated_get(ctx.evaluated_depsgraph_get())
    mesh=bpy.data.meshes.new_from_object(src,depsgraph=ctx.evaluated_depsgraph_get())
    if not mesh.polygons:
        bpy.data.meshes.remove(mesh)
        raise ValueError('Choose a button mesh with faces')
    lo,hi=[V([fn(v.co[k] for v in mesh.vertices) for k in range(3)]) for fn in (min,max)]
    center=(lo+hi)*.5
    center.y=hi.y
    factor=.001*s.diameter/max(hi.x-lo.x,hi.z-lo.z,1e-6)
    for v in mesh.vertices:v.co=(v.co-center)*factor
    mesh.update()
    return mesh


class STITCH_OT_restyle(bpy.types.Operator):
    bl_idname='stitch.restyle_buttons'
    bl_label='Update selected buttons'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        s=ctx.scene.stitch_trim
        items=[o for o in ctx.selected_objects if o.get('accessory')=='BUTTON']
        if not items:
            self.report({'ERROR'},'Select the button objects to change')
            return {'CANCELLED'}
        try:
            if s.custom_button:
                data=custom_mesh(ctx,s)
            else:
                temp=geometry(s).build(ctx,name='Button template',materials=[
                    ('Backing',s.cloth,0,.6),('Rim',(.65,.43,.12),.8,.3),
                    ('Enamel',s.enamel,.15,.28),('Cord',s.yarn,0,.71),('Inset',(.006,.004,.003),0,.9)])
                data=temp.data
                bpy.data.objects.remove(temp,do_unlink=True)
        except ValueError as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        for i,ob in enumerate(items):
            ob.data=data.copy() if i else data
            ob.select_set(True)
        ctx.view_layer.objects.active=items[0]
        return {'FINISHED'}


class STITCH_OT_trim(bpy.types.Operator):
    bl_idname='stitch.trim'
    bl_label="Create tailoring details"
    bl_options={'REGISTER','UNDO'}

    def execute(self,ctx):
        from . import closures
        settings=ctx.scene.stitch_closures
        s=ctx.scene.stitch_trim
        src=ctx.object if s.placement=='GARMENT' else None
        if s.placement=='GARMENT' and (not src or src.type!='MESH'):
            self.report({'ERROR'},"Select a garment mesh")
            return {'CANCELLED'}
        try:
            targets=list(placements(ctx,src,s))
            custom=custom_mesh(ctx,s) if s.kind=='BUTTON' and s.custom_button else None
            functional=bool(src and closures.cloth(src) and s.kind in {'BUTTON','SNAP'}
                            and settings.fasten and (src.get('split') or src.get('stitch_opening') or src.get('cut')=='JACKET'))
            if functional:
                side=None if s.edge=='CENTER' else int(s.edge!='LEFT')
                links=closures.button_links(src,[p for p,_,_ in targets],side)
                if len(set(links))!=len(links):
                    raise ValueError("Use wider button spacing or increase panel density")
                closures.springs(ctx,src,closures.BUTTON,closures.existing(src,closures.BUTTON)+links)
        except ValueError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        metal={'GOLD':(.8,.44,.12),'SILVER':(.73,.79,.85),'BLACK':(.11,.13,.15)}[s.metal]
        materials=[('Silk',s.cloth,0,.48),('Hardware',metal,.89,.24),
                   ('Enamel',s.enamel,.15,.28),('Cord',s.yarn,0,.71),('Inset',(.006,.004,.003),0,.9)]
        first=None
        made=[]
        for i,(pos,normal,depth) in enumerate(targets):
            if custom:
                ob=bpy.data.objects.new('Stitches — Atelier • Custom button',custom.copy() if i else custom)
                ob['accessory']='BUTTON'
                ctx.collection.objects.link(ob)
                if not first:first=ob
            elif not first:
                b=geometry(s)
                if depth:
                    for p in b.pts:
                        p.y+=depth(p.z)-depth(0)
                ob=b.build(ctx,name=KINDS[s.kind],materials=materials)
                first=ob
                bs=ob.data.materials[0].node_tree.nodes.get('Principled BSDF')
                bs.inputs['Sheen Weight'].default_value=.32
                tree=ob.data.materials[0].node_tree
                tex=tree.nodes.new('ShaderNodeTexCoord')
                tex.location=(-1100,60)
                noise=tree.nodes.new('ShaderNodeTexNoise')
                noise.location=(-600,-180)
                noise.inputs['Scale'].default_value=1400
                bump=tree.nodes.new('ShaderNodeBump')
                bump.location=(-320,-180)
                bump.inputs['Distance'].default_value=.00028
                bump.inputs['Strength'].default_value=.46
                tree.links.new(tex.outputs['Object'],noise.inputs[0])
                tree.links.new(noise.outputs[0],bump.inputs['Height'])
                tree.links.new(bump.outputs[0],bs.inputs['Normal'])
                if s.stripes:
                    dot=tree.nodes.new('ShaderNodeVectorMath')
                    dot.operation='DOT_PRODUCT'
                    dot.location=(-870,370)
                    dot.inputs[1].default_value=(-640/s.repeat,0,1000/s.repeat)
                    frac=tree.nodes.new('ShaderNodeMath')
                    frac.operation='FRACT'
                    frac.location=(-640,400)
                    ramp=tree.nodes.new('ShaderNodeValToRGB')
                    ramp.location=(-410,460)
                    r=ramp.color_ramp
                    r.interpolation='CONSTANT'
                    r.elements.remove(r.elements[1])
                    for i,(stop,c) in enumerate([(0,s.cloth),(.12,s.stripe_color),(.21,s.cloth),(.275,s.stripe_color),(.302,s.cloth)]):
                        el=r.elements.new(stop) if i else r.elements[0]
                        el.color=(*c,1)
                    tree.links.new(tex.outputs['Object'],dot.inputs[0])
                    tree.links.new(dot.outputs['Value'],frac.inputs[0])
                    tree.links.new(frac.outputs[0],ramp.inputs[0])
                    tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
            else:
                ob=first.copy()
                ob.data=first.data.copy()
                ctx.collection.objects.link(ob)
            ob.parent=src
            ob.location=pos
            ob.rotation_euler=OUT.rotation_difference(normal).to_euler()
            made.append(ob)
            if functional:
                ob['stitch_pair']=list(links[i])
                ob['fastened']=True
                if side is not None:
                    anchor=src.data.vertices[links[i][side]].co
                    ob['stitch_overlap_side']=side
                    ob['stitch_overlap_width']=max(2*abs(pos.x-anchor.x),abs(pos.x-anchor.x)+s.diameter*.0005+.002)
                if s.edge=='AUTO':
                    right=src.data.vertices[links[i][1]].co
                    ob['stitch_placket_inset']=pos.x-right.x
        if src and (functional or (settings.follow and (closures.cloth(src) or src.find_armature() or src.data.shape_keys))):
            for ob in made:
                mode=closures.bind(ctx,ob,src,s.kind in {'TIE','CORD','RIBBON','BOLO'})
                if mode=='RIGID' and s.kind in {'TIE','CORD','RIBBON','BOLO'}:
                    self.report({'WARNING'},"Surface binding unavailable. Used a rigid cloth anchor")
        activate(ctx,first)
        self.report({'INFO'},f"Created {len(targets)} editable piece(s)")
        return {'FINISHED'}


class STITCH_PT_trim(bpy.types.Panel):
    bl_label="Buttons, cuffs & ties"
    bl_category = "Stitches — Atelier"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_order=2

    def draw(self,ctx):
        s=ctx.scene.stitch_trim
        ui=self.layout
        ui.enabled=ctx.mode=='OBJECT'
        def fields(keys):
            for k in keys.split():
                ui.prop(s,k)
        fields('kind placement')
        if s.placement=='GARMENT':
            ui.prop(ctx.scene.stitch_closures,'follow')
            if s.kind in {'BUTTON','SNAP'}:
                ui.prop(ctx.scene.stitch_closures,'fasten')
                if ctx.scene.stitch_closures.fasten:ui.prop(s,'align_links')
        if s.kind in {'BUTTON','SNAP','CUFF'}:
            fields('diameter enamel')
        if s.kind=='BUTTON':
            fields('custom_button')
            if not s.custom_button:fields('holes yarn')
            ui.operator('stitch.restyle_buttons')
        if s.kind in {'BUTTON','SNAP'}:
            fields('count spacing')
        if s.kind=='CUFF':
            fields('face')
        if s.kind in {'TIE','BOW','RIBBON','BOLO'}:
            fields('cloth stripes')
            if s.stripes:
                fields('stripe_color repeat')
        if s.kind=='TIE':
            fields('length width bar')
        if s.kind in {'BOW','RIBBON'}:
            fields('bow')
        if s.kind=='RIBBON':
            fields('tails')
        if s.kind in {'BOLO','CORD'}:
            fields('cord')
            fields('yarn' if s.kind=='CORD' else 'enamel')
        if s.kind in {'SNAP','CUFF','CORD','BOLO','BAR'} or (s.kind=='TIE' and s.bar):
            fields('metal')
        if s.placement=='GARMENT' and s.kind in {'BUTTON','SNAP','BAR'}:
            fields('start edge inset')
        head,body=ui.panel('stitch_trim_position',default_closed=True)
        head.label(text="Offsets and resolution")
        if body:
            for k in ('dx','dy','dz','sides'):
                body.prop(s,k)
        ui.operator('stitch.trim',text="Add "+KINDS[s.kind].lower())


classes=(TrimSettings,STITCH_OT_trim,STITCH_OT_restyle,STITCH_PT_trim)

