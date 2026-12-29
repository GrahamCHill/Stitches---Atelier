"""Custom tailoring example for the MakeHuman mannequin included in the repository."""
import bpy,sys,os,math
from math import sin,cos,pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch import closures as c, atelier
from stitch.presentation import mat

def profile(x,table):
    for p,q in zip(table,table[1:]):
        if x<=q[0]:
            t=max(0,(x-p[0])/(q[0]-p[0]))
            return tuple(a+(b-a)*t for a,b in zip(p[1:],q[1:]))
    return table[-1][1:]


def tailor(o,gap,hem):
    # z, half breadth, front and back depths, measured in metres plus ease.
    torso=[(-.05,.187,.105,.126),(.015,.176,.111,.121),(.08,.149,.113,.086),
           (.14,.132,.116,.066),(.19,.133,.125,.065),(.255,.146,.129,.074),
           (.315,.159,.115,.085),(.38,.174,.091,.082),(.45,.179,.076,.060)]
    # Cuff and elbow axes follow the A-pose, with a graduated radius.
    arm=[(0,.179,.012,.344,.086),(.19,.225,.016,.326,.070),
         (.47,.279,.011,.255,.054),(.62,.319,-.003,.215,.049),
         (.76,.347,-.023,.182,.047),(.91,.379,-.048,.145,.038),
         (1,.398,-.066,.123,.037)]
    mesh=o.data
    for v,l in zip(mesh.vertices,mesh.attributes['stitch_layout'].data):
        u,t,part=l.vector
        if part in (3,4):
            x,y,z,r=profile(u,arm)
            sign=1 if part==4 else -1
            angle=2*pi*t
            tilt=.75*min(1,u/.25)
            r*=1+.027*sin(39*u+2*cos(angle))*sin(pi*u)**2
            v.co=(sign*(x-r*cos(angle)*sin(tilt)),y-r*sin(angle),z-r*cos(angle)*cos(tilt))
        else:
            a=abs(u)
            sign=1 if v.co.x>0 else -1
            z=v.co.z
            if z<.24:
                z=hem+(z+.23)*(.24-hem)/.47
            w,front,back=profile(z,torso)
            shoulder=part==0 and t>.99
            x=w*sin(pi*a/2)
            if part==-1:
                x+=gap*.5*(1-a)**2
            y=(back if part>0 else -front)*max(0,cos(pi*a/2))**.83
            if part==0:
                y=.012*t
            else:
                y+=part*(.066 if part>0 else .052)*(a**5)*sin(pi*t)
                y*=1-min(1,t)**5*(.19+.66*a)
            if shoulder:
                z=.460-.022*a-.008*a*a
                y=.010
            v.co=(sign*x,y,z)
            g=mesh.attributes['stitch_grain'].data[v.index]
            g.vector.z=z
        mesh.attributes['stitch_original'].data[v.index].vector=v.co
    # Spread clearance corrections over neighbouring rows before adding hardware.
    tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],faces)
    for _ in range(3):
        offsets=[]
        for v in mesh.vertices:
            pt,n,_,d=tree.find_nearest(v.co)
            offsets.append(n*max(0,.011-(v.co-pt).dot(n)))
        smooth=[p.copy()*3 for p in offsets]
        weights=[3]*len(offsets)
        for e in mesh.edges:
            a,b=e.vertices
            smooth[a]+=offsets[b]
            smooth[b]+=offsets[a]
            weights[a]+=1
            weights[b]+=1
        for v in mesh.vertices:
            v.co+=smooth[v.index]/weights[v.index]
            mesh.attributes['stitch_original'].data[v.index].vector=v.co
    mesh.update()

bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc=ctx.scene
sc.frame_end=85
sc.render.fps=15
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=1400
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
        verts.append((x*.094+side*u*.018,(.35-z)*.084+u*max(0,abs(x)-3)*.016,(y-1.23)*.096-u*.018))
    if line.startswith('g helper'): break
    if line.startswith('f '):faces.append([int(a.split('/')[0])-1 for a in line.split()[1:]])
items=[]
bodies=[]
for i in range(2):
    x=(i-.5)*1.055
    body=stitch.create(ctx,'A-pose • MakeHuman',verts[:max(map(max,faces))+1],faces,(x,0,0))
    bodies.append(body)
    body.data.materials.append(mat('Stone',(.26,.246,.225)))
    body.data.materials.append(mat('Graphite',(.033,.042,.053)))
    for face in body.data.polygons:
        face.use_smooth=True
        face.material_index=int(face.center.z<.38 and abs(face.center.x)<.23)
    s=sc.stitch
    s.style='JACKET'
    s.body=body
    s.opening=4
    s.angle=.78
    s.sleeve_length=37
    s.density=32
    s.height=46
    s.folds=0
    s.ease=4
    for act in ('DRAFT','SEW'): bpy.ops.stitch.build(action=act)
    o=ctx.object
    o.location=(x,0,0)
    tailor(o,s.opening*.01,.013 if i else -.025)
    items.append(o)
    m=c.cloth(o)
    m.settings.quality=6
    m.settings.bending_stiffness=2
    m.collision_settings.use_self_collision=False
    body.collision.thickness_outer=.003
    a=sc.atelier
    a.levels=a.thickness=0
    a.pattern='PLAIN'
    a.relax=2
    a.knit_band=32
    a.base=(.024,.145,.145) if not i else (.36,.102,.053)
    a.thread=tuple(val*1.6 for val in a.base)
    a.binding=14
    atelier.style(o,a)
    ctx.view_layer.update()
    if i:
        f=sc.stitch_trim
        f.kind='BUTTON'
        f.placement='GARMENT'
        f.count=6
        f.spacing=62
        f.start=11
        f.diameter=20
        f.inset=10
        bpy.ops.stitch.trim()
        stitch.tools.activate(ctx,o)
    bpy.ops.stitch.motion(mode='BUTTON' if i else 'ZIP')
    for j,name in enumerate(o['stitch_channels']):
        times=[(1,0),(10,0),(39,100),(49,100),(78,0)] if not i else [(1,0),(10+(5-j)*5,0),(14+(5-j)*5,100),(49+j*5,100),(53+j*5,0)]
        for frame,value in times:
            o[name]=float(value)
            o.keyframe_insert(data_path=f'["{name}"]',frame=frame,group='Closures')
bpy.ops.object.camera_add(location=(0,-6,.275))
cam=sc.camera=ctx.object
cam.rotation_euler=(pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=2.14
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
stitch.tools.activate(ctx,items[0])
sc.frame_set(1)
sc.render.filepath='//frames/fit'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Fitted.blend'))
tree=BVHTree.FromPolygons([v.co for v in bodies[0].data.vertices],faces)
for f in range(1,46):
    sc.frame_set(f)
    if f in (9,27,44):
        for o in items:
            ev=o.evaluated_get(ctx.evaluated_depsgraph_get())
            tree2=BVHTree.FromPolygons([v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
            hits=tree.overlap(tree2)
            print(f,o.name,len(hits),[tuple(round(c,3) for c in ev.data.polygons[k].center) for _,k in hits[::max(1,len(hits)//6)]],flush=True)
        sc.render.filepath=os.path.abspath('frames/fit%03d.png'%f)
        bpy.ops.render.render(write_still=True)
