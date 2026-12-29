from pathlib import Path
base=Path('blender/examples/knit_studio.py').read_text(encoding='utf-8-sig')
exec(base.split('for cut,x')[0])
scene.render.resolution_x=920
scene.render.resolution_y=1120
scene.cycles.samples=12
scene.cursor.location=(0,0,0)
s.style='GOWN'
s.angle=1.17
s.fabric=(.064,.158,.152)
s.hem=16
s.density=48
s.flare=126
s.length=75
s.waist=71
s.folds=1
for action in ('DRAFT','SEW'):
    bpy.ops.stitch.build(action=action)
bpy.ops.stitch.tool(action='FINISH')
dress=ctx.object
dress.modifiers['Drape'].show_render=False
dress.modifiers['Drape'].show_viewport=False
a=scene.stitch_accessory
a.kind='BELT'
a.clearance=1.6
a.width=32
a.sides=12
a.leather=(.064,.022,.011)
bpy.ops.stitch.accessory(action='FIT')
a.path.hide_set(True)
a.kind='CHAIN'
a.width=5
a.size=14
a.drop=17
a.length=66
a.stone=(.27,.08,.025)
scene.cursor.location=(0,0,.461)
bpy.ops.stitch.accessory(action='GUIDE')
guide=ctx.object
half=[(0,-.155,.267),(.052,-.152,.306),(.092,-.135,.362),(.113,-.100,.402),
      (.118,-.049,.434),(.114,.014,.442),(.097,.069,.439),(.055,.096,.437),(0,.105,.437)]
for p,(x,y,z) in zip(guide.data.splines[0].bezier_points,half+[(-x,y,z) for x,y,z in half[-2:0:-1]]):
    p.co=(x,y,z-.461)
bpy.ops.stitch.accessory(action='BUILD')
guide.hide_set(True)
bpy.ops.object.camera_add(location=(1.35,-5,.54))
cam=scene.camera=ctx.object
cam.rotation_euler=(Vector((0,0,-.15))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=1.42
exec('for area in '+base.split('for area in ')[1].replace('Knit.png','Look.png').replace('Knit.blend','Look.blend'))
