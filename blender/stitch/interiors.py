# SPDX-License-Identifier: GPL-3.0-or-later
"""Room textiles use the same material coordinates as live garment drafts."""
from math import sin,cos,pi,ceil
import bpy
from bpy.props import FloatProperty,IntProperty,EnumProperty,FloatVectorProperty
from .live_cut import bind


def draft(ctx,opt):
    from . import create
    pillow=opt.kind=='CUSHION'
    curtain=opt.kind=='CURTAIN'
    w,h=opt.width,opt.height
    cols=max(12,ceil(w/opt.spacing),opt.folds*8 if curtain else 0)
    rows=max(10,ceil(h/opt.spacing))
    if cols*rows>70000:
        raise ValueError('Increase the particle spacing for this size')
    flat,faces,points,joined,ids,pins=[],[],[],[],[],[]
    stride=cols+1
    size=stride*(rows+1)
    # Arc length gives the unpleated pattern its actual fabric width.
    line=[(w*(i/cols-.5),opt.depth*.5*cos(2*pi*i*opt.folds/cols)) for i in range(cols+1)]
    arc=[0.]
    for (x,y),(a,b) in zip(line,line[1:]):
        arc.append(arc[-1]+((a-x)**2+(b-y)**2)**.5)
    hooks={round(k*cols/opt.folds) for k in range(opt.folds+1)}
    for side in range(2 if pillow else 1):
        for j in range(rows+1):
            for i in range(cols+1):
                u,v=i/cols,j/rows
                k=len(flat)
                if pillow:
                    flat.append(((u-.5)*w+(side-.5)*(w+.085),0,h*(v-.5)))
                    edge=i in (0,cols) or j in (0,rows)
                    puff=max(0,sin(pi*u)*sin(pi*v))**.52
                    a=w*(u-.5)*(.935+.065*sin(pi*v))
                    b=h*(v-.5)*(.935+.065*sin(pi*u))
                    point=(a,b,(1-2*side)*opt.depth*.5*puff if not edge else 0.)
                elif curtain:
                    flat.append((arc[i]-arc[-1]*.5,0,h*(v-1)))
                    x,y=line[i]
                    point=(x,y*(1+.13*(1-v)),h*(v-1)-.012*(1-v)*sin(2*pi*u*opt.folds))
                    if j==rows and i in hooks:pins.append(k)
                else:
                    flat.append((w*(u-.5),0,h*(v-.5)))
                    point=(w*(u-.5),h*(v-.5),.002*sin(4*pi*u)*sin(pi*v))
                if side and edge:
                    ids.append(ids[k-size])
                else:
                    ids.append(len(points))
                    points.append(point)
                if i and j:
                    f=(k-stride-1,k-stride,k,k-1)
                    faces.append(f[::-1] if side else f)
                    joined.append(tuple(ids[t] for t in (f[::-1] if side else f)))
    name=opt.kind.title()
    origin=ctx.scene.cursor.location
    src=create(ctx,name+' • flat',flat,faces,origin)
    src.location.x-=max(x for x,_,z in flat)+w*.5+.28
    src['pattern_count']=len(flat)
    src['atelier_map']=ids
    src['atelier_binding']=True
    src.show_wire=True
    src.data.attributes.new('panel_rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for p in flat for c in p])
    for j,title in enumerate(('Top','Underside') if pillow else ('Drape',)):
        src.vertex_groups.new(name=title).add(list(range(j*size,(j+1)*size)),1.,'REPLACE')
    obj=create(ctx,'Atelier • '+name,points,joined,origin)
    obj['cut']=opt.kind
    obj['stitched']=True
    mat=bpy.data.materials.new(name+' • Linen')
    mat.diffuse_color=(*opt.color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=mat.diffuse_color
    shader.inputs['Sheen Weight'].default_value=.35
    shader.inputs['Roughness'].default_value=.78
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    grain=nodes.new('ShaderNodeTexNoise')
    grain.location=(-580,-120)
    grain.inputs['Scale'].default_value=730
    grain.inputs['Detail'].default_value=2
    bump=nodes.new('ShaderNodeBump')
    bump.location=(-330,-140)
    bump.inputs['Distance'].default_value=.0006
    bump.inputs['Strength'].default_value=.38
    links.new(grain.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    obj.data.materials.append(mat)
    for attr in ('stitch_layout','stitch_grain'):
        obj.data.attributes.new(attr,'FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for p in points for c in p])
    mod=obj.modifiers.new('Drape','CLOTH')
    mod.settings.quality=8
    mod.collision_settings.use_self_collision=True
    mod.collision_settings.self_distance_min=.003
    if pillow:
        mod.settings.use_pressure=True
        mod.settings.uniform_pressure_force=opt.pressure
        mod.settings.effector_weights.gravity=0.
    elif curtain:
        obj.vertex_groups.new(name='Rod').add(pins,1.,'REPLACE')
        mod.settings.vertex_group_mass='Rod'
    obj.modifiers.new('Fabric finish','SUBSURF').levels=1
    if not pillow:
        obj.modifiers.new('Linen thickness','SOLIDIFY').thickness=.0015
    bind(ctx,src,obj)


class STITCH_OT_interiors(bpy.types.Operator):
    bl_idname='stitch.interior'
    bl_label='Room textile'
    bl_options={'REGISTER','UNDO'}
    kind:EnumProperty(items=[('CURTAIN','Curtain',''),('CUSHION','Cushion',''),('THROW','Throw','')])
    width:FloatProperty(name="Width",default=1.6,min=.12,max=10,subtype='DISTANCE')
    height:FloatProperty(name="Length",default=2.2,min=.12,max=10,subtype='DISTANCE')
    depth:FloatProperty(name="Depth",default=.12,min=.01,max=.8,subtype='DISTANCE')
    spacing:FloatProperty(name="Spacing",default=.04,min=.008,max=.15,subtype='DISTANCE')
    folds:IntProperty(name="Pleats",default=9,min=1,max=40)
    pressure:FloatProperty(name="Pressure",default=2,min=0,max=50)
    color:FloatVectorProperty(name='Linen',subtype='COLOR',default=(.13,.32,.31),min=0,max=1)

    def invoke(self,ctx,event):
        if self.kind=='CUSHION':
            self.width,self.height,self.depth,self.spacing=.62,.46,.17,.022
        return ctx.window_manager.invoke_props_dialog(self)

    def draw(self,ctx):
        fields=['width','height','spacing','color']
        if self.kind!='THROW':fields+=['depth','folds' if self.kind=='CURTAIN' else 'pressure']
        for key in fields:
            self.layout.prop(self,key)

    def execute(self,ctx):
        try:draft(ctx,self)
        except ValueError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}
