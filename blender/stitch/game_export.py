# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake evaluated surfaces into independent engine meshes with optional morph clips."""
from pathlib import Path
import bpy
from . import live, closures, engine_targets
from .game_fit import topology,audit_selection
from .game_bake import STITCH_OT_clearance


def bake(ctx,roots,fmt,folder,animate,stride,physics=False,fbx_options=None):
    sc=ctx.scene
    selected=list(ctx.selected_objects)
    active=ctx.object
    frame=sc.frame_current
    copies={}
    signatures={}
    materials=[]
    sources=list(dict.fromkeys(o for root in roots for o in [root,*root.children_recursive]
                               if o.type=='MESH' and not o.hide_render and o.visible_get()))
    if animate and any(o.get('stitch_render_surface') or o.get('shell') for o in sources):
        raise ValueError('Select the fixed-topology source for animated export')
    if not sources:
        raise ValueError("Select visible mesh garments")
    if not folder or (folder.startswith('//') and not bpy.data.filepath):
        raise ValueError("Save the project or choose an absolute folder")
    dest=Path(bpy.path.abspath(folder))
    dest.mkdir(exist_ok=True,parents=True)
    stem=bpy.path.clean_name(roots[0].name)
    path=dest/(stem+'.'+fmt.lower())
    i=0
    while path.exists() or path.with_suffix('.mtl').exists():
        i+=1
        path=dest/(stem+f'_{i:03d}.'+fmt.lower())
    garments=[o for o in sources if closures.cloth(o)] if physics else []
    if physics and not garments:
        raise ValueError("Include a visible mesh with Cloth or turn off runtime cloth")
    sidecars=[]
    for j,obj in enumerate(garments):
        name=path.stem if len(garments)==1 else f'{path.stem}_{j+1:02d}'
        file=dest/(name+'.stc')
        i=0
        while file.exists() or file.with_suffix('.skin.json').exists():
            i+=1
            file=dest/(name+f'_{i:03d}.stc')
        sidecars.append((obj,file))
    frames=[frame]
    if animate:
        frames=list(range(sc.frame_start,sc.frame_end,stride))+[sc.frame_end]
        if len(frames)>250:
            raise ValueError("Reduce the scene range or increase sample step to at most 250 morph samples")
    try:
        for f in range(frames[0],frames[-1]+1):
            if animate:
                sc.frame_set(f)
            if f not in frames:
                continue
            dg=ctx.evaluated_depsgraph_get()
            for src in sources:
                ev=src.evaluated_get(dg)
                if animate:
                    sig=topology(ev.data)
                    if signatures.setdefault(src,sig)!=sig:
                        raise ValueError(f'{src.name} changes face connectivity at frame {f}')
                if src not in copies:
                    mesh=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
                    ob=bpy.data.objects.new(src.name+' • game',mesh)
                    ctx.collection.objects.link(ob)
                    copies[src]=ob
                    ob.matrix_world=ev.matrix_world.copy()
                    # Fallback colors for procedural fabrics unsupported by interchange formats.
                    for idx,m in enumerate(mesh.materials):
                        if m and 'atelier_settings' in m:
                            simple=bpy.data.materials.new(m.name+' • base')
                            materials.append(simple)
                            simple.diffuse_color=m.diffuse_color
                            simple.roughness=.8
                            simple.use_nodes=True
                            bs=simple.node_tree.nodes.get('Principled BSDF')
                            bs.inputs['Base Color'].default_value=simple.diffuse_color
                            bs.inputs['Roughness'].default_value=simple.roughness
                            mesh.materials[idx]=simple
                    if animate:
                        ob.shape_key_add(name='Basis')
                    continue
                ob=copies[src]
                if len(ev.data.vertices)!=len(ob.data.vertices) or len(ev.data.polygons)!=len(ob.data.polygons):
                    raise ValueError("Changing topology cannot be exported as morph targets")
                transform=ob.matrix_world.inverted_safe()@ev.matrix_world
                coords=[transform@v.co for v in ev.data.vertices]
                if all((co-v.co).length_squared<1e-14 for co,v in zip(coords,ob.data.vertices)):
                    continue
                key=ob.shape_key_add(name=f'Frame {f}',from_mix=False)
                key.data.foreach_set('co',[x for p in coords for x in p])
                idx=frames.index(f)
                for j in range(idx-1,min(idx+2,len(frames))):
                    key.value=float(j==idx)
                    key.keyframe_insert(data_path='value',frame=frames[j])
        for ob in selected:
            ob.select_set(False)
        for ob in copies.values():
            ob.select_set(True)
            keys=ob.data.shape_keys
            if keys and keys.animation_data:
                action=keys.animation_data.action
                for layer in action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for curve in bag.fcurves:
                                for p in curve.keyframe_points:
                                    p.interpolation='LINEAR'
        ctx.view_layer.objects.active=next(iter(copies.values()))
        if animate:
            sc.frame_set(frames[0])
        if fmt=='GLB':
            result=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                    export_animations=animate,export_animation_mode='SCENE',export_morph=animate,
                    export_anim_scene_split_object=False,export_morph_normal=animate,export_extras=False)
        elif fmt=='FBX':
            result=bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,add_leaf_bones=False,
                    use_mesh_modifiers=False,bake_anim=animate,bake_anim_use_all_actions=False,
                    bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.,**(fbx_options or {}))
        else:
            result=bpy.ops.wm.obj_export(filepath=str(path),export_selected_objects=True,export_triangulated_mesh=True)
        if 'FINISHED' not in result or not path.is_file():
            raise ValueError("Blender export failed")
        for obj,file in sidecars:
            live.write(obj,file)
        return path
    finally:
        for ob in copies.values():
            mesh=ob.data
            keys=mesh.shape_keys
            action=keys.animation_data.action if keys and keys.animation_data else None
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.meshes.remove(mesh)
            if action and not action.users:
                bpy.data.actions.remove(action)
        for m in materials:
            if not m.users:
                bpy.data.materials.remove(m)
        for ob in selected:
            ob.select_set(True)
        ctx.view_layer.objects.active=active
        if sc.frame_current!=frame:
            sc.frame_set(frame)


