# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable hook targets. Hooks feed the moving Cloth pin positions."""
import bpy
from mathutils import Vector
from .tools import activate

TAG='atelier_pin_owner'


def handle(ctx,obj,name,position,parent=None):
    ctrl=bpy.data.objects.new(name,None)
    ctx.collection.objects.link(ctrl)
    ctrl.parent=parent or obj
    ctrl.location=position-(parent.location if parent else Vector())
    ctrl.empty_display_type='CIRCLE' if not parent else 'SPHERE'
    ctrl.empty_display_size=.069 if not parent else .012
    if not parent:ctrl.rotation_euler.x=1.57079632679
    ctrl.show_in_front=True
    ctrl.show_name=True
    ctrl[TAG]=obj
    ctx.view_layer.update()
    return ctrl


def hook(ctx,obj,ctrl,weights):
    group=obj.vertex_groups.new(name=ctrl.name)
    for i,w in weights.items():group.add([i],w,'REPLACE')
    m=obj.modifiers.new(ctrl.name,'HOOK')
    m.object=ctrl
    m.vertex_group=group.name
    m.falloff_type='NONE'
    m.matrix_inverse=ctrl.matrix_world.inverted_safe()@obj.matrix_world
    m.center=obj.matrix_world.inverted_safe()@ctrl.matrix_world.translation
    slot=next((j for j,v in enumerate(obj.modifiers) if v.type in {'CLOTH','SUBSURF','SOLIDIFY'}),None)
    if slot is not None:obj.modifiers.move(obj.modifiers.find(m.name),slot)
    ctrl['rest_location']=list(ctrl.location)
    ctrl['rest_rotation']=list(ctrl.rotation_euler)


def controls(ctx,obj,loops):
    """Two disjoint weighted regions share a centre control."""
    centres=[]
    for weights in loops:
        peak=[obj.data.vertices[i].co for i,w in weights.items() if w>.98]
        centres.append(sum(peak,Vector())/len(peak))
    centre=(centres[0]+centres[1])*.5
    root=handle(ctx,obj,"Knot",centre)
    root['rest_location']=list(root.location)
    root['rest_rotation']=list(root.rotation_euler)
    for side,weights,pos in zip(('Left loop','Right loop'),loops,centres):
        pos=centre+Vector((.041 if side=="Left loop" else -.041,0,.013 if side=="Left loop" else -.013))
        ctrl=handle(ctx,obj,side,pos,root)
        ctrl.location=root.matrix_local.inverted()@pos
        ctx.view_layer.update()
        hook(ctx,obj,ctrl,weights)
    obj['atelier_knot']=root


def add_pin(ctx,obj,ids,rings):
    cloth=next((m for m in obj.modifiers if m.type=='CLOTH'),None)
    if cloth and cloth.point_cache.is_baked:raise ValueError("Free the cloth bake first")
    if 'atelier_free_region' in obj:raise ValueError("Restore full simulation before changing pins")
    if not ids:raise ValueError("Select vertices on one layer")
    pos=sum((obj.data.vertices[i].co for i in ids),Vector())/len(ids)
    ctrl=handle(ctx,obj,"Fabric pin",pos)
    ctrl.empty_display_size=.014
    ctrl.empty_display_type='SPHERE'
    weights=dict.fromkeys(ids,1.)
    # Grow by mesh neighbours, never across adjacent layers in space.
    for j in range(rings):
        border=set()
        for e in obj.data.edges:
            a,b=e.vertices
            if a in weights and b not in weights:border.add(b)
            if b in weights and a not in weights:border.add(a)
        t=(j+1)/(rings+1)
        weights.update(dict.fromkeys(border,1-t*t*(3-2*t)))
    hook(ctx,obj,ctrl,weights)
    if cloth:
        if 'atelier_pin_source' not in obj:
            src=cloth.settings.vertex_group_mass
            group=obj.vertex_groups.new(name='Atelier • Fabric pins')
            if src:
                idx=obj.vertex_groups[src].index
                for v in obj.data.vertices:
                    for g in v.groups:
                        if g.group==idx:
                            group.add([v.index],g.weight,'REPLACE')
                            break
            obj['atelier_pin_source']=src
            cloth.settings.vertex_group_mass=group.name
        obj.vertex_groups[cloth.settings.vertex_group_mass].add(list(ids),1.,'REPLACE')
    ctrl["manual_pin"]=True
    return ctrl


