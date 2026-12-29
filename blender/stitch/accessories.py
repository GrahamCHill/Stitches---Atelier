# SPDX-License-Identifier: GPL-3.0-or-later
"""Accessory paths and swept mesh profiles in meters."""
from math import sin, cos, pi, sqrt, ceil
from bisect import bisect_right
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import interpolate_bezier
from bpy.props import EnumProperty, FloatProperty, BoolProperty, IntProperty

TAU = 2*pi
Z = Vector((0,0,1))
Y = Vector((0,1,0))
STYLES = [('BELT','Belt'),('CHAIN','Necklace'),('BEADS','Beaded necklace'),
          ('BRACELET','Bracelet'),('RING','Ring'),('HOOP','Hoop earring')]
DEFAULTS = {'BELT': (84,35), 'CHAIN': (48,6), 'BEADS': (46,7),
            'BRACELET': (18,7), 'RING': (5.7,3), 'HOOP': (11,2.5)}


def reset(s,ctx):
    s.length,s.width = DEFAULTS[s.kind]


class AccessorySettings(bpy.types.PropertyGroup):
    kind: EnumProperty(name="Accessory",items=[(a,b,"") for a,b in STYLES],update=reset)
    length: FloatProperty(name="Length (cm)",default=84,min=2,max=300)
    width: FloatProperty(name="Width (mm)",default=35,min=.5,max=120)
    ratio: FloatProperty(name="Depth / width",default=.76,min=.25,max=1.5)
    drop: FloatProperty(name="Front drop (cm)",default=11,min=0,max=50)
    metal: EnumProperty(name="Metal",items=[('GOLD','Gold',''),('SILVER','Silver',''),('BLACK','Gunmetal','')])
    leather: bpy.props.FloatVectorProperty(name="Strap",subtype='COLOR',size=3,min=0,max=1,default=(.085,.028,.014))
    stone: bpy.props.FloatVectorProperty(name="Stone",subtype='COLOR',size=3,min=0,max=1,default=(.012,.24,.17))
    buckle: BoolProperty(name="Buckle and keeper",default=True)
    clearance: FloatProperty(name="Clearance (mm)",default=4,min=0,max=60)
    stitches: BoolProperty(name="Edge stitching",default=True)
    jewel: BoolProperty(name="Set stone",default=True)
    size: FloatProperty(name="Stone (mm)",default=13,min=2,max=50)
    tilt: FloatProperty(name="Pendant tilt",subtype='ANGLE',default=0,min=0,max=pi/2)
    sides: IntProperty(name="Wire sides",default=8,min=4,max=24)
    path: bpy.props.PointerProperty(name="Guide",type=bpy.types.Object,
                                   poll=lambda self,o:o.type=='CURVE')


class Route:
    def __init__(self,pts,closed=True):
        self.closed = closed
        self.pts = [pts[0]]
        self.dist = [0.]
        for p in list(pts[1:])+([pts[0]] if closed else []):
            d = (p-self.pts[-1]).length
            if d>1e-7:
                self.pts.append(p)
                self.dist.append(self.dist[-1]+d)
        self.length = self.dist[-1]
        if self.length<.005:
            raise ValueError("Guide is too short")

    def at(self,d):
        d = d%self.length if self.closed else max(0,min(self.length,d))
        i = min(len(self.dist)-2,bisect_right(self.dist,d)-1)
        return self.pts[i].lerp(self.pts[i+1],(d-self.dist[i])/(self.dist[i+1]-self.dist[i]))

    def frame(self,d,axis=Z):
        eps = self.length*.001
        x = (self.at(d+eps)-self.at(d-eps)).normalized()
        out = x.cross(axis)
        if out.length<.0001:
            out = x.cross(Y)
        if out.length<.0001:
            out = x.cross(Vector((1,0,0)))
        out.normalize()
        return self.at(d),x,out,out.cross(x).normalized()


