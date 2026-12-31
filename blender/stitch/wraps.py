# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable, pre-arranged cloth in garment-local metres, facing -Y."""
from math import sin, cos, pi
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty
from mathutils import Vector
from .tools import activate
from . import knot_pins


def spline(points,t):
    u=max(0,min(1,t))*(len(points)-1)
    i=min(int(u),len(points)-2)
    u-=i
    a,b,c,d=(points[max(0,min(len(points)-1,j))] for j in range(i-1,i+3))
    return b+((c-a)+(2*a-5*b+4*c-d+(-a+3*b-3*c+d)*u)*u)*(.5*u)


def frames(path,steps,side):
    """Transport the seam orientation around each bend without a roll flip."""
    axis=Vector((0,0,-1))
    prev=Vector((side,0,0))
    rings=[]
    for j in range(steps+1):
        t=j/steps
        tangent=(spline(path,t+.001)-spline(path,t-.001)).normalized()
        axis=prev.rotation_difference(tangent)@axis
        rings.append((spline(path,t),axis,axis.cross(tangent)*side))
        prev=tangent
    return rings


def finish(ctx,obj,fixed,simulate):
    group=obj.vertex_groups.new(name="Wrap support")
    group.add(fixed,1,'REPLACE')
    if simulate:
        cloth=obj.modifiers.new("Wrap drape",'CLOTH')
        cloth.settings.vertex_group_mass=group.name
        cloth.settings.quality=7
        cloth.collision_settings.use_self_collision=True
        cloth.collision_settings.self_distance_min=.0025
    sub=obj.modifiers.new("Fabric surface",'SUBSURF')
    sub.levels=1
    sub.render_levels=2
    obj.location=ctx.scene.cursor.location
    activate(ctx,obj)


def bight(side,depth,z,scale):
    """Each end doubles back through the opposite loop in an angled plane."""
    # Entries use local X (outward on this side). Each nose passes through
    # the open centre of the opposite U before returning to its own side.
    points=[]
    for x,r in [(.087,.038),(.045,.038),(-.003,.038)]:
        points.append((x,r))
    for k in range(1,7):
        a=k*pi/6
        points.append((-.003-.038*sin(a),.038*cos(a)))
    points.extend([(.045,-.038),(.087,-.038)])
    angle=.20*side
    return [(scale*(x*cos(angle)-.52*r*sin(angle)),
             -depth+side*.85416626*scale*r,
             z+scale*(.52*r*cos(angle)+x*sin(angle)))
            for x,r in points]


def loop_weight(loop,index,u):
    t=max(0,min(1,(u-.16)/.22,(.96-u)/.25))
    if t:loop[index]=t*t*(3-2*t)


def scarf(ctx,opt):
    loops=[{},{}]
    w=opt.width/2
    d=opt.depth/2
    paths=[]
    for side in (-1,1):
        pts=[(0,d,.014),(.7*w,.77*d,.008),(w,0,0),(.92*w,-.75*d,-.018),
             (.86*w,-d-.032,-.06)]
        if opt.knot:
            pts.extend(bight(side,d+.085,-.154,.75))
            x=.093
        else:
            x=.073
        pts.extend([(x,-d-.09,-.235),(x*1.04,-d-.087,-.295),
                    (x*1.10,-d-.080,-.32-opt.length*.55),
                    (x*1.18,-d-.078,-.34-opt.length-.023*side)])
        paths.append([Vector((x*side,y,z)) for x,y,z in pts])
    path=paths[0][:0:-1]+paths[1]
    vertices,faces,uv,fixed,trim=[],[],[],[],[]
    rows,cols=144,16
    for j in range(rows+1):
        t=j/rows
        u=abs(t-.5)*2
        if u<(.81 if opt.knot else .55):fixed.extend(range(j*(cols+1),(j+1)*(cols+1)))
        p=spline(path,t)
        tangent=(spline(path,t+.001)-spline(path,t-.001)).normalized()
        # Blend vertically folded collar into broad hanging ends.
        tilt=max(0,min(1,(u-.20)*6))
        radial=Vector((p.x/w,p.y/d,0)).normalized()
        normal=radial.lerp(Vector((0,-1,0)),tilt)
        axis=tangent.cross(normal).normalized()
        normal=axis.cross(tangent).normalized()
        pinch=max(0,min(1,(u-.19)*13,(.89-u)*12)) if opt.knot else 0
        for i in range(cols+1):
            q=i/cols*2-1
            width=opt.band*.5*(1-pinch)+min(.012,opt.band*.30)*pinch
            ripple=.003*sin(q*8+t*14)+.002*sin(q*14-t*21)
            loop_weight(loops[int(t>=.5)],len(vertices),u)
            vertices.append(p+axis*(q*width)+normal*(ripple+.008*q*q+.005*pinch*(1-q*q)))
            if i and j:
                k=len(vertices)-1
                faces.append((k-cols-2,k-cols-1,k,k-1))
                uv.extend([((i-1)/cols,(j-1)/rows),(i/cols,(j-1)/rows),
                           (i/cols,t),((i-1)/cols,t)])
                trim.append(int(i in (1,cols) or min(j,rows-j+1) in (3,5)))
    mesh=bpy.data.meshes.new("Scarf")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    layer=mesh.uv_layers.new()
    for loop,coord in zip(layer.data,uv):loop.uv=coord
    for name,col in [('Merino',(.32,.045,.035)),('Selvedge',(.88,.53,.18))]:
        m=bpy.data.materials.new(name)
        m.diffuse_color=(*col,1)
        m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=m.diffuse_color
        shader.inputs['Sheen Weight'].default_value=.32
        mesh.materials.append(m)
    for face,slot in zip(mesh.polygons,trim):
        face.material_index=slot
        face.use_smooth=True
    obj=bpy.data.objects.new("Atelier • Scarf",mesh)
    ctx.collection.objects.link(obj)
    finish(ctx,obj,fixed,opt.simulate)
    obj.modifiers.new("Wool thickness",'SOLIDIFY').thickness=.003
    if opt.movable and opt.knot:knot_pins.controls(ctx,obj,loops)
    return obj


