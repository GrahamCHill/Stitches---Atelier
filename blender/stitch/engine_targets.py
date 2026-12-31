# SPDX-License-Identifier: GPL-3.0-or-later
"""Self-contained FBX delivery folders for Unity and Unreal."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy

from . import closures, live


TARGETS = {'UNITY': 'Unity', 'UNREAL': 'Unreal'}


def fbx_options(target):
    # Let the importer convert FBX unit metadata for Unity. For Unreal apply
    # Blender units on export and preserve the scene's vertical Z axis.
    return dict(
        axis_forward='-Z' if target == 'UNITY' else '-Y',
        axis_up='Y' if target == 'UNITY' else 'Z',
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS' if target == 'UNITY' else 'FBX_SCALE_NONE',
        mesh_smooth_type='FACE',
        path_mode='COPY', embed_textures=True,
    )


def skinned_fbx(ctx, path, meshes, rig, target, animation, stride):
    selected, active = list(ctx.selected_objects), ctx.object
    try:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in [rig, *meshes]:
            obj.select_set(True)
            if not obj.select_get():
                raise ValueError('Cannot select ' + obj.name)
        ctx.view_layer.objects.active = rig
        result = bpy.ops.export_scene.fbx(
            filepath=str(path), use_selection=True, object_types={'ARMATURE','MESH'},
            use_mesh_modifiers=False, add_leaf_bones=False, bake_anim=animation,
            bake_anim_step=float(stride), bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False, bake_anim_simplify_factor=0.,
            **fbx_options(target))
        if 'FINISHED' not in result or not path.is_file():
            raise ValueError('FBX export failed')
    finally:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in selected:
            obj.select_set(True)
        ctx.view_layer.objects.active = active


def export(ctx, roots, settings, bake):
    target = settings.engine_format
    folder = settings.folder
    if not folder or (folder.startswith('//') and not bpy.data.filepath):
        raise ValueError('Choose an absolute output folder or save the project')
    base = Path(bpy.path.abspath(folder)) / TARGETS[target]
    name = bpy.path.clean_name(roots[0].name)
    meshes = list(dict.fromkeys(obj for root in roots for obj in [root, *root.children_recursive]
                                if obj.type == 'MESH' and obj.visible_get() and not obj.hide_render))
    if not meshes:
        raise ValueError('Select visible garments')
    rig = None
    if settings.engine_skin:
        rigs = {obj.find_armature() for obj in meshes if obj.find_armature()}
        if len(rigs) != 1 or any(not obj.find_armature() for obj in roots):
            raise ValueError('Select garments bound to one armature, or disable Keep armature')
        rig = rigs.pop()
        if not rig.visible_get():
            raise ValueError('Unhide the garment armature')
        for obj in roots:
            groups = {g.index for g in obj.vertex_groups if g.name in rig.data.bones}
            if not any(g.group in groups and g.weight > 0 for v in obj.data.vertices for g in v.groups):
                raise ValueError('Missing bone weights on ' + obj.name)
    cloth = [o for o in meshes if closures.cloth(o)] if settings.engine_physics else []
    if settings.engine_physics and not cloth:
        raise ValueError('Select a garment with Cloth or disable runtime cloth')
    animation = settings.engine_clip and (settings.engine_skin or not settings.engine_physics)
    base.mkdir(exist_ok=True, parents=True)
    dest = base / name
    serial = 0
    while dest.exists():
        serial += 1
        dest = base / f'{name}_{serial:03d}'
    with TemporaryDirectory(dir=base) as tmp:
        package = Path(tmp) / 'package'
        if target == 'UNITY':
            models = package / 'Assets' / 'StitchesAtelier' / dest.name
            data = package / 'Assets' / 'StreamingAssets' / 'StitchesAtelier' / dest.name
            notes = ('Merge Assets into the Unity project. Enable Convert Units in the Model importer. '
                     'For skinned FBX choose a matching avatar or Generic rig. Enable Import BlendShapes for morphs.')
        else:
            models = package / 'Import'
            data = package / 'Content' / 'StitchesAtelier' / dest.name
            notes = ('Import the FBX from Import into the Content Browser. Enable Convert Scene and Convert Scene Unit. '
                     'Choose Skeletal Mesh for skinned FBX. Enable Import Morph Targets for blend shapes.')
        models.mkdir(parents=True)
        if rig:
            path = models / (name + '.fbx')
            skinned_fbx(ctx,path,meshes,rig,target,animation,settings.engine_step)
        else:
            path = bake(ctx,roots,'FBX',str(models),animation,settings.engine_step,
                        fbx_options=fbx_options(target))
        manifest = dict(engine=TARGETS[target], model=path.relative_to(package).as_posix(),
                        armature=rig.name if rig else None,
                        animation=('skeleton' if rig else 'morph') if animation else None,
                        meshes=[o.name for o in meshes],
                        unskinned=[o.name for o in meshes if rig and o.find_armature()!=rig],
                        simulation=[])
        if cloth:
            data.mkdir(parents=True)
            for j,obj in enumerate(cloth,1):
                file = data / (f'{j:02d}_'+bpy.path.clean_name(obj.name)+'.stc')
                live.write(obj,file)
                manifest['simulation'].append(dict(garment=obj.name,
                    mesh=file.relative_to(package).as_posix(),
                    binding=file.with_suffix('.skin.json').relative_to(package).as_posix()))
            notes += ('\nThe STC files use the Atelier runtime. Importing the FBX alone does not set up '
                      'engine cloth. See the native runtime kit for the matching adapter.')
            if target=='UNREAL':
                notes += ' Stage the Content sidecars as loose files for the C++ file loader.'
        if manifest['unskinned']:
            notes += '\nUnweighted trim needs separate attachment. See the unskinned list in atelier.json.'
        (package/'atelier.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
        (package/'IMPORT.txt').write_text(notes+'\n',encoding='utf8')
        package.rename(dest)
    return dest
