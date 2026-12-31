# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
from bpy.props import BoolProperty,IntProperty,FloatProperty,EnumProperty,StringProperty,FloatVectorProperty
from . import drape, textiles, presentation
from .tools import duplicate,activate


def color(title,value):
    return FloatVectorProperty(name=title,subtype='COLOR',size=3,default=value,min=0,max=1)


class AtelierSettings(bpy.types.PropertyGroup):
    pattern: EnumProperty(name="Pattern",items=[('STRIPE','Breton',''),('PLAIN','Solid',''),
        ('VERTICAL','Vertical stripes',''),('CHECK','Check','')])
    base: color("Cloth",(.012,.029,.058))
    accent: color("Contrast",(.78,.69,.53))
    repeat: FloatProperty(name="Repeat (mm)",default=38.46,min=3,max=300)
    duty: FloatProperty(name="Stripe fraction",default=.27,min=.01,max=.99)
    offset: FloatProperty(name="Shift (mm)",default=0,min=-300,max=300)
    yoke: BoolProperty(name="Solid above height",default=True)
    limit: FloatProperty(name="Height (cm)",default=22,min=-200,max=200)
    rough: FloatProperty(name="Roughness",default=.84,min=.05,max=1)
    grain: FloatProperty(name="Grain scale",default=485,min=15,max=2000)
    texture: FloatProperty(name="Grain strength",default=.85,min=0,max=1)
    stitches: BoolProperty(name="Double stitching",default=True)
    thread: color("Thread",(.079,.106,.128))
    binding: FloatProperty(name="Binding (mm)",default=23,min=2,max=70)
    knit_band: FloatProperty(name="Knit cuffs and jacket hem (mm)",default=48,min=0,max=95)
    pitch: FloatProperty(name="Stitch length (mm)",default=3.17,min=.5,max=12)
    rib: BoolProperty(name="Ribbed top edge",default=True)
    rib_pitch: FloatProperty(name="Rib spacing (mm)",default=1.82,min=.5,max=10)
    stitch_count: EnumProperty(name="Seam rows",items=[('DOUBLE','Double',''),('SINGLE','Single','')])
    thickness: FloatProperty(name="Thickness (mm)",default=1.5,min=0,max=6)
    levels: IntProperty(name="Subdivision",default=2,min=0,max=3)
    relax: IntProperty(name="Smoothing",default=3,min=0,max=12)
    keep_shape: BoolProperty(name="Keep arrangement and pins",default=False)
    volume: FloatProperty(name="Skirt volume",default=1,min=0,max=1.8)
    cinch: FloatProperty(name="Waist shaping",default=.6,min=0,max=1)
    support: FloatProperty(name="Front edge support",default=.84,min=0,max=1)
    arm_relax: FloatProperty(name="Sleeve shaping",default=.78,min=0,max=1)
    hood_roll: FloatProperty(name="Hood roll",default=.75,min=0,max=1)
    preserve: BoolProperty(name="Keep assigned fabrics",default=True)
    quality: IntProperty(name="Solver quality",default=6,min=2,max=18)
    mass: FloatProperty(name="Vertex mass",default=.16,min=.01,max=1)
    bend: FloatProperty(name="Bending stiffness",default=.38,min=.01,max=20)
    frames: IntProperty(name="Drape frames",default=16,min=0,max=150)
    hanger: EnumProperty(name="Support",items=[('AUTO','Automatic',''),('WOOD','Shoulders',''),
        ('CLIP','Clips',''),('NONE','No hardware','')])
    span: FloatProperty(name="Width (cm)",default=38.5,min=10,max=90)
    stamp: StringProperty(name="Stamp",default="S T I T C H")
    wood: color("Wood",(.25,.085,.03))
    metal: color("Metal",(.59,.323,.103))
    peg: BoolProperty(name="Wall peg",default=True)
    hanger_x: FloatProperty(name="Horizontal (mm)",default=0)
    hanger_z: FloatProperty(name="Vertical (mm)",default=0)
    label: BoolProperty(name="Inside label",default=True)
    brand: StringProperty(name="Brand",default="A T E L I E R")
    size_text: StringProperty(name="Size",default="M")
    tape: color("Tape",(.67,.566,.42))
    ink: color("Lettering",(.028,.017,.011))
    label_x: FloatProperty(name="Label X (mm)",default=0)
    label_y: FloatProperty(name="Label Y (mm)",default=0)
    label_z: FloatProperty(name="Label Z (mm)",default=0)
    tab: BoolProperty(name="Side tab",default=True)
    tab_color: color("Tab color",(.39,.028,.009))
    tab_side: EnumProperty(name="Tab side",items=[('LEFT','Left',''),('RIGHT','Right','')])
    tab_z: FloatProperty(name="From hem (mm)",default=45,min=0,max=700)
    wall: color("Wall",(.50,.445,.357))
    light: FloatProperty(name="Light intensity",default=1,min=.05,max=8)
    samples: IntProperty(name="Samples",default=16,min=1,max=512)