def new_path(ctx,s):
    vertical = s.kind=='HOOP'
    ratio = s.ratio if s.kind in {'BELT','CHAIN','BEADS','BRACELET'} else 1
    drop = s.drop/100 if s.kind in {'CHAIN','BEADS'} else 0
    if 2*drop >= s.length/100:
        raise ValueError("Reduce drop below half the necklace length")
    def sample(a,r):
        if vertical:
            return Vector((r*sin(a),0,r*cos(a)))
        return Vector((r*sin(a),-r*ratio*cos(a),-drop*((1+cos(a))/2)**2))
    low,high=0,s.length/100
    for _ in range(22):
        radius = (low+high)/2
        if Route([sample(TAU*i/128,radius) for i in range(128)]).length < s.length/100:
            low=radius
        else:
            high=radius
    curve = bpy.data.curves.new("Accessory guide",'CURVE')
    curve.dimensions='3D'
    spline=curve.splines.new('BEZIER')
    spline.bezier_points.add(15)
    spline.use_cyclic_u=True
    for i,p in enumerate(spline.bezier_points):
        p.co=sample(TAU*i/16,radius)
        p.handle_left_type=p.handle_right_type='AUTO'
    ob=bpy.data.objects.new(dict(STYLES)[s.kind]+" • path",curve)
    ctx.collection.objects.link(ob)
    ob.location=ctx.scene.cursor.location
    ob.show_in_front=True
    ob.hide_render=True
    s.path=ob
    from .tools import activate
    activate(ctx,ob)
    return ob


def route(ob):
    if not ob or len(ob.data.splines)!=1:
        raise ValueError("Choose a guide with one Bezier or poly spline")
    sp=ob.data.splines[0]
    if sp.type=='BEZIER':
        bp=list(sp.bezier_points)
        pts=[]
        for a,b in zip(bp,bp[1:]+bp[:int(sp.use_cyclic_u)]):
            pts.extend(interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,25)[:-1])
        if not sp.use_cyclic_u and bp:
            pts.append(bp[-1].co)
    elif sp.type=='POLY':
        pts=[p.co.xyz for p in sp.points]
    else:
        raise ValueError("Convert the guide spline to Bezier or Poly")
    if len(pts)<2:
        raise ValueError("Need at least two guide points")
    return Route([ob.matrix_world.to_3x3() @ p for p in pts],sp.use_cyclic_u)


def fit_waist(ctx,s):
    """Trace the garment from inside, ignoring disconnected arms beyond it."""
    from mathutils.bvhtree import BVHTree
    from .tools import activate
    ob=ctx.active_object
    if not ob or ob.type!='MESH':
        raise ValueError("Select a garment and place the cursor inside the waist")
    ctx.view_layer.update()
    ob=ob.evaluated_get(ctx.evaluated_depsgraph_get())
    tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                              [tuple(p.vertices) for p in ob.data.polygons])
    origin=ctx.scene.cursor.location.copy()
    radii=[]
    for i in range(40):
        a=TAU*i/40
        ray=Vector((sin(a),-cos(a),0))
        distances=[tree.ray_cast(origin+Z*(k*s.width/2000),ray,1.5)[3] for k in (-1,0,1)]
        radii.append(max((d for d in distances if d),default=0.))
    if radii.count(0.)>5:
        raise ValueError("Place the cursor inside the selected garment at belt height")
    for i,r in enumerate(radii):
        if not r:
            near=[radii[(i+j)%40] for j in (-3,-2,-1,1,2,3) if radii[(i+j)%40]]
            radii[i]=sum(near)/len(near)
    curve=bpy.data.curves.new("Waist contour",'CURVE')
    curve.dimensions='3D'
    sp=curve.splines.new('BEZIER')
    sp.bezier_points.add(39)
    sp.use_cyclic_u=True
    for i,p in enumerate(sp.bezier_points):
        r=max(radii[i],(radii[i-1]+2*radii[i]+radii[(i+1)%40])/4)
        r+=(s.clearance+.055*s.width)/1000
        a=TAU*i/40
        p.co=(r*sin(a),-r*cos(a),0)
        p.handle_left_type=p.handle_right_type='AUTO'
    guide=bpy.data.objects.new("Fitted waist • path",curve)
    ctx.collection.objects.link(guide)
    guide.location=origin
    guide.hide_render=True
    guide.show_in_front=True
    s.path=guide
    activate(ctx,guide)
    return guide


