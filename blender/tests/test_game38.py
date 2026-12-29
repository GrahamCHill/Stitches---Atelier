import bpy,os,sys
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
ctx=bpy.context
ctx.scene.frame_start=17
ctx.scene.frame_end=18
bpy.ops.object.select_all(action='DESELECT')
for o in ctx.scene.objects:
    if o.get('game_track') and o.name.startswith('HOODIE'):o.select_set(True)
before=ctx.scene.frame_current
assert bpy.ops.stitch.audit_game()=={'FINISHED'}
assert ctx.scene.frame_current==before
assert bpy.data.texts.get('Stitches — Atelier triangle contacts.json')
