import bpy,os
sc=bpy.context.scene
garments=[ob for ob in sc.objects if ob.get('stitch_fitted')]
for ob in garments:
    mod=next(m for m in ob.modifiers if m.type=='CLOTH')
    assert mod.collision_settings.use_self_collision
    mod.point_cache.frame_end=sc.frame_end
    mod.point_cache.use_disk_cache=False
for frame in range(1,sc.frame_end+1):
    sc.frame_set(frame)
    if frame%5==0:print('Simulated',frame,flush=True)
for ob in garments:
    cache=next(m for m in ob.modifiers if m.type=='CLOTH').point_cache
    with bpy.context.temp_override(active_object=ob,object=ob,point_cache=cache):
        bpy.ops.ptcache.bake_from_cache()
        assert cache.is_baked
sc.frame_set(17)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Fit37-cache.blend'),compress=True)
