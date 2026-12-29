"""Set sensible playback and workspace defaults on the verified render copy."""
import bpy,sys,os,json
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
sc=ctx.scene
ctx.preferences.filepaths.save_version=0
surfaces=[o for o in sc.objects if o.get('shell')]
assert len(surfaces)==5
for o in surfaces:
    o['stitch_render_surface']=True
    o.modifiers['Lining cut'].object['stitch_mask']=True
    assert o.parent.get('stitch_fitted')
    assert stitch.closures.cloth(o.parent).point_cache.is_baked
sc.stitch.layer_hem=27
sc.sync_mode='NONE'
sc.render.filepath='//frames/fit37_'
ctx.view_layer.update()
stitch.tools.activate(ctx,surfaces[0])
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
sc.frame_set(33)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Fit37-playback.blend'),compress=True)