def tied(ctx,opt,src):
    if not src or src.type!='MESH' or src.get('cut')!='JACKET' or not src.data.attributes.get('stitch_layout'):
        raise ValueError("Select a sewn Atelier jacket with the original sleeve layout")
    w,d=opt.width/2,opt.depth/2
    paths={}
    steps=len({a.vector.x for a in src.data.attributes['stitch_layout'].data if a.vector.z==3})
    for sign in (-1,1):
        pts=[(w,.01,-.089),(w+.053,-.008,-.078),(w+.033,-.65*d,-.05),
             (.80*w,-d-.01,-.026),(.122,-d-.05,-.024)]
        pts.extend(bight(sign,d+.086,-.048,1.))
        pts.extend([(.123,-d-.094-.025*sign,-.124),
                    (.123,-d-.094,-.166-.45*opt.length),
                    (.138,-d-.106,-.155-opt.length-.023*sign)])
        paths[sign]=frames([Vector((x*sign,y,z)) for x,y,z in pts],steps,sign)
    obj=bpy.data.objects.new("Atelier • Waist tie",src.data.copy())
    ctx.collection.objects.link(obj)
    mesh=obj.data
    if mesh.shape_keys:obj.shape_key_clear()
    loops=[{},{}]
    fixed=[]
    for v,raw in zip(mesh.vertices,mesh.attributes['stitch_layout'].data):
        u,lift,part=raw.vector
        if part in (3,4):
            loop_weight(loops[int(part)-3],v.index,u)
            side=-1 if part==3 else 1
            pinch=max(0,min(1,(u-.12)*11,(.88-u)*15))
            r=(.034-.019*pinch)*(1-.18*max(0,(u-.93)/.07))
            theta=2*pi*lift
            center,across,normal=paths[side][round(u*steps)]
            v.co=center+across*(cos(theta)*r*(1+.1*sin(5*theta+8*u)+.04*cos(57*u+3*theta)))+normal*(sin(theta)*.86*r)
            if u<.83:fixed.append(v.index)
        else:
            drop=max(0,src.get("height",.44)-v.co.z)
            a=u*1.52
            y=(d+.025+.016*sin(15*u+4*drop))*cos(a)
            y+=.012*part+.026*lift*sin(a)**2*part
            v.co=(w*sin(1.24*u)/sin(1.24),y,-drop*.78+.025*cos(a))
            if drop<.145:fixed.append(v.index)
    mesh.update()
    obj['atelier_wrap_source']=src
    finish(ctx,obj,fixed,opt.simulate)
    if opt.movable:knot_pins.controls(ctx,obj,loops)
    return obj


class STITCH_OT_wrap(bpy.types.Operator):
    bl_idname='stitch.wrap'
    bl_label="Arrange wrap"
    bl_options={'REGISTER','UNDO'}
    kind:EnumProperty(items=[('SCARF','Scarf',''),('WAIST','Tie jacket sleeves','')])
    width:FloatProperty(name="Body width",default=.37,min=.10,max=1.4,subtype='DISTANCE')
    depth:FloatProperty(name="Body depth",default=.28,min=.10,max=1.4,subtype='DISTANCE')
    length:FloatProperty(name="Tail length",default=.17,min=.06,max=.65,subtype='DISTANCE')
    band:FloatProperty(name="Scarf width",default=.10,min=.045,max=.28,subtype='DISTANCE')
    knot:BoolProperty(name="Interlocking knot",default=True)
    movable:BoolProperty(name="Knot controls",default=True)
    simulate:BoolProperty(name="Simulate loose ends",default=False)

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT'

    def draw(self,ctx):
        for key in ('width','depth','length'):self.layout.prop(self,key)
        if self.kind=='SCARF':
            self.layout.prop(self,'band')
            self.layout.prop(self,'knot')
        if self.kind=='WAIST' or self.knot:self.layout.prop(self,'movable')
        self.layout.prop(self,'simulate')

    def invoke(self,ctx,event):
        if self.kind=='SCARF':
            self.width=.16
            self.depth=.17
            self.band=.083
            self.length=.09
        return ctx.window_manager.invoke_props_dialog(self)

    def execute(self,ctx):
        try:
            if self.kind=='SCARF':scarf(ctx,self)
            else:tied(ctx,self,ctx.object)
        except ValueError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_wrap(bpy.types.Panel):
    bl_label="Scarves and waist ties"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="Stitches — Atelier"
    def draw(self,ctx):
        self.layout.label(text="Cursor at neck or waist centre")
        self.layout.operator("stitch.wrap",text="Drape scarf").kind='SCARF'
        self.layout.operator("stitch.wrap",text="Tie selected jacket around waist").kind='WAIST'


        knot_pins.draw(self.layout,ctx)


classes=knot_pins.classes+(STITCH_OT_wrap,STITCH_PT_wrap)