class Builder:
    def __init__(self,s):
        self.s=s
        self.pts=[]
        self.faces=[]
        self.styles=[]
        self.uv=[]
        self.islands=0

    def surface(self,rings,material,closed=True,caps=False,smooth=True):
        start=len(self.pts)
        n,m=len(rings),len(rings[0])
        for ring in rings:
            self.pts.extend(ring)
        rows=n if closed else n-1
        for i in range(rows):
            for j in range(m):
                self.faces.append([start+(a%n)*m+b%m for a,b in
                                   [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]])
                self.styles.append((material,smooth))
                self.uv.extend([(self.islands,x/rows,y/m) for x,y in
                               [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]])
        self.islands+=1
        if caps and not closed:
            for i in (0,n-1):
                idx=list(range(m))[::1 if i else -1]
                self.faces.append([start+i*m+k for k in idx])
                self.styles.append((material,False))
                self.uv.extend((self.islands,.5+.48*cos(TAU*k/m),.5+.48*sin(TAU*k/m)) for k in idx)
                self.islands+=1

    def tube(self,path,r,normal,mat=1,closed=True,sides=None):
        rings=[]
        sides=sides or self.s.sides
        for i,p in enumerate(path):
            a=path[i-1] if i or closed else p
            b=path[(i+1)%len(path)] if i+1<len(path) or closed else p
            tangent=(b-a).normalized()
            v=tangent.cross(normal).normalized()
            u=v.cross(tangent).normalized()
            rings.append([p+r*(cos(TAU*j/sides)*u+sin(TAU*j/sides)*v) for j in range(sides)])
        self.surface(rings,mat,closed,not closed)

    def oval(self,p,x,z,a,b,r,mat=1,segments=24):
        self.tube([p+x*(a*cos(TAU*i/segments))+z*(b*sin(TAU*i/segments))
                   for i in range(segments)],r,x.cross(z).normalized(),mat)

    def gem(self,p,x,up,out,r):
        self.oval(p,x,up,r,r*1.17,r*.105,segments=40)
        rings=[]
        for depth,scale,phase in [(-.35,.27,0),(-.02,.98,0),(.13,.89,.5),(.32,.59,0)]:
            rings.append([p+out*(depth*r)+scale*r*(x*cos(TAU*(i+phase)/12)+
                          up*1.17*sin(TAU*(i+phase)/12)) for i in range(12)])
        self.surface(rings,2,False,True,False)

    def build(self,ctx,guide=None,*,name=None,materials=None):
        from . import create
        ob=create(ctx,"Stitches — Atelier • "+(name or dict(STYLES)[self.s.kind]),self.pts,self.faces,
                  guide.matrix_world.translation if guide else (0,0,0))
        mesh=ob.data
        metal={'GOLD':(.86,.50,.16),'SILVER':(.78,.82,.89),'BLACK':(.12,.14,.17)}[self.s.metal]
        for name,color,metallic,roughness in materials or [('Leather',self.s.leather,0,.48),('Metal',metal,1,.22),
                ('Jewel',self.s.stone,.38,.15),('Pearl',(.89,.78,.63),.18,.24),
                ('Thread',(.48,.32,.16),0,.65),('Eyelet',(.011,.006,.004),0,.62)]:
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=(*color,1)
            mat.use_nodes=True
            tree=mat.node_tree
            bs=tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value=(*color,1)
            bs.inputs['Metallic'].default_value=metallic
            bs.inputs['Roughness'].default_value=roughness
            if name=='Leather':
                noise=tree.nodes.new('ShaderNodeTexNoise')
                noise.inputs['Scale'].default_value=670
                bump=tree.nodes.new('ShaderNodeBump')
                bump.inputs['Strength'].default_value=.42
                bump.inputs['Distance'].default_value=.00037
                tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
                tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
            mesh.materials.append(mat)
        for face,(mat,smooth) in zip(mesh.polygons,self.styles):
            face.material_index=mat
            face.use_smooth=smooth
        uv=mesh.uv_layers.new()
        size=ceil(sqrt(self.islands))
        for data,(idx,u,v) in zip(uv.data,self.uv):
            data.uv=((idx%size+.03+.94*u)/size,(idx//size+.03+.94*v)/size)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        ob['accessory']=getattr(self.s,'kind','ZIP')
        if guide:
            ob['guide']=guide
            ob['guide_length_cm']=route(guide).length*100
        return ob


def rounded(a,b,r,steps=4):
    return [(sx*(a-r)+r*cos(t),sy*(b-r)+r*sin(t))
            for k,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)])
            for t in [(k+j/steps)*pi/2 for j in range(steps+1)]]


