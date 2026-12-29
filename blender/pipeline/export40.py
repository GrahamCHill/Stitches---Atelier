import bpy,os,sys,json
ctx=bpy.context
sc=ctx.scene
test='--test' in sys.argv
if test:sc.frame_end=19
folder='frames/exporttest' if test else 'godot/playback/outfits'
os.makedirs(folder,exist_ok=True)
sc.frame_set(17)
for tag in ('HOODIE','JACKET','CARGO','GOWN'):
    bpy.ops.object.select_all(action='DESELECT')
    items=[o for o in sc.objects if o.get('game_track') and (o.name.startswith(tag) or tag=='CARGO' and o.name=='TEE')]
    for o in items:o.select_set(True)
    ctx.view_layer.objects.active=items[0]
    dest=os.path.abspath(folder+'/'+tag)
    print('Export',tag,len(items),flush=True)
    assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=dest+'.glb',export_format='GLB',use_selection=True,
        export_animations=True,export_animation_mode='SCENE',export_morph=True,export_anim_scene_split_object=False,
        export_morph_normal=True,export_extras=False,export_frame_range=True,export_apply=False)
    assert 'FINISHED' in bpy.ops.export_scene.fbx(filepath=dest+'.fbx',use_selection=True,add_leaf_bones=False,
        use_mesh_modifiers=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0.)
    if test:break




