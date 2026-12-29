import sys,bpy,os,math,bmesh
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
def run(action):
    assert bpy.ops.stitch.atelier(action=action)=={'FINISHED'}
for i,(cut,_,_) in enumerate(stitch.CUTS):
    scene=ctx.scene
    s=scene.stitch
    s.style=cut
    s.density=16
    for a in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=a)
    src=ctx.object
    scene.atelier.frames=4
    scene.atelier.pattern=['PLAIN','STRIPE','CHECK','VERTICAL'][i%4]
    run('HANG')
    obj=ctx.object
    assert ctx.scene==scene and ctx.scene.frame_current==1
    assert src.modifiers[0].type=='CLOTH' and not any(m.type=='CLOTH' for m in obj.modifiers)
    assert len(obj.children_recursive)>5
    assert obj.data.attributes.get('atelier_course')
    run('LOAD')
    run('MATERIAL')
    run('UPDATE')
    run('SOURCE')
    assert ctx.object==src
    assert max(obj.dimensions)<3
    print(cut,tuple(round(v,3) for v in obj.dimensions),flush=True)
    obj.hide_set(True)
    obj.hide_render=True
exec(open("blender/tests/test_freeform.py").read().split("stitch.register()")[1].split("bpy.ops.stitch.build(action='GAME')")[0],globals().copy())
run("COPY")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
run("FACES")
bpy.ops.object.mode_set(mode='OBJECT')
assert len(ctx.object.data.materials)==2
run("HANG")
assert len(ctx.object.data.materials)==2
run("STUDIO")
assert ctx.scene.camera
print("Atelier pass",flush=True)