def belt(b,path,w):
    length=path.length
    if length<w*6 or w<.005:
        raise ValueError("Use a belt width of at least 5 mm and length over six widths")
    h=w*.055
    def strap(start,end,offset,tip=False):
        rings=[]
        steps=max(20,ceil((end-start)/.006))
        section=rounded(h,w*.5,h*.45,2)
        for i in range(steps+1):
            d=start+(end-start)*i/steps
            p,_,out,up=path.frame(d)
            taper=1-.65*max(0,1-(end-d)/(.55*w)) if tip else 1
            rings.append([p+out*(offset+a)+up*(z*taper) for a,z in section])
        closed=path.closed and not tip
        b.surface(rings[:-1] if closed else rings,0,closed,not closed)
        if b.s.stitches:
            count=max(4,round((end-start)/.006))
            for i in range(count):
                d=start+(end-start)*(i+.5)/count
                if tip and d>end-.65*w:
                    continue
                p,x,out,up=path.frame(d)
                for side in (-1,1):
                    c=p+out*(offset+h+.00014)+up*(side*w*.406)
                    dx=x*((end-start)*.34/count)
                    b.tube([c-dx,c+dx],min(.00035,w*.012),out,4,False,4)
    strap(0,length,0)
    if not b.s.buckle:
        return
    d=0 if path.closed else w
    strap(d,d+2.65*w,h*2.18,True)
    p,x,out,up=path.frame(d)
    center=p+out*(h*4.8)
    b.tube([center+x*a+up*z for a,z in rounded(.78*w,.61*w,.19*w,6)],.079*w,out)
    b.tube([center-x*.68*w+out*.06*w,center+x*.75*w+out*.06*w],w*.048,out,closed=False)
    b.tube([center-x*.65*w-up*.56*w,center-x*.65*w+up*.56*w],.053*w,out,closed=False)
    p,x,out,up=path.frame(d+w*1.32)
    keep=rounded(h*3.25,w*.58,h*1.22,4)
    b.tube([p+out*(a+h)+up*z for a,z in keep],h,x,0)
    for k in range(4):
        p,x,out,up=path.frame(d-w*(1.22+.48*k) if path.closed else d+w*(3+.48*k))
        p+=out*(h+.00008)
        b.oval(p,x,up,.074*w,.074*w,.013*w,1,16)
        b.tube([p-out*.00012,p+out*.00012],.067*w,up,5,False,16)


def jewelry(b,path,width):
    kind=b.s.kind
    length=path.length
    if length<width*3:
        raise ValueError("Reduce wire or bead width for this guide")
    if kind in {'RING','HOOP'}:
        axis=Y if kind=='HOOP' else Z
        steps=max(48,min(192,round(length/.001)))
        rings=[]
        for i in range(steps+1):
            p,x,out,up=path.frame(i*length/steps,axis)
            section=rounded(.28*width,.5*width,.19*width,3)
            rings.append([p+out*a+up*z for a,z in section])
        b.surface(rings[:-1] if path.closed else rings,1,path.closed,not path.closed)
        if kind=='RING' and b.s.jewel:
            p,x,out,up=path.frame(0)
            b.gem(p+out*width*.51,x,up,out,min(b.s.size/2000,width*1.35))
        return
    beads=kind=='BEADS'
    count=max(4,round(length/(width*(1.035 if beads else 1.08))/2)*2)
    if count>512:
        raise ValueError("Use larger links or a shorter path (512 links maximum)")
    pitch=length/count
    for i in range(count):
        p,x,out,up=path.frame((i+.5)*pitch)
        if beads:
            r=.48*pitch
            rings=[]
            for j in range(9):
                a=(j-4)*pi/9
                rings.append([p+r*(sin(a)*x+cos(a)*(cos(k*TAU/12)*out+sin(k*TAU/12)*up))
                              for k in range(12)])
            b.surface(rings,3 if i%6 else 1,False,True)
        else:
            tilt=.64 if i%2 else -.93
            v=up*cos(tilt)+out*sin(tilt)
            b.oval(p,x,v,.689*pitch,.36*pitch,.111*pitch,segments=16)
    if b.s.jewel and kind!='BRACELET':
        p,x,out,up=path.frame(0)
        a=b.s.tilt
        up,out=up*cos(a)-out*sin(a),out*cos(a)+up*sin(a)
        r=b.s.size/2000
        b.oval(p-up*.5*width,out,up,.62*width,.93*width,.115*width)
        b.gem(p-up*(1.15*width+1.2*r),x,up,out,r)


