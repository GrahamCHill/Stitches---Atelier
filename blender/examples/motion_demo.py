import bpy,sys,os,math
sys.path.insert(0, os.path.abspath("blender"))
from mathutils import Vector
import stitch
from stitch import closures as c,atelier
from stitch.presentation import mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc=ctx.scene
sc.frame_end=85
sc.render.fps=15
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=1200
sc.render.resolution_y=720
sc.render.resolution_percentage=100
sh=sc.display.shading
sh.light='STUDIO'
sh.color_type='MATERIAL'
sh.show_cavity=True
sh.cavity_type='WORLD'
sh.show_specular_highlight=False
sc.display.render_aa='8'
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.035,.046,.063)
sc.view_settings.view_transform='Standard'
verts=[]
faces=[]
for line in open('blender/assets/mannequin.obj'):
    if line.startswith('v '):
        x,y,z=map(float,line.split()[1:4])
        u=max(0,min(1,(abs(x)-1.65)/1.45)) if y>0 else 0
        side=1 if x>0 else -1
        verts.append((x*.094+side*u*.018,(.35-z)*.084+u*max(0,abs(x)-3)*.067,(y-1.23)*.096-u*.018))
    if line.startswith('g helper'): break
    if line.startswith('f '):faces.append([int(a.split('/')[0])-1 for a in line.split()[1:]])
items=[]
for i in range(2):
    x=(i-.5)*1.06
    body=stitch.create(ctx,'A-pose • MakeHuman',verts[:max(map(max,faces))+1],faces,(x,0,0))
    body.data.materials.append(mat('Graphite mannequin',(.225,.242,.27)))
    for face in body.data.polygons:face.use_smooth=True
    s=sc.stitch
    s.style='JACKET'
    s.body=body
    s.opening=7
    s.angle=.88
    s.sleeve_length=18
    s.density=22
    s.height=46
    s.ease=4
    for act in ('DRAFT','SEW'): bpy.ops.stitch.build(action=act)
    o=ctx.object
    o.location=(x,0,0)
    for v,layout in zip(o.data.vertices,o.data.attributes['stitch_layout'].data):
        u,lift,part=layout.vector
        if part==-1:
            v.co.y-=.026*(1-abs(u))**3
        if part==0 and lift>.99:
            v.co.z+=.01
    o.data.update()
    items.append(o)
    m=c.cloth(o)
    m.settings.quality=5
    m.settings.bending_stiffness=2
    m.collision_settings.use_self_collision=False
    body.collision.thickness_outer=.003
    a=sc.atelier
    a.levels=a.thickness=0
    a.relax=1
    a.base=(.026,.195,.178) if not i else (.435,.142,.072)
    atelier.style(o,a)
    ctx.view_layer.update()
    if i:
        f=sc.stitch_trim
        f.kind='BUTTON'
        f.placement='GARMENT'
        f.count=6
        f.spacing=98
        f.start=14
        f.diameter=29
        f.inset=13
        bpy.ops.stitch.trim()
        stitch.tools.activate(ctx,o)
    bpy.ops.stitch.motion(mode='BUTTON' if i else 'ZIP')
    for j,name in enumerate(o['stitch_channels']):
        times=[(1,0),(10,0),(39,100),(49,100),(78,0)] if not i else [(1,0),(10+(5-j)*5,0),(14+(5-j)*5,100),(49+j*5,100),(53+j*5,0)]
        for frame,value in times:
            o[name]=float(value)
            o.keyframe_insert(data_path=f'["{name}"]',frame=frame,group='Closures')
bpy.ops.object.camera_add(location=(0,-6,.24))
cam=sc.camera=ctx.object
cam.rotation_euler=(math.pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=2.12
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
stitch.tools.activate(ctx,items[0])
sc.frame_set(1)
sc.render.filepath='//frames/look'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Motion.blend'))
for f in range(1,86):
    sc.frame_set(f)
    if f in (8,26,44,81):
        for o in items:
            v=o.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices
            rows=c.pairs(o) if o==items[0] else [b['stitch_pair'] for b in c.row_items(o)]
            print(f,o.name,round(o[o['stitch_channels'][0]],1),[round(1000*(v[p].co-v[q].co).length) for p,q in rows],flush=True)
            gaps=[(v[p].co-v[q].co).length for p,q in rows]
            if f==44: assert max(gaps)<.001
            if f in (8,81): assert min(gaps)>.06
            if f==26: assert min(gaps)<.001 and max(gaps)>.06
    sc.render.filepath=os.path.abspath('frames/look%03d.png'%f)
    bpy.ops.render.render(write_still=True)