def style(obj,s,indices=None,keep=False):
    mesh=obj.data
    textiles.prepare(mesh,obj)
    if not keep:
        material=textiles.cotton(s)
        if indices is None:
            mesh.materials.clear()
        mesh.materials.append(material)
    for f in mesh.polygons:
        if indices is None or f.index in indices:
            if not keep:
                f.material_index=len(mesh.materials)-1
            f.use_smooth=True
    for key in ('Atelier | Relax','Atelier | Surface','Atelier | Thickness'):
        mod=obj.modifiers.get(key)
        if mod:
            obj.modifiers.remove(mod)
    if s.relax:
        mod=obj.modifiers.new('Atelier | Relax','SMOOTH')
        mod.factor=.59
        mod.iterations=s.relax
        from .closures import protect_edges
        protect_edges(obj)
        if obj.modifiers.get('Fit | Clearance'):
            obj.modifiers.move(obj.modifiers.find(mod.name),obj.modifiers.find('Fit | Clearance'))
    # A bound tape needs a constant vertex count in both viewport and render.
    bound=any(c.get('stitch_follow')=='FLEX' for c in obj.children)
    if s.levels and not bound:
        mod=obj.modifiers.new('Atelier | Surface','SUBSURF')
        mod.levels=min(1,s.levels)
        mod.render_levels=s.levels
    if s.thickness and not bound:
        mod=obj.modifiers.new('Atelier | Thickness','SOLIDIFY')
        mod.thickness=s.thickness/1000
        mod.offset=-.6
    settings={}
    for key in AtelierSettings.__annotations__:
        val=getattr(s,key)
        settings[key]=list(val) if hasattr(val,'__len__') and not isinstance(val,str) else val
    obj['atelier_settings']=settings
    if not keep:
        material['atelier_settings']=settings


def copy_finish(ctx,src,s,hung):
    obj=duplicate(ctx,src,"Atelier hung" if hung else "Atelier")
    obj['atelier_source']=src
    obj.show_wire=False
    try:
        if hung:
            obj.modifiers.clear()
            obj.pop('stitched',None)
            obj.pop('panels',None)
            top,lower=drape.settle(ctx,obj,s)
            obj['atelier_hung']=True
            obj['atelier_top']=top
            obj['atelier_lower']=lower
        keep=hung and s.preserve and (src.get('atelier_settings') or len(src.data.materials)>1
                or any(m and m.name not in ('Stitch Indigo','Stitches — Atelier Indigo') for m in src.data.materials))
        for child in src.children:
            if not child.get('stitch_follow'):
                continue
            copy=child.copy()
            copy.data=child.data.copy()
            ctx.collection.objects.link(copy)
            copy.parent=obj
            for mod in copy.modifiers:
                if mod.type=='SURFACE_DEFORM' and mod.target==src:
                    mod.target=obj
        style(obj,s,keep=bool(keep))
        if hung:
            if s.hanger!='NONE':
                presentation.hanger(ctx,obj,s,top,lower)
            presentation.labels(ctx,obj,s,top,lower)
    except Exception:
        for child in list(obj.children_recursive)[::-1]:
            bpy.data.objects.remove(child,do_unlink=True)
        bpy.data.objects.remove(obj,do_unlink=True)
        activate(ctx,src)
        raise
    src.hide_set(True)
    src.hide_render=True
    for child in src.children:
        if child.get('stitch_follow'):
            child.hide_set(True)
            child.hide_render=True
    return obj


