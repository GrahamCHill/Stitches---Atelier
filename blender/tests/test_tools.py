import bpy, os, sys, json, tempfile
from pathlib import Path
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx = bpy.context
s = ctx.scene.stitch
def run(action):
    assert bpy.ops.stitch.tool(action=action)=={'FINISHED'}
def make(cut):
    s.style = cut
    for action in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=action)
    return ctx.object

for chest,waist,hips in [(.22,.18,.17),(.18,.135,.21)]:
    points,faces = [],[]
    import math
    for j,(z,r) in enumerate([(-.3,hips),(-.16,hips),(0,waist),(.25,chest),(.42,chest)]):
        for i in range(32):
            a = i*math.pi/16
            points.append((r*math.cos(a),.13*math.sin(a),z))
            k = j*32+i
            if j:
                l=j*32+(i+1)%32
                faces.append((k-32,l-32,l,k))
    s.body=stitch.create(ctx,"Test torso",points,faces,(0,0,0))
    run('MEASURE')
    print("Measurements",s.chest,s.waist,s.hips)
    assert abs(s.waist-math.pi*100*(waist+.13))<3
    make("TEE")
    assert s.body.modifiers[0].type=='COLLISION'
    s.body=None
first=make("HOODIE")
run("RIG")
assert first.find_armature()
s.body=first
second=make("TEE")
run("RIG")
assert second.find_armature()==first.find_armature()
assert all(abs(sum(g.weight for g in v.groups if g.group!=0)-1)<.001 for v in second.data.vertices)
s.body=None
first.select_set(True)
with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
    s.folder=folder
    run("EXPORT")
    assert len(list(Path(folder).glob('*.blend')))==2
    for file in Path(folder).glob('*.blend'):
        assert json.loads(file.with_suffix('.json').read_text())['pins']
        assert file.with_suffix('.obj').stat().st_size>200
        with bpy.data.libraries.load(str(file)) as (data, target):
            target.scenes = data.scenes
        assert len(target.scenes[0].objects)==1
        assert target.scenes[0].objects[0].modifiers[0].type=='CLOTH'
make("CROP")
bpy.ops.stitch.build(action='GAME')
s.resolution='256'
run("BAKE")
image = bpy.data.images.get(ctx.object.name.split(" | Baked")[0]+" Base Color")
assert image and image.packed_file and max(image.pixels[:][2::4])>.1
run("HANG")
assert ctx.object.children
make("CARGO")
run("FOLD")
assert ctx.object.dimensions.z < .2
o=stitch.create(ctx,'Custom',[(x,0,z) for x in (0,1,2,3) for z in (0,1)],[(0,2,3,1),(4,6,7,5)],(0,0,0))
for v in o.data.vertices:
    v.select = v.index in (2,3,4,5)
for seq in [o.data.edges,o.data.polygons]:
    for el in seq:
        el.select=False
bpy.ops.object.mode_set(mode='EDIT')
run("JOIN")
bpy.ops.object.mode_set(mode='OBJECT')
assert len(o.data.edges)==10 and o.modifiers[0].settings.use_sewing_springs
print("TOOLS PASS")


o=stitch.create(ctx,'Unequal',[(0,0,0),(0,0,1),(1,0,0),(1,0,1),(2,0,0),(2,0,.5),(2,0,1),(3,0,0),(3,0,1)],[(0,2,3,1),(4,7,8,6,5)],(0,0,0))
for v in o.data.vertices:
    v.select = v.index in (2,3,4,5,6)
for seq in [o.data.edges,o.data.polygons]:
    for el in seq:
        el.select=False
bpy.ops.object.mode_set(mode='EDIT')
run("JOIN")
bpy.ops.object.mode_set(mode='OBJECT')
assert len(o.data.vertices)==10 and sum(e.is_loose for e in o.data.edges)==3
print("Unequal boundaries pass")
