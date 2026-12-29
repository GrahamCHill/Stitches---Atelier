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
s=sc.stitch
a=sc.atelier
items=[]
final=os.environ.get("DETAILS")=="yes"
for i,cut in enumerate(["HOODIE","JACKET","GOWN","DRESS","HIGHLOW","FLUTE","SKIRT","BIAS"]):
    s.style=cut
    s.density=36 if final else 24
    s.length=62
    s.flare=108 if i>=3 else 88
    s.gathers=3.8
    s.sleeve_length=52 if cut=='GOWN' else 0
    s.opening=6.2
    for action in ('DRAFT','SEW'):
        bpy.ops.stitch.build(action=action)
    src=ctx.object
    a.pattern="CHECK" if cut=="SKIRT" else "PLAIN"
    a.base=[(.116,.15,.118),(.035,.053,.09),(.24,.063,.034),(.15,.067,.095),(.041,.108,.124),(.24,.124,.061),(.075,.107,.13),(.174,.161,.11)][i]
    a.thread=tuple(k*1.6 for k in a.base)
    a.accent=(.45,.30,.12)
    a.duty=.07
    a.frames=17
    a.quality=5
    a.label=cut not in {'JACKET','HOODIE','GOWN'}
    a.tab=False
    bpy.ops.stitch.atelier(action='HANG')
    item=ctx.object
    items.append(item)
    pos=(i%4-1.5)*1.02
    hook=next(c for c in item.children if c.name.startswith('Hanger'))
    item.location=(pos,0,.51-hook.location.z-(1.48 if i>=4 else 0))
    src.location=item.location
    src.hide_viewport=True
    ctx.view_layer.update()
    print(cut,item.dimensions[:],flush=True)
    if final and i in [0,1,2]:
        f=sc.stitch_trim
        f.kind=['CORD','BUTTON','CUFF'][i]
        f.diameter=20
        f.count=5
        f.start=22
        f.spacing=89
        f.placement='GARMENT'
        bpy.ops.stitch.trim()
sc.render.engine='CYCLES'
sc.cycles.samples=9 if final else 3
sc.cycles.use_denoising=True
sc.render.resolution_x=2300 if final else 1400
sc.render.resolution_y=1610 if final else 980
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.23,.29,1)
sc.view_settings.look='AgX - Medium High Contrast'
box(ctx,None,'Plaster',(0,.24,0),(12,.02,10),mat('Wall',(.52,.48,.40),.9))
for x in (-2,-.45,1.10):
    for row in range(2):
        bpy.ops.object.light_add(type='AREA',location=(x,-.9,1.25-row*1.54))
        ob=ctx.object
        ob.rotation_euler=Vector((.83,.9,-1.12)).to_track_quat('-Z','Y').to_euler()
        ob.data.energy=54
        ob.data.size=.45
        ob.data.color=(1,.86,.73)
bpy.ops.object.camera_add(location=(.28,-6,-.74))
cam=sc.camera=ctx.object
cam.rotation_euler=Vector((-.28,6,-.06)).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=4.29
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
name='Tailoring' if final else 'Fit-check'
sc.render.filepath=os.path.abspath(name+'.png')
stitch.tools.activate(ctx,items[0])
if final:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)

