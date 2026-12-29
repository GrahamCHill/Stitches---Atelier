import bpy,sys,os,math
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch.presentation import box,mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
ctx.preferences.filepaths.save_version=0
s=sc.stitch_trim
def piece(kind,x,z,depth,**values):
    s.kind=kind
    s.stripes=False
    s.count=1
    for key,value in values.items():
        setattr(s,key,value)
    sc.cursor.location=(x,-depth,z)
    bpy.ops.stitch.trim()
    return ctx.object
piece('TIE',-.207,.182,.009,width=82,length=35,bar=True,stripes=True,cloth=(.012,.031,.065))
piece('BOW',-.049,.148,.016,bow=16,cloth=(.197,.016,.039))
piece('RIBBON',-.045,.033,.016,bow=14,tails=18,cloth=(.019,.108,.093))
piece('BOLO',.118,.069,.007,cord=23,cloth=(.06,.022,.012),enamel=(.015,.24,.234))
piece('CUFF',.215,.151,.017,diameter=23,face='SQUARE',enamel=(.012,.026,.052))
piece('CUFF',.215,.099,.017,diameter=23,face='ROUND',metal='SILVER',enamel=(.054,.105,.057))
piece('BUTTON',.216,.03,.001,diameter=23,enamel=(.068,.031,.016),count=4,spacing=41)
piece('SNAP',.257,.03,.001,diameter=20,metal='GOLD',count=4,spacing=41)
piece('BAR',.235,-.153,.002)
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.render.resolution_x=1480
sc.render.resolution_y=1100
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.31,.32,.36,1)
sc.view_settings.look='AgX - Medium High Contrast'
box(ctx,None,'Cloth board',(0,.01,0),(2,.02,2),mat('Warm grey',(.26,.234,.208),.89))
for pos,power,w,h in [((-.37,-.39,.4),7,.33,.48),((.46,-.24,.25),3,.08,.3),((.1,-.12,-.5),1,.25,.07)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    ob=ctx.object
    ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=power
    ob.data.shape='RECTANGLE'
    ob.data.size=w
    ob.data.size_y=h
    ob.data.color=(1,.92,.8)
bpy.ops.object.camera_add(location=(.095,-1,.135))
cam=sc.camera=ctx.object
cam.rotation_euler=(Vector((.003,0,.005))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=.595
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
sc.render.filepath='//Details.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Details.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
