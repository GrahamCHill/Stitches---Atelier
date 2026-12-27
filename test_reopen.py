import sys,bpy,os,zipfile,tempfile,importlib
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
    with zipfile.ZipFile("stitch_studio-3.1.0.zip") as z:
        z.extractall(Path(folder)/'stitch_studio')
    sys.path.insert(0,folder)
    package=importlib.import_module("stitch_studio")
    package.register()
    for name,num in [('Atelier-Trio',3),('Atelier-Range',10),('Tailoring',8)]:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(name+".blend"))
        ctx=bpy.context
        items=[o for o in ctx.scene.objects if o.get('atelier_hung')]
        assert len(items)==num
        for o in items:
            package.tools.activate(ctx,o)
            bpy.ops.stitch.atelier(action='LOAD')
            bpy.ops.stitch.atelier(action='MATERIAL')
            assert ctx.scene.atelier.pattern==o['atelier_settings']['pattern']
            bpy.ops.stitch.atelier(action='SOURCE')
            assert ctx.object==o['atelier_source'] and ctx.object.visible_get()
            assert not o.visible_get()
        print("Recovered",num,"garments in",name)
    package.unregister()
