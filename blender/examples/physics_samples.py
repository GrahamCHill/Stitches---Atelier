import bpy, os, sys, tempfile, zipfile, json
from pathlib import Path
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch
objs=[]
for cut,_,_ in stitch.CUTS:
    s.style=cut
    bpy.ops.stitch.build(action="DRAFT")
    bpy.ops.stitch.build(action="SEW")
    objs.append(ctx.object)
for obj in objs:
    obj.select_set(True)
with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
    s.folder=folder
    bpy.ops.stitch.tool(action='EXPORT')
    files=list(Path(folder).glob('*.blend'))
    assert len(files)==len(objs)
    for file in files:
        with bpy.data.libraries.load(str(file)) as (data,target):
            target.scenes=data.scenes
        scene=target.scenes[0]
        assert len(scene.objects)==1
        obj=scene.objects[0]
        assert obj.modifiers[0].type=='CLOTH'
        assert obj.vertex_groups.get(obj.modifiers[0].settings.vertex_group_mass)
        assert len(json.loads(file.with_suffix(".json").read_text())["pins"])>1
        print(file.stem,len(obj.data.vertices))
    with zipfile.ZipFile('Stitch-Physics-2.zip','w',zipfile.ZIP_DEFLATED) as out:
        for file in Path(folder).iterdir():
            out.write(file,file.name)
