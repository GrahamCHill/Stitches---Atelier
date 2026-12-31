import bpy,sys,os,math
sys.path.insert(0, os.path.abspath("blender"))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import stitch
from stitch import closures as c,atelier
from stitch.presentation import mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc=ctx.scene
button_demo="--buttons" in sys.argv
sc.frame_end=85
sc.render.fps=15
sc.render.engine='CYCLES'
sc.cycles.samples=8
sc.cycles.max_bounces=3
sc.cycles.use_denoising=True
sc.render.use_persistent_data=True
# Select a render device for this process only, without saving user preferences.
prefs=ctx.preferences.addons['cycles'].preferences
if 'OPTIX' in {item[0] for item in prefs.get_device_types(ctx)}:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for device in prefs.devices:
            device.use=device.type=='OPTIX'
        sc.cycles.device='GPU'
        sc.cycles.denoiser='OPTIX'
sc.render.resolution_x=960
sc.render.resolution_y=358
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.035,.046,.063)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.27,.31,1)
for pos,power,size,color in [
    ((-1.5,-1.65,1.7),100,1.3,(1,.87,.71)),
    ((1.3,-1.4,.66),50,1.2,(.75,.86,1)),
    ((.2,.43,1.45),100,.85,(1,.87,.68))]:
    bpy.ops.object.light_add(type='AREA', location=pos)
    lamp=ctx.object
    lamp.rotation_euler=(Vector((0,0,.25))-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy=power
    lamp.data.size=size
    lamp.data.color=color
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,.64,.25),rotation=(math.pi/2,0,0))
ctx.object.data.materials.append(mat('Charcoal',(.028,.037,.042)))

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
    body.data.materials.append(mat('Graphite mannequin',(.09,.083,.074)))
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
    if button_demo:
        a.pattern='PLAIN'
        a.base=(.025,.089,.115)
        a.thread=(.49,.33,.19)
        a.grain=650
        a.texture=.55
        a.binding=38
    atelier.style(o,a)
    ctx.view_layer.update()
    if i:
        f=sc.stitch_trim
        f.kind='BUTTON'
        f.placement='GARMENT'
        f.count=6
        f.spacing=98
        f.start=14
        if button_demo:
            f.enamel=(.78,.55,.29)
            f.yarn=(.057,.027,.012)
        f.diameter=21
        f.inset=11
        bpy.ops.stitch.trim()
        stitch.tools.activate(ctx,o)
    bpy.ops.stitch.motion(mode='BUTTON' if i else 'ZIP')
    for j,name in enumerate(o['stitch_channels']):
        times=[(1,0),(10,0),(39,100),(49,100),(78,0)] if not i else [(1,0),(10+(5-j)*5,0),(14+(5-j)*5,100),(49+j*5,100),(53+j*5,0)]
        for frame,value in times:
            o[name]=float(value)
            o.keyframe_insert(data_path=f'["{name}"]',frame=frame,group='Closures')
bpy.ops.object.camera_add(location=(0,-6,.10))
cam=sc.camera=ctx.object
cam.rotation_euler=(math.pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=2.12
if button_demo:
    cam.location=(.53,-6,.068)
    # Raking key and soft fill reveal the thread and enamel rim.
    key,fill,rim=[ob for ob in sc.objects if ob.type=='LIGHT']
    key.location=(-.46,-.77,.86)
    key.rotation_euler=(Vector((.53,-.15,.08))-key.location).to_track_quat('-Z','Y').to_euler()
    key.data.energy=38
    key.data.size=.48
    fill.data.energy=16
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.16,.19,1)
    cam.data.ortho_scale=.69
    sc.render.resolution_x=1024
    sc.render.resolution_y=1280
    sc.cycles.samples=10
    os.makedirs("frames/button-detail",exist_ok=True)
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
stitch.tools.activate(ctx,items[0])
sc.frame_set(1)
sc.render.filepath='//frames/look'
os.makedirs('frames/atelier',exist_ok=True)
if not button_demo and not os.environ.get('PREVIEW_ONLY') and '--check' not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Motion.blend'))
for f in range(1,86):
    sc.frame_set(f)
    if f in (8,26,44,81):
        for o in items:
            v=o.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices
            rows=c.pairs(o) if o==items[0] else [b['stitch_pair'] for b in c.row_items(o)]
            print(f,o.name,round(o[o['stitch_channels'][0]],1),[round(1000*(v[p].co-v[q].co).length) for p,q in rows],flush=True)
            gaps=[(v[p].co-v[q].co).length for p,q in rows]
            if o.get('stitch_motion')=='BUTTON':
                gaps=[v[b].co.x-v[a].co.x for a,b in rows]
                if f==44:
                    assert max(gaps)<-.020,gaps
                    assert all(v[b].co.y-v[a].co.y>.003 for a,b in rows)
            elif f==44: assert max(gaps)<.001
            if f in (8,81): assert min(gaps)>.06
            if f==26: assert min(gaps)<.001 and max(gaps)>.06
    jacket=items[1]
    fabric=BVHTree.FromObject(jacket,ctx.evaluated_depsgraph_get())
    # Check non-adjacent front faces separately from the hardware.
    ev=jacket.evaluated_get(ctx.evaluated_depsgraph_get()).data
    sides=[set(pair[i] for pair in c.pairs(jacket)) for i in range(2)]
    strips=[BVHTree.FromPolygons([v.co for v in ev.vertices],
             [tuple(face.vertices) for face in ev.polygons if ids.intersection(face.vertices)]) for ids in sides]
    assert not strips[0].overlap(strips[1]), (f,'crossed plackets')
    buttons=c.row_items(jacket)
    assert len(buttons)==6
    for button in buttons:
        local=jacket.matrix_world.inverted()@button.matrix_world
        mesh=button.evaluated_get(ctx.evaluated_depsgraph_get()).data
        points=[local@v.co for v in mesh.vertices]
        # Exclude only the thread post, which intentionally passes through
        # the buttonhole. Test the head, rim and face thread against all cloth.
        cap=[tuple(face.vertices) for face in mesh.polygons if
             all(button.data.vertices[i].co.y<.0004 for i in face.vertices)]
        hardware=BVHTree.FromPolygons(points,cap)
        assert cap and not fabric.overlap(hardware),(f,button.name,'embedded head')
        assert strips[1].find_nearest(local.translation)[3]<.002,(f,button.name,'loose root')
        if jacket[button['stitch_channel']]==100:
            direction=local.to_3x3()@Vector((0,-1,0))
            hit=strips[0].ray_cast(local.translation+direction*.045,-direction,.045)
            assert hit[0] and hit[3]<.044,(f,button.name,'missing outer panel')
            back=min((points[i]-local.translation).dot(direction) for face in cap for i in face)
            assert back>.045-hit[3],(f,button.name,'below facing')
        if f==44:assert abs(local.translation.x)<.002,(f,button.name,'off centre')
    if os.environ.get('CHECK_ONLY') or '--check' in sys.argv:continue
    sc.render.filepath=os.path.abspath('frames/atelier/look%03d.png'%f)
    if button_demo:
        if '--proof' in sys.argv and f not in (8,26,44): continue
        sc.render.filepath=os.path.abspath('frames/button-detail/look%03d.png'%f)
        # Pass actual keyed states to the README animation encoder.
        with open(f'frames/button-detail/state{f:03d}.txt','w') as state:
            state.write(' '.join(str(jacket[k]) for k in jacket['stitch_channels']))
    bpy.ops.render.render(write_still=True)
print("Checked 85 closure frames",flush=True)