def show_source(ctx,obj):
    src=obj.get('atelier_source')
    if not src or src.name not in ctx.view_layer.objects:
        raise ValueError("Original garment is unavailable in this view layer")
    for ob in [obj,*obj.children_recursive]:
        ob.hide_set(True)
        ob.hide_render=True
    src.hide_viewport=False
    src.hide_set(False)
    src.hide_render=False
    for child in src.children:
        if child.get('stitch_follow'):
            child.hide_set(False)
            child.hide_render=False
    activate(ctx,src)


class STITCH_OT_rack(bpy.types.Operator):
    """Draft a garment at the waist cursor and settle a copy on a wooden coat hanger"""
    bl_idname='stitch.rack'
    bl_label='Create on coat hanger'
    bl_options={'REGISTER','UNDO'}
    cut: EnumProperty(items=[('TEE','Shirt',''),('GOWN','Sleeved dress','')])

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT'

    def execute(self,ctx):
        from . import draft,sew
        pattern=ctx.scene.stitch
        s=ctx.scene.atelier
        old=pattern.style,pattern.body,pattern.split,s.hanger,s.keep_shape
        previous=ctx.active_object
        created=[]
        try:
            pattern.style=self.cut
            pattern.body=None
            pattern.split=False
            s.hanger='WOOD'
            s.keep_shape=False
            draft(ctx,pattern)
            created.append(ctx.active_object)
            sew(ctx,created[0])
            source=ctx.active_object
            created.append(source)
            hung=copy_finish(ctx,source,s,True)
            hung.name='Stitches — Atelier | Hanging '+('shirt' if self.cut=='TEE' else 'dress')
            activate(ctx,hung)
        except (RuntimeError,ValueError) as err:
            for ob in reversed(created):
                bpy.data.objects.remove(ob,do_unlink=True)
            if previous:activate(ctx,previous)
            self.report({'ERROR'},str(err))
            return {'CANCELLED'}
        finally:
            pattern.style,pattern.body,pattern.split,s.hanger,s.keep_shape=old
        return {'FINISHED'}


