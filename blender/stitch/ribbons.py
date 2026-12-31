# SPDX-License-Identifier: GPL-3.0-or-later
"""Folded bow loops, a centre band and independently editable ribbon tails."""
from math import sin, cos, pi
import bpy
from mathutils import Vector
from .tools import activate


def strip(ctx,name,rows,cols,point,col):
    vertices=[point(j/rows,2*i/cols-1) for j in range(rows+1) for i in range(cols+1)]
    faces=[]
    for j in range(rows):
        for i in range(cols):
            k=j*(cols+1)+i
            faces.append((k,k+1,k+cols+2,k+cols+1))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        j,i=divmod(loop.vertex_index,cols+1)
        uv.data[loop.index].uv=(i/cols,j/rows)
    for label,color in [('Satin',col),('Edge',(.88,.49,.13))]:
        m=bpy.data.materials.new(label)
        m.diffuse_color=(*color,1)
        m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=m.diffuse_color
        shader.inputs['Sheen Weight'].default_value=.38
        mesh.materials.append(m)
    for f in mesh.polygons:
        f.use_smooth=True
        f.material_index=int(f.index%cols in (0,cols-1))
    obj=bpy.data.objects.new(name,mesh)
    ctx.collection.objects.link(obj)
    obj.location=ctx.scene.cursor.location
    obj.modifiers.new('Smooth folds','SUBSURF').render_levels=1
    obj.modifiers.new('Woven edge','SOLIDIFY').thickness=.001
    activate(ctx,obj)
    return obj


def make(ctx,opt):
    bow=opt.kind=='BOW'
    w=opt.band
    length=opt.length
    root=None
    if bow:
        root=bpy.data.objects.new('Atelier • Bow',None)
        root.empty_display_size=w
        root.location=ctx.scene.cursor.location
        ctx.collection.objects.link(root)
    materials=[]
    def panel(name,fn,rows=48):
        obj=strip(ctx,name,rows,16,fn,opt.colour[:])
        if materials:
            for i,m in enumerate(materials):
                temp=obj.data.materials[i]
                obj.data.materials[i]=m
                if not temp.users:bpy.data.materials.remove(temp)
        else:materials.extend(obj.data.materials)
        if root:
            obj.parent=root
            obj.location=(0,0,0)
        if not opt.trim:
            for face in obj.data.polygons:face.material_index=0
        return obj

    for side in ((-1,1) if bow else (0,)):
        if bow:
            def loop(t,q):
                a=t*pi
                flare=sin(a)
                x=side*(.12*w+opt.span*.5*flare)
                y=w*(-.35*sin(2*a)+.056*sin(7*q+2*t)+.024*q*q)
                z=w*(.19*flare+q*(.16+.42*flare)+.032*cos(6*q))
                return Vector((x,y,z))
            panel('Bow • Loop',loop)

        def tail(t,q):
            notch=(1-abs(q))*w*.44*t**14 if opt.notch else 0
            half=w*(.14+.36*min(1,t*4)) if bow else .5*w
            x=side*(w*.17+length*t*opt.spread)+q*half
            y=w*(.08*sin(q*5+t*7)+.14*sin(7*t+side)+(.4 if bow else 0))
            z=-length*t+notch+side*q*half*opt.spread
            return Vector((x,y,z))
        obj=panel('Bow • Tail' if bow else 'Atelier • Ribbon',tail)
        if opt.simulate:
            group=obj.vertex_groups.new(name='Ribbon seam')
            group.add(list(range(34)),1,'REPLACE')
            cloth=obj.modifiers.new('Ribbon drape','CLOTH')
            cloth.settings.vertex_group_mass=group.name
            cloth.settings.quality=7
            cloth.collision_settings.use_self_collision=True
            cloth.collision_settings.self_distance_min=.001
            obj.modifiers.move(len(obj.modifiers)-1,0)

    if bow:
        def band(t,q):
            a=2*pi*t
            r=.38+.032*cos(q*4)
            return Vector((q*w*.32,w*(.1+1.25*r*cos(a)),w*r*sin(a)))
        panel('Bow • Keeper',band,32)
        activate(ctx,root)


class STITCH_OT_ribbon(bpy.types.Operator):
    bl_idname='stitch.ribbon'
    bl_label='Bow or ribbon'
    bl_options={'REGISTER','UNDO'}
    kind:bpy.props.EnumProperty(items=[('BOW','Bow',''),('RIBBON','Ribbon','')])
    colour:bpy.props.FloatVectorProperty(name='Satin',subtype='COLOR',default=(.32,.018,.045),min=0,max=1)
    span:bpy.props.FloatProperty(name='Loop span',default=.165,min=.04,max=1,subtype='DISTANCE')
    band:bpy.props.FloatProperty(name='Ribbon width',default=.052,min=.008,max=.20,subtype='DISTANCE')
    length:bpy.props.FloatProperty(name='Tail length',default=.19,min=.03,max=1.25,subtype='DISTANCE')
    spread:bpy.props.FloatProperty(name='Tail spread',default=.37,min=0,max=1)
    trim:bpy.props.BoolProperty(name='Contrast edging',default=True)
    notch:bpy.props.BoolProperty(name='V-cut ends',default=True)
    simulate:bpy.props.BoolProperty(name='Simulate tails',default=False)

    @classmethod
    def poll(cls,ctx):return ctx.mode=='OBJECT'

    def invoke(self,ctx,event):return ctx.window_manager.invoke_props_dialog(self)

    def draw(self,ctx):
        if self.kind=='BOW':
            self.layout.prop(self,'span')
            self.layout.prop(self,'spread')
        for name in ('colour','band','length','trim','notch','simulate'):self.layout.prop(self,name)

    def execute(self,ctx):
        make(ctx,self)
        return {'FINISHED'}
