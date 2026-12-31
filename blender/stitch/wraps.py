# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable, pre-arranged cloth in garment-local metres, facing -Y."""
from math import sin, cos, pi
import bpy
from bpy.props import BoolProperty, IntProperty, FloatProperty
from mathutils import Vector
from .tools import activate
from . import fabric_pins, ribbons


def spline(points,t):
    u=max(0,min(1,t))*(len(points)-1)
    i=min(int(u),len(points)-2)
    u-=i
    a,b,c,d=(points[max(0,min(len(points)-1,j))] for j in range(i-1,i+3))
    return b+((c-a)+(2*a-5*b+4*c-d+(-a+3*b-3*c+d)*u)*u)*(.5*u)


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


def scarf(ctx,opt):
    w=opt.width/2
    d=opt.depth/2
    # A continuous helical collar with two free, uncrossed tails.
    turns=opt.loops
    span=turns*2*pi-1.6
    segments=40*turns
    collar=[]
    for i in range(segments+1):
        a=.8+span*i/segments
        z=.012+(.5-i/segments)*span/(2*pi)*.048-.038*max(0,cos(a))**2
        collar.append(Vector((-w*sin(a),-d*cos(a),z)))
    path=collar
    for side in (-1,1):
        end=path[0 if side<0 else -1]
        x=max(.073,w*.9,opt.band*.56)
        tail=[Vector((side*x,-d-.035,end.z-.025)),
              Vector((side*x,-d-.078,-.15)),
              Vector((side*x,-d-.09,-.235)),
              Vector((side*1.04*x,-d-.087,-.295)),
              Vector((side*1.10*x,-d-.080,-.32-opt.length*.55)),
              Vector((side*1.18*x,-d-.078,-.34-opt.length-.023*side))]
        path=tail[::-1]+path if side<0 else path+tail
    # Round each collar-to-tail bend before constructing the width frame.
    original=path[:]
    for joint in (6,len(path)-7):
        for i in range(joint-2,joint+3):
            path[i]=(original[i-1]+2*original[i]+original[i+1])*.25
    vertices,faces,uv,fixed,trim=[],[],[],[],[]
    rows,cols=segments*2+96,16
    for j in range(rows+1):
        # Sample the tails more densely than the neck.
        k=min(j,rows-j)
        if k<48:
            t=k/8/(segments+12)
            if j>rows/2:t=1-t
        else:t=(6+(j-48)/2)/(segments+12)
        if k>=32:fixed.extend(range(j*(cols+1),(j+1)*(cols+1)))
        p=spline(path,t)
        tangent=(spline(path,t+.001)-spline(path,t-.001)).normalized()
        # Blend vertically folded collar into broad hanging ends.
        tilt=max(0,min(1,(48-k)/14))
        radial=Vector((p.x/w,p.y/d,0)).normalized()
        normal=radial.lerp(Vector((0,-1,0)),tilt)
        axis=tangent.cross(normal).normalized()
        normal=axis.cross(tangent).normalized()
        width=min(.018,opt.band*.5)*(1-tilt)+opt.band*.5*tilt
        for i in range(cols+1):
            q=i/cols*2-1
            ripple=.003*sin(q*8+t*14)+.002*sin(q*14-t*21)
            vertices.append(p+axis*(q*width)+normal*(ripple+.008*q*q))
            if i and j:
                k=len(vertices)-1
                faces.append((k-cols-2,k-cols-1,k,k-1))
                uv.extend([((i-1)/cols,(j-1)/rows),(i/cols,(j-1)/rows),
                           (i/cols,j/rows),((i-1)/cols,j/rows)])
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
    return obj


class STITCH_OT_wrap(bpy.types.Operator):
    bl_idname='stitch.wrap'
    bl_label="Drape scarf"
    bl_options={'REGISTER','UNDO'}
    loops:IntProperty(name="Neck loops",default=1,min=1,max=4)
    width:FloatProperty(name="Neck width",default=.16,min=.10,max=1.4,subtype='DISTANCE')
    depth:FloatProperty(name="Neck depth",default=.17,min=.10,max=1.4,subtype='DISTANCE')
    length:FloatProperty(name="Tail extension",default=.09,min=.06,max=.65,subtype='DISTANCE')
    band:FloatProperty(name="Scarf width",default=.083,min=.045,max=.28,subtype='DISTANCE')
    simulate:BoolProperty(name="Simulate loose ends",default=False)

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT'

    def invoke(self,ctx,event):
        return ctx.window_manager.invoke_props_dialog(self)

    def execute(self,ctx):
        scarf(ctx,self)
        return {'FINISHED'}


class STITCH_PT_wrap(bpy.types.Panel):
    bl_label="Scarves, bows and pins"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="Stitches — Atelier"

    def draw(self,ctx):
        self.layout.label(text="Place the 3D cursor first")
        self.layout.operator("stitch.wrap")
        row=self.layout.row(align=True)
        row.operator('stitch.ribbon',text='Bow').kind='BOW'
        row.operator('stitch.ribbon',text='Ribbon').kind='RIBBON'
        fabric_pins.draw(self.layout,ctx)


classes=fabric_pins.classes+(ribbons.STITCH_OT_ribbon,STITCH_OT_wrap,STITCH_PT_wrap)
