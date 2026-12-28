"""Check random access and nonadjacent garment face crossings after reopening the bake."""
import bpy, json
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
items={o['cut']:o for o in sc.objects if o.get('stitch_fitted')}
assert len(items)==5
for o in items.values():
    mod=next(m for m in o.modifiers if m.type=='CLOTH')
    assert mod.collision_settings.use_self_collision and mod.point_cache.is_baked
results={}
body_checks={}
def world_tree(o,dg):
    ev=o.evaluated_get(dg)
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
for f in [102,17,69,33,94,23,45,54,65,75,79,86]:
    sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    hits={}
    body_checks[f]={}
    shells={name:world_tree(o,dg) for name,o in items.items()}
    body_checks[f]['TEE/CARGO']=len(shells['TEE'].overlap(shells['CARGO']))
    for name,o in items.items():
        body_checks[f][name]=len(shells[name].overlap(world_tree(o.modifiers['Fit | Clearance'].target,dg)))
        ev=o.evaluated_get(dg)
        mesh=ev.data
        # Use a single tree so Blender ignores triangles sharing vertices.
        tree=BVHTree.FromObject(o,dg)
        pairs=tree.overlap(tree)
        hits[name]=len({tuple(sorted((a,b))) for a,b in pairs
                        if a!=b and set(mesh.polygons[a].vertices).isdisjoint(mesh.polygons[b].vertices)})
    print('Self pairs',f,hits,flush=True)
    results[f]=hits
with open('ThreeViews-checks.json','w') as out:json.dump(body_checks,out,indent=2)
with open('ThreeViews-self.json','w') as out:json.dump(results,out,indent=2)
