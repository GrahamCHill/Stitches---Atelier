import bpy,sys,os,math
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch import closures as c
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
s=sc.stitch
s.style='JACKET'
s.density=22
s.opening=4
for action in ('DRAFT','SEW'):
    bpy.ops.stitch.build(action=action)
obj=ctx.object
def select(ob):
    stitch.tools.activate(ctx,ob)
def act(key):
    assert bpy.ops.stitch.closure(action=key)=={'FINISHED'}
def positions():
    ctx.view_layer.update()
    dg=ctx.evaluated_depsgraph_get()
    return [v.co.copy() for v in obj.evaluated_get(dg).data.vertices]
def play(count=12):
    for i in range(1,count+1):
        sc.frame_set(i)
    return positions()
def gap(pts,links):
    return sum((pts[i]-pts[j]).length for i,j in links)/len(links)
def report(pts,links):
    print('gap',gap(pts,links),'max',max(v.length for v in pts),flush=True)
    assert max(v.length for v in pts)<2
tr=sc.stitch_trim
tr.kind='BUTTON'
tr.placement='GARMENT'
tr.count=5
tr.spacing=90
tr.start=20
bpy.ops.stitch.trim()
buttons=c.row_items(obj)
links=c.existing(obj,c.BUTTON)
print("buttons",len(buttons),links,flush=True)
assert len(links)==len(buttons)==5
initial=positions()
report(initial,links)
button=buttons[2]
before=button.matrix_world.translation.copy()
pts=play()
report(pts,links)
assert gap(pts,links)<.002
print("button movement",(button.matrix_world.translation-before).length,flush=True)
assert (button.matrix_world.translation-before).length>.002
sc.frame_set(1)
select(button)
act('RELEASE')
assert len(c.existing(obj,c.BUTTON))==4
select(button)
act('FASTEN')
assert len(c.existing(obj,c.BUTTON))==5
select(obj)
act('RELEASE')
assert not c.existing(obj,c.BUTTON)
baseline=play()
report(baseline,links)
assert gap(baseline,links)>.01
sc.frame_set(1)
select(obj)
for percent in (60,100,0):
    sc.stitch_closures.amount=percent
    act('ZIP')
    springs=c.existing(obj,c.ZIP)
    print('zip',percent,len(springs),flush=True)
    assert len(springs)==round(len(c.pairs(obj))*percent/100)
    tape=next(o for o in obj.children if o.get('stitch_follow')=='FLEX')
    a=tape.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices[0].co.copy()
    pts=play()
    report(pts,springs or links)
    if springs:
        assert gap(pts,springs)<.002
    assert (tape.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices[0].co-a).length>.002
    print('tape movement',(tape.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices[0].co-a).length,flush=True)
    sc.frame_set(1)
act('REMOVE')
assert not any(o.get('stitch_zip') for o in obj.children)
print("CLOSURE PASS")
# Mark the same opening manually and test reverse direction with an unrelated seam.
import bmesh
rows=c.pairs(obj)
ids={i for pair in rows for i in pair}
bm=bmesh.new()
bm.from_mesh(obj.data)
unused=[v for v in bm.verts if v.index not in ids]
unrelated=(unused[0].index,unused[-1].index)
bm.edges.new((unused[0],unused[-1]))
bm.to_mesh(obj.data)
bm.free()
obj.data.update()
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(obj.data)
for v in bm.verts:
    v.select=v.index in ids
bmesh.update_edit_mesh(obj.data)
act('MARK')
bpy.ops.object.mode_set(mode='OBJECT')
sc.stitch_closures.reverse=True
sc.stitch_closures.amount=35
act('ZIP')
rev={tuple(sorted(p)) for p in c.existing(obj,c.ZIP)}
assert tuple(sorted(rows[-1])) in rev and tuple(sorted(rows[0])) not in rev
act('REMOVE')
assert any(e.is_loose and set(e.vertices)==set(unrelated) for e in obj.data.edges)
print("CUSTOM OPENING PASS")