class STITCH_OT_accessory(bpy.types.Operator):
    bl_idname='stitch.accessory'
    bl_label='Accessory tools'
    bl_options={'REGISTER','UNDO'}
    action: EnumProperty(items=[('FIT','Fit belt',''),('GUIDE','New guide',''),('BUILD','Build on guide',''),
                               ('CREATE','Create accessory',''),('PICK','Use selected curve','')])

    def execute(self,ctx):
        s=ctx.scene.stitch_accessory
        try:
            if self.action=='PICK':
                if not ctx.object or ctx.object.type!='CURVE':
                    raise ValueError("Select a Bezier or Poly curve")
                s.path=ctx.object
                return {'FINISHED'}
            if self.action=='FIT':
                garment=ctx.object
                guide=fit_waist(ctx,s)
            else:
                guide=new_path(ctx,s) if self.action in {'GUIDE','CREATE'} else s.path
            if self.action!='GUIDE':
                ctx.view_layer.update()
                path=route(guide)
                b=Builder(s)
                (belt if s.kind=='BELT' else jewelry)(b,path,s.width/1000)
                result=b.build(ctx,guide)
                if self.action=='FIT' and ctx.scene.stitch_closures.follow:
                    from . import closures
                    if closures.cloth(garment):
                        if closures.bind(ctx,result,garment,True)=='RIGID':
                            self.report({'WARNING'},"Could not bend the belt. Used a rigid cloth anchor")
                self.report({'INFO'},f"{path.length*100:.1f} cm, {len(result.data.vertices):,} vertices")
        except ValueError as error:
            self.report({'ERROR'},str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_accessories(bpy.types.Panel):
    bl_label="Belts & Jewelry"
    bl_category = "Stitches — Atelier"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_order=3
    bl_options={'DEFAULT_CLOSED'}

    def draw(self,ctx):
        s=ctx.scene.stitch_accessory
        ui=self.layout
        ui.enabled=ctx.mode=='OBJECT'
        ui.prop(s,'kind')
        ui.prop(s,'length')
        if s.kind not in {'RING','HOOP'}:
            ui.prop(s,'ratio')
        if s.kind in {'CHAIN','BEADS'}:
            ui.prop(s,'drop')
        ui.prop(s,'width')
        ui.prop(s,'metal')
        if s.kind=='BELT':
            for key in ('leather','buckle','stitches'):
                ui.prop(s,key)
        if s.kind in {'CHAIN','BEADS','RING'}:
            ui.prop(s,'jewel')
            if s.jewel:
                ui.prop(s,'stone')
                ui.prop(s,'size')
                if s.kind!='RING':
                    ui.prop(s,'tilt')
        ui.prop(s,'sides')
        ui.operator("stitch.accessory",text="Create at cursor").action='CREATE'
        if s.kind=='BELT':
            ui.label(text="Place cursor inside waist")
            ui.prop(s,'clearance')
            ui.prop(ctx.scene.stitch_closures,'follow')
            ui.operator("stitch.accessory",text="Fit belt to selected mesh").action='FIT'
        box=ui.box()
        box.label(text="Custom paths")
        row=box.row()
        row.operator("stitch.accessory",text="New guide").action='GUIDE'
        row.operator("stitch.accessory",text="Use selected").action='PICK'
        box.prop(s,'path')
        box.operator("stitch.accessory",text="Build copy on guide").action='BUILD'
