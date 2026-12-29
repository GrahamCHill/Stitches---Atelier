"""Evaluate all frames with the same topology shown in the three-view render."""
import bpy,sys,os,time,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.shell import surface
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
items={o['cut']:o for o in sc.objects if o.get('stitch_fitted')}
assert set(items)=={'CARGO','TEE','HOODIE','JACKET','GOWN'}
for o in items.values():
    mod=next(m for m in o.modifiers if m.type=='CLOTH')
    assert mod.collision_settings.use_self_collision and mod.point_cache.is_baked
shells={o['shell']:o for o in sc.objects if o.get('shell')}
if not shells:shells={name:surface(o) for name,o in items.items()}
assert len(shells)==5
sc.frame_start=17
sc.render.resolution_percentage=100
def measure(name,body):
    dg=ctx.evaluated_depsgraph_get()
    o=shells[name]
    ev=o.evaluated_get(dg)
    m=ev.data
    assert len(m.vertices)>10000
    bv=BVHTree.FromObject(o,dg)
    hits=bv.overlap(bv)
    pairs=sum(a<b and set(m.polygons[a].vertices).isdisjoint(m.polygons[b].vertices) for a,b in hits)
    return bv,[pairs,len(bv.overlap(body)),len(bv.overlap(cargo)) if name=='TEE' else 0]
results={}
for f in range(17,103):
    start=time.time()
    sc.frame_set(f)
    row={}
    for name in sorted(items):
        o=shells[name]
        b=items[name].modifiers['Fit | Clearance'].target.evaluated_get(ctx.evaluated_depsgraph_get())
        M=o.matrix_world.inverted()@b.matrix_world
        body=BVHTree.FromPolygons([M@v.co for v in b.data.vertices],[p.vertices[:] for p in b.data.polygons])
        limit=o.modifiers['Lining cut'].object.modifiers['Margin']
        best=None
        for distance in (.0016,.0025,.001,.0034,.002,.00055,.00285):
            if limit.strength!=distance:limit.strength=distance
            bv,hits=measure(name,body)
            if best is None or sum(hits)<sum(best[1]):best=(distance,hits)
            if not any(hits):break
        if any(hits):
            limit.strength=best[0]
            bv,hits=measure(name,body)
        limit.keyframe_insert('strength',frame=f)
        if name=='CARGO':cargo=bv
        row[name]=hits
    results[f]=row
    print('CHECK',f,round(time.time()-start,1),{k:v for k,v in row.items() if any(v)},flush=True)
    with open('Fit37-checks.json','w') as out:json.dump(results,out)
    sc.render.filepath=os.path.abspath('frames/fit37_%03d.png'%f)
    bpy.ops.render.render(write_still=True)
sc.frame_set(33)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Fit37-review.blend'),compress=True)
