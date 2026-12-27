import sys,bpy,os,zipfile,tempfile,importlib
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
    with zipfile.ZipFile("stitch_studio-3.2.0.zip") as z:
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
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Closures.blend'))
    ctx=bpy.context
    sc=ctx.scene
    jacket=next(o for o in sc.objects if 'stitch_zipped' in o)
    buttons=[o for o in sc.objects if o.get('fastened')]
    assert len(buttons)==6
    before=buttons[-1].matrix_world.translation.copy()
    tape=next(o for o in jacket.children if o.get('stitch_follow')=='FLEX')
    def point(ob):
        return ob.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices[0].co.copy()
    start=point(tape)
    for i in range(1,13):
        sc.frame_set(i)
    assert (buttons[-1].matrix_world.translation-before).length>.001
    assert (point(tape)-start).length>.001
    # Check the rendered side of the modifier stack, including Atelier smoothing.
    from mathutils import Vector
    dg=ctx.evaluated_depsgraph_get()
    vs=jacket.evaluated_get(dg).data.vertices
    links=package.closures.existing(jacket,package.closures.ZIP)
    gap=max((vs[i].co-vs[j].co).length for i,j in links)
    assert gap<.001,gap
    right=next(o for o in jacket.children if o.get('stitch_zip') and 'right' in o.name)
    teeth=[f for f in right.data.polygons if f.material_index==1 and len(f.vertices)==12]
    verts=right.evaluated_get(dg).data.vertices
    def tip(face):
        return sum((verts[i].co for i in face.vertices),Vector())/12
    # Closed rows are built as alternating pairs with two end caps per tooth.
    top=max(vs[i].co.z for i,j in links)
    overlaps=[tip(b).x-tip(a).x for a,b in zip(teeth[::4],teeth[2::4])
              if tip(b).z<top-.01]
    print('Finished gap and minimum tooth overlap in mm',gap*1000,min(overlaps)*1000)
    assert len(overlaps)>60 and min(overlaps)>0
    sc.frame_set(1)
    package.tools.activate(ctx,jacket)
    sc.atelier.frames=3
    bpy.ops.stitch.atelier(action='HANG')
    copied=next(o for o in ctx.object.children if o.get('stitch_follow')=='FLEX')
    assert any(m.type=='SURFACE_DEFORM' and m.target==ctx.object and m.is_bound for m in copied.modifiers)
    assert not tape.visible_get() and copied.visible_get()
    bpy.ops.stitch.atelier(action='SOURCE')
    assert tape.visible_get() and not copied.visible_get()
    print('Reopened live closures and copied attachments')
    package.unregister()