class STITCH_OT_atelier(bpy.types.Operator):
    bl_idname='stitch.atelier'
    bl_label='Atelier'
    bl_options={'REGISTER','UNDO'}
    action: EnumProperty(items=[('COPY','Fabric copy',''),('UPDATE','Apply fabric to mesh',''),
        ('HANG','Simulate hanging copy',''),('STUDIO','Create studio scene',''),
        ('FACES','Apply to selected faces',''),('LOAD','Load garment settings',''),
        ('LABEL','Add labels at current shape',''),('SOURCE','Show editable source',''),
        ('MATERIAL','Load active fabric',''),('EDGE','Support selected edges',''),
        ('RELEASE','Release selected edges','')])

    def execute(self,ctx):
        src=ctx.active_object
        s=ctx.scene.atelier
        if not src or src.type!='MESH' or not src.data.polygons:
            self.report({'ERROR'},"Select a garment mesh with faces")
            return {'CANCELLED'}
        try:
            if self.action in ('EDGE','RELEASE'):
                if ctx.mode!='EDIT_MESH' or len(ctx.objects_in_mode)!=1:
                    raise ValueError("Select the open edges on one garment")
                bpy.ops.object.mode_set(mode='OBJECT')
                try:
                    ids=[v.index for v in src.data.vertices if v.select]
                    if not ids:
                        raise ValueError("Select edge vertices first")
                    group=src.vertex_groups.get("Front support")
                    if self.action=='EDGE':
                        group=group or src.vertex_groups.new(name="Front support")
                        group.add(ids,1.,'REPLACE')
                    elif group:
                        group.remove(ids)
                finally:
                    bpy.ops.object.mode_set(mode='EDIT')
            elif self.action=='FACES':
                if ctx.mode!='EDIT_MESH' or len(ctx.objects_in_mode)!=1:
                    raise ValueError("Edit one garment and select the faces to finish")
                bpy.ops.object.mode_set(mode='OBJECT')
                try:
                    selected={f.index for f in src.data.polygons if f.select}
                    if not selected:
                        raise ValueError("Select faces first")
                    if not src.data.materials:
                        src.data.materials.append(bpy.data.materials.new("Base cloth"))
                    style(src,s,selected)
                finally:
                    bpy.ops.object.mode_set(mode='EDIT')
            elif self.action=='STUDIO':
                presentation.studio(ctx,src,s)
            elif self.action=='UPDATE':
                style(src,s)
            elif self.action=='LABEL':
                top=src.get('atelier_top',src.get('shoulder_height',max(v.co.z for v in src.data.vertices)))
                lower=src.get('cut') in drape.LOWER
                presentation.labels(ctx,src,s,0 if lower else top,lower)
            elif self.action=='SOURCE':
                show_source(ctx,src)
            elif self.action in {'LOAD','MATERIAL'}:
                owner=src if self.action=='LOAD' else src.active_material
                for k,v in owner.get('atelier_settings',{}).items():
                    if k in AtelierSettings.__annotations__:
                        setattr(s,k,v)
            else:
                copy_finish(ctx,src,s,self.action=='HANG')
        except (RuntimeError,ValueError) as err:
            self.report({'ERROR'},str(err))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_atelier(bpy.types.Panel):
    bl_label="Atelier"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category = "Stitches — Atelier"
    bl_order=0

    def draw(self,ctx):
        ui=self.layout
        s=ctx.scene.atelier
        ui.enabled=ctx.mode in {'OBJECT','EDIT_MESH'}
        def button(key,title):
            ui.operator('stitch.atelier',text=title).action=key
        def fields(layout,names):
            for key in names.split():
                layout.prop(s,key)
        if ctx.object and ctx.object.get('atelier_settings'):
            button('LOAD','Load garment settings')
        if ctx.mode=='OBJECT' and ctx.object and ctx.object.get('atelier_source'):
            button('SOURCE','Return to editable source')
        if ctx.object and ctx.object.type=='MESH' and ctx.object.active_material and ctx.object.active_material.get('atelier_settings'):
            button('MATERIAL','Load active material settings')
        fields(ui,'pattern base')
        if s.pattern!='PLAIN':
            fields(ui,'accent repeat duty offset yoke')
            if s.yoke:
                ui.prop(s,'limit')
        head,body=ui.panel('atelier_finish',default_closed=True)
        head.label(text="Fabric and seams")
        if body:
            fields(body,'rough grain texture binding knit_band rib stitches')
            if s.stitches:
                fields(body,'stitch_count thread pitch')
            if s.rib:
                fields(body,'rib_pitch')
            fields(body,'relax levels thickness')
        if ctx.mode=='EDIT_MESH':
            button('FACES','Apply to selected faces')
            ui.prop(s,'support')
            button('EDGE','Support selected front edges')
            button('RELEASE','Release selected front edges')
            return
        if not (ctx.object and ctx.object.get('atelier_hung')):
            button('COPY','Create fabric copy')
        button('UPDATE','Replace fabric on whole mesh')
        head,body=ui.panel('atelier_tags',default_closed=True)
        head.label(text="Labels and side tab")
        if body:
            fields(body,'label')
            if s.label:
                fields(body,'brand size_text tape ink label_x label_y label_z')
            fields(body,'tab')
            if s.tab:
                fields(body,'tab_side tab_color tab_z')
            body.operator('stitch.atelier',text='Add labels to current shape').action='LABEL'
        head,body=ui.panel('atelier_drape',default_closed=True)
        head.label(text="Drape and hardware")
        if body:
            fields(body,'keep_shape preserve quality mass bend volume cinch support arm_relax hood_roll hanger span')
            if s.hanger!='NONE':
                fields(body,'wood metal stamp peg hanger_x hanger_z')
        fields(ui,'frames')
        ui.label(text='New on coat hanger')
        row=ui.row(align=True)
        row.operator('stitch.rack',text='Shirt').cut='TEE'
        row.operator('stitch.rack',text='Sleeved dress').cut='GOWN'
        if not (ctx.object and ctx.object.get('atelier_hung')):
            button('HANG','Simulate hanging copy')
        head,body=ui.panel('atelier_photo',default_closed=True)
        head.label(text="Studio lighting")
        if body:
            fields(body,'wall light samples')
        button('STUDIO','Create studio scene')


classes=(AtelierSettings,STITCH_OT_rack,STITCH_OT_atelier,STITCH_PT_atelier)