class STITCH_OT_fabric_pin(bpy.types.Operator):
    bl_idname='stitch.fabric_pin'
    bl_label='Add movable fabric pin'
    bl_options={'REGISTER','UNDO'}
    rings:bpy.props.IntProperty(name="Blend rings",default=3,min=0,max=20)

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='EDIT_MESH' and len(ctx.objects_in_mode)==1

    def execute(self,ctx):
        obj=ctx.object
        bpy.ops.object.mode_set(mode='OBJECT')
        try:
            ctrl=add_pin(ctx,obj,[v.index for v in obj.data.vertices if v.select],self.rings)
        except ValueError as err:
            bpy.ops.object.mode_set(mode='EDIT')
            self.report({'ERROR'},str(err))
            return {'CANCELLED'}
        activate(ctx,ctrl)
        return {'FINISHED'}


class STITCH_OT_pin_action(bpy.types.Operator):
    bl_idname='stitch.pin_action'
    bl_label="Fabric pin"
    bl_options={'REGISTER','UNDO'}
    action:bpy.props.EnumProperty(items=[(s,s.title(),'') for s in ('SELECT','RESET','KEY','CLEAR')])
    target:bpy.props.StringProperty()

    def execute(self,ctx):
        ctrl=ctx.object
        obj=ctrl.get(TAG,ctrl)
        if self.action=='SELECT':
            dest=ctx.scene.objects.get(self.target)
            if dest!=obj and (not dest or dest.get(TAG)!=obj):return {'CANCELLED'}
            activate(ctx,dest)
        elif self.action=='CLEAR':
            cloth=next((m for m in obj.modifiers if m.type=='CLOTH'),None)
            if 'atelier_free_region' in obj or (cloth and cloth.point_cache.is_baked):
                self.report({'ERROR'},"Restore full simulation and free the bake first")
                return {'CANCELLED'}
            activate(ctx,obj)
            for m in list(obj.modifiers):
                if m.type=='HOOK' and m.object and m.object.get(TAG)==obj and m.object.get('manual_pin'):
                    group=obj.vertex_groups.get(m.vertex_group)
                    pin=m.object
                    obj.modifiers.remove(m)
                    if group:obj.vertex_groups.remove(group)
                    bpy.data.objects.remove(pin,do_unlink=True)
            if cloth and 'atelier_pin_source' in obj:
                group=obj.vertex_groups.get(cloth.settings.vertex_group_mass)
                cloth.settings.vertex_group_mass=obj.pop('atelier_pin_source')
                if group and group.name.startswith('Atelier • Fabric pins'):obj.vertex_groups.remove(group)
        elif TAG in ctrl:
            if self.action=='KEY':
                for prop in ('location','rotation_euler','scale'):ctrl.keyframe_insert(data_path=prop)
            else:
                ctrl.location=ctrl['rest_location']
                ctrl.rotation_euler=ctrl['rest_rotation']
                ctrl.scale=(1,1,1)
        return {'FINISHED'}


def draw(ui,ctx):
    ui.separator()
    ui.label(text="Movable pins")
    ui.operator("stitch.fabric_pin",text="Pin selected vertices")
    ctrl=ctx.object
    if not ctrl or ctx.mode!='OBJECT':return
    obj=ctrl.get(TAG,ctrl)
    if not obj:return
    def select(target):
        op=ui.operator("stitch.pin_action",text=target.name)
        op.action='SELECT'
        op.target=target.name
    if ctrl!=obj:
        select(obj)
        row=ui.row(align=True)
        row.operator("stitch.pin_action",text="Key pin").action='KEY'
        row.operator("stitch.pin_action",text="Reset pin").action='RESET'
    if obj.get('atelier_knot'):select(obj['atelier_knot'])
    manual=False
    for m in obj.modifiers:
        if m.type=='HOOK' and m.object and m.object.get(TAG)==obj:
            select(m.object)
            manual|=bool(m.object.get('manual_pin'))
    if manual:ui.operator("stitch.pin_action",text="Clear manual pins").action='CLEAR'


classes=(STITCH_OT_fabric_pin,STITCH_OT_pin_action)