class STITCH_OT_game_export(bpy.types.Operator):
    bl_idname='stitch.engine_export'
    bl_label='Export selected meshes and attached trim'
    def execute(self,ctx):
        s=ctx.scene.stitch
        roots=[o for o in ctx.selected_objects if o.type=='MESH' and not (o.parent and o.parent.select_get() and o.parent.type=='MESH')]
        if not roots:
            self.report({'ERROR'},'Select at least one garment')
            return {'CANCELLED'}
        try:
            for group in ([[o] for o in roots] if s.engine_separate else [roots]):
                if s.engine_format in engine_targets.TARGETS:
                    path=engine_targets.export(ctx,group,s,bake)
                else:
                    path=bake(ctx,group,s.engine_format,s.folder,s.engine_clip and not s.engine_physics and s.engine_format!='OBJ',s.engine_step,s.engine_physics)
                self.report({'INFO'},str(path))
        except (RuntimeError,OSError,ValueError,TypeError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_OT_check_game(bpy.types.Operator):
    bl_idname='stitch.audit_game'
    bl_label='Check selected meshes on every frame'
    bl_description='Include avatar and accessories in selection. Writes triangle pair counts to a Blender text block'
    def execute(self,ctx):
        try:
            name,count=audit_selection(ctx)
        except (ValueError,RuntimeError) as error:
            self.report({'ERROR'},str(error))
            return {'CANCELLED'}
        self.report({'WARNING'} if count else {'INFO'},f'{count} frames with contacts. See {name}')
        return {'FINISHED'}


class STITCH_PT_game_export(bpy.types.Panel):
    bl_label='Game export'
    bl_category = "Stitches — Atelier"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_order=3
    def draw(self,ctx):
        ui=self.layout
        ui.enabled=ctx.mode=='OBJECT'
        s=ctx.scene.stitch
        for k in ('folder','engine_format','engine_separate'):
            ui.prop(s,k)
        preset=s.engine_format in engine_targets.TARGETS
        if preset:
            ui.prop(s,'engine_skin')
            ui.label(text='Weighted source mesh' if s.engine_skin else 'Evaluated visual mesh')
        ui.prop(s,'engine_physics')
        if s.engine_physics:
            ui.label(text='Simulation mesh + skin JSON per cloth')
        if preset and s.engine_skin:
            ui.prop(s,'engine_clip',text='Include joint animation')
            if s.engine_clip:
                ui.prop(s,'engine_step')
        elif not s.engine_physics and s.engine_format!='OBJ':
            ui.prop(s,'engine_clip')
            if s.engine_clip:
                ui.prop(s,'engine_step')
                ui.label(text='Scene range • constant topology')
        ui.operator('stitch.bake_clearance')
        ui.operator('stitch.audit_game')
        ui.operator('stitch.engine_export')
        ui.operator('stitch.export_live')


classes=(STITCH_OT_clearance,STITCH_OT_check_game,STITCH_OT_game_export,STITCH_PT_game_export)
