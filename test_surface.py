"""Check the packaged operator round trip on a baked garment."""
import bpy, zipfile, tempfile, sys, importlib
from pathlib import Path
with tempfile.TemporaryDirectory(dir='.') as root:
    with zipfile.ZipFile('stitch_studio-3.7.0.zip') as archive:
        archive.extractall(Path(root)/'stitch_studio')
    sys.path.insert(0,root)
    addon=importlib.import_module('stitch_studio')
    addon.register()
    ctx=bpy.context
    o=next(obj for obj in ctx.scene.objects if obj.get('stitch_fitted') and obj.get('cut')=='TEE')
    ctx.scene.frame_set(23)
    addon.tools.activate(ctx,o)
    ctx.scene.stitch.layer_hem=27
    assert bpy.ops.stitch.render_surface()=={'FINISHED'}
    assert ctx.object.parent==o and o.hide_render
    assert bpy.ops.stitch.check_surface()=={'FINISHED'}
    assert bpy.ops.stitch.restore_source()=={'FINISHED'}
    assert ctx.object==o and not o.hide_render and not o.hide_get()
    assert addon.closures.cloth(o).point_cache.is_baked
    print('Surface operator round trip passed')
