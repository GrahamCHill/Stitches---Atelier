"""Run in background Blender from the repository with the built extension present."""
import os,sys,zipfile,tempfile,bpy,importlib
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as root:
    with zipfile.ZipFile('stitch_studio-3.5.0.zip') as ext:ext.extractall(Path(root)/'stitch_studio')
    sys.path.insert(0,root)
    addon=importlib.import_module('stitch_studio')
    addon.register()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('AutoFit.blend'))
    ctx=bpy.context
    sc=ctx.scene
    items=[o for o in sc.objects if o.get('stitch_fitted')]
    assert len(items)==4 and all(o.find_armature() for o in items)
    jacket=next(o for o in items if o.get('stitch_motion')=='BUTTON')
    buttons=addon.closures.row_items(jacket)
    assert len(buttons)==6
    b=buttons[0]
    assert b.get('stitch_channel') and b.parent_type=='VERTEX_3'
    link=(tuple(b.parent_vertices),b['stitch_channel'],tuple(b['stitch_pair']))
    addon.tools.activate(ctx,b)
    template=sc.stitch_trim.custom_button
    sc.stitch_trim.custom_button=None
    sc.stitch_trim.diameter=14
    sc.stitch_trim.holes='2'
    bpy.ops.stitch.restyle_buttons()
    count=len(b.data.vertices)
    sc.stitch_trim.custom_button=template
    bpy.ops.stitch.restyle_buttons()
    assert count!=len(b.data.vertices)
    assert (tuple(b.parent_vertices),b['stitch_channel'],tuple(b['stitch_pair']))==link
    addon.tools.activate(ctx,jacket)
    sc.stitch.folder=root
    assert bpy.ops.stitch.export_live()=={'FINISHED'}
    path=next(Path(root).glob('*.stc'))
    assert path.read_text().splitlines()[0].endswith(' 6')
    assert path.with_suffix('.skin.json').exists()
    body=jacket.modifiers['Fit | Clearance'].target
    sc.stitch.body=body
    sc.stitch.style='TOP'
    sc.stitch.fit_passes=0
    before=sc.cursor.location.copy()
    assert bpy.ops.stitch.fit_avatar()=={'FINISHED'}
    assert ctx.object.get('stitch_fitted') and sc.cursor.location==before
    addon.unregister()
    print('Packaged avatar fit, armatures, custom buttons and runtime export passed')
