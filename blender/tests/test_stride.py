"""Check fitted garments and rebinding a zipped jacket in the saved motion study."""
import bpy,sys,os
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
sc=ctx.scene
sc.frame_set(1)
cuts={o['cut']:o for o in sc.objects if o.get('stitch_fitted')}
for cut in ('HOODIE','CARGO','JACKET','GOWN','TEE'):
    o=cuts[cut]
    assert o.find_armature() and stitch.closures.cloth(o)
    assert o.vertex_groups.get('Fold relief')
    if cut in ('HOODIE','CARGO','JACKET'):
        assert any(child.get('accessory')=='POCKET' for child in o.children)
jacket=cuts['JACKET']
stitch.tools.activate(ctx,jacket)
def points():
    ctx.view_layer.update()
    dg=ctx.evaluated_depsgraph_get()
    result=[]
    for child in jacket.children:
        if child.get('stitch_zip') or child.get('stitch_follow')!='FLEX':continue
        follow = child.modifiers.get('Stitches — Atelier | Follow cloth') or child.modifiers.get('Stitch | Follow cloth')
        assert follow and follow.is_bound
        result.extend(v.co.copy() for v in child.evaluated_get(dg).data.vertices)
    return result
initial=points()
assert len(initial)>200
for value in (25,90):
    sc.stitch_closures.amount=value
    bpy.ops.stitch.closure(action='ZIP')
    current=points()
    assert len(current)==len(initial)
    error=max((a-b).length for a,b in zip(initial,current))
    print('Detail displacement at rest',error)
    assert error<.001
print('Stride checks passed')
