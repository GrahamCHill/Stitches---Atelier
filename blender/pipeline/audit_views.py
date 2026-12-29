"""Play ThreeViews.blend sequentially, check evaluated meshes and freeze the caches."""
import bpy,sys,os,json
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
sc=ctx.scene
items={o['cut']:o for o in sc.objects if o.get('stitch_fitted')}
assert set(items)=={'HOODIE','JACKET','GOWN','TEE','CARGO'}
for obj in items.values():
    mod=stitch.closures.cloth(obj)
    assert mod.collision_settings.use_self_collision
    mod.point_cache.frame_end=sc.frame_end
    mod.point_cache.use_disk_cache=False
def tree(obj):
    ev=obj.evaluated_get(ctx.evaluated_depsgraph_get())
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
results={}
for f in range(1,sc.frame_end+1):
    sc.frame_set(f)
    if f in (17,23,33,45,54,65,69,75,79,86,94,102):
        hits={}
        for cut,o in items.items():
            shell=tree(o)
            body=tree(o.modifiers['Fit | Clearance'].target)
            hits[cut]=len(shell.overlap(body))
        hits['TEE/CARGO']=len(tree(items['TEE']).overlap(tree(items['CARGO'])))
        results[f]=hits
        print('Body overlap pairs',f,hits,flush=True)
with open('ThreeViews-checks.json','w') as out:json.dump(results,out,indent=2)
for obj in items.values():
    cache=stitch.closures.cloth(obj).point_cache
    with ctx.temp_override(active_object=obj,object=obj,point_cache=cache):
        bpy.ops.ptcache.bake_from_cache()
        assert cache.is_baked
sc.frame_set(33)
ctx.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('ThreeViews-baked.blend'),compress=True)
