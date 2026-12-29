"""Rebuild the moving auto-fit test from CC0 MakeHuman adult morph targets."""
import bpy,sys,os,math
from mathutils import Vector,Matrix,Quaternion
from math import pi,sin,cos
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch import tools,closures,atelier
from stitch.textiles import mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
ctx.preferences.filepaths.save_version=0
sc.frame_end=61
sc.render.fps=20
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=1920
sc.render.resolution_y=800
sc.render.resolution_percentage=100
sc.display.shading.color_type='MATERIAL'
sc.display.shading.show_specular_highlight=False
sc.display.shading.show_cavity=True
sc.display.shading.cavity_type='WORLD'
sc.display.render_aa='8'
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.052,.066,.085)
sc.view_settings.view_transform='Standard'
verts=[]
faces=[]
for line in open('blender/assets/mannequin.obj'):
    if line.startswith('v '):verts.append(Vector(map(float,line.split()[1:4])))
    if line.startswith('g helper'):break
    if line.startswith('f '):faces.append([int(a.split('/')[0])-1 for a in line.split()[1:]])
N=max(map(max,faces))+1

def shape(targets,scale):
    points=[p.copy() for p in verts[:N]]
    for name,weight in targets:
        for row in open('blender/assets/mannequin_shapes/'+name+'.target'):
            if row.startswith('#') or not row.strip():continue
            i,x,y,z=row.split()
            if int(i)<N:points[int(i)]+=weight*Vector((float(x),float(y),float(z)))
    bottom=min(v.y for v in points)
    h=max(v.y for v in points)-bottom
    return [Vector((x,-z,y-bottom))*scale/h for x,y,z in points]

def rig(body,h):
    arm=bpy.data.armatures.new('Movement')
    ob=bpy.data.objects.new('Pose',arm)
    ctx.collection.objects.link(ob)
    ob.location=body.location
    tools.activate(ctx,ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=[('Root',(0,0,.48),(0,0,.78))]
    for side in (-1,1):
        bones.extend([('Arm'+str(side),(side*.105,0,.788),(side*.19,-.022,.7)),
                      ('Leg'+str(side),(side*.055,0,.49),(side*.06,0,.24))])
    for name,start,end in bones:
        b=arm.edit_bones.new(name)
        b.head=Vector(start)*h
        b.tail=Vector(end)*h
        if name!='Root':b.parent=arm.edit_bones['Root']
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={name:body.vertex_groups.new(name=name) for name,_,_ in bones}
    for v in body.data.vertices:
        x,y,z=v.co/h
        side=1 if x>0 else -1
        if z>.51:
            threshold=.084+.075*max(0,min(1,(.745-z)/.13))
            w=max(0,min(1,(abs(x)-threshold)/.047))
            bone='Arm'
        else:
            w=max(0,min(1,(.49-z)/.095))*min(1,abs(x)*38)
            bone='Leg'
        groups['Root'].add([v.index],1-w,'REPLACE')
        groups[bone+str(side)].add([v.index],w,'REPLACE')
    m=body.modifiers.new('Avatar','ARMATURE')
    m.object=ob
    return ob

def animate(ob,idx):
    for f in range(1,62,3):
        wave=sin(2*pi*(f-1)/60)
        swing=sin(4*pi*(f-1)/60)
        for b in ob.pose.bones:
            if b.name=='Root':continue
            side=-1 if '-' in b.name else 1
            axis=Vector((1,0,0))
            q=Quaternion(axis,side*swing*(.28 if b.name.startswith('Arm') else -.20))
            if b.name.startswith('Arm'):q=Quaternion((0,1,0),side*(.105*wave-.075*abs(swing)))@q
            basis=b.bone.matrix_local.to_quaternion()
            b.rotation_quaternion=basis.inverted()@q@basis
            b.keyframe_insert('rotation_quaternion',frame=f)

cases=[('JACKET','asian-male','maxmuscle-averageweight',.70,1.84,(.028,.225,.205)),
       ('GOWN','african-female','averagemuscle-averageweight',1.,1.70,(.415,.096,.15)),
       ('TEE','caucasian-male','averagemuscle-maxweight',.80,1.75,(.165,.28,.48)),
       ('JACKET','caucasian-female','averagemuscle-maxweight',.70,1.61,(.52,.218,.074))]
items=[]
bodies=[]
for i,(cut,name,build,strength,h,color) in enumerate(cases):
    points=shape([(name+'-young',1.),('universal-'+name.split('-')[1]+'-young-'+build,strength)],h)
    x=(i-1.5)*1.27
    body=stitch.create(ctx,name,points,faces,(x,0,0))
    body.data.materials.append(mat('Stone',(.37,.345,.302)))
    body.data.materials.append(mat('Graphite',(.027,.034,.05)))
    for p in body.data.polygons:
        p.use_smooth=True
        p.material_index=int(p.center.z<.52*h or (abs(p.center.x)<.113*h and p.center.z<.79*h))
    ob=rig(body,h)
    bodies.append(body)
    s=sc.stitch
    s.style=cut
    s.body=body
    s.density=22
    s.fit_passes=2
    s.ease=9 if cut!='TEE' else 12
    s.folds=0
    s.fit_hem=15
    s.flare=97
    s.gathers=2.3
    s.opening=4.2
    ctx.view_layer.update()
    bpy.ops.stitch.fit_avatar()
    o=ctx.object
    print('fit',name,cut,tuple(o.location),o.dimensions[:],flush=True)
    m=closures.cloth(o)
    m.settings.bending_stiffness=2
    m.collision_settings.use_self_collision=False
    body.collision.thickness_outer=.003
    a=sc.atelier
    a.levels=a.thickness=0
    a.pattern='PLAIN'
    a.relax=2
    a.base=color
    a.thread=tuple(v*1.5 for v in color)
    a.knit_band=31
    a.binding=14
    atelier.style(o,a)
    # Contrasting cuff, hem, waistband and yoke panels use existing faces.
    mesh=o.data
    mesh.materials.append(mat('Binding',tuple(t*.46 for t in color)))
    mesh.materials.append(mat('Parchment',(.79,.67,.47)))
    layout=mesh.attributes['stitch_layout'].data
    for p in mesh.polygons:
        vs=[layout[k].vector for k in p.vertices]
        sleeve=all(v.z in (3,4) for v in vs)
        t=sum(v.x for v in vs)/len(vs)
        z=sum(mesh.attributes['stitch_grain'].data[k].vector.z for k in p.vertices)/len(vs)
        if sleeve and t>.885 or not sleeve and z<-.121 and cut!='GOWN':
            p.material_index=1
        if cut=='GOWN' and not sleeve and abs(z)<.021:
            p.material_index=1
        if cut=='TEE':
            if not sleeve and .055<z<.115:p.material_index=2
            if not sleeve and .015<z<.055:p.material_index=1
            if sleeve and .68<t<.84:p.material_index=2
    ctx.view_layer.update()
    s.fit_collar=[34,9,15,14][i]
    s.fit_trim=tuple(v*.43 for v in color)
    bpy.ops.stitch.bound_details()
    if i==3:
        tr=sc.stitch_trim
        tr.kind='BUTTON'
        tr.placement='GARMENT'
        tr.diameter=17
        tr.count=6
        tr.inset=10
        tr.start=10
        tr.spacing=(o['shoulder_height']+.15-.13)*200
        bpy.ops.stitch.trim()
        buttons=closures.row_items(o)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.01,depth=.004)
        template=ctx.object
        template.data.transform(Matrix.Rotation(pi/2,4,'X'))
        template.data.materials.append(mat('Brass',(.93,.58,.17),.27,.7))
        bevel=template.modifiers.new('Edge','BEVEL')
        bevel.width=.0007
        bevel.segments=3
        tr.custom_button=template
        tools.activate(ctx,buttons[0])
        for button in buttons:button.select_set(True)
        bpy.ops.stitch.restyle_buttons()
        template.hide_set(True)
        template.hide_render=True
        tools.activate(ctx,o)
    if cut=='JACKET':
        bpy.ops.stitch.motion(mode='ZIP' if i==0 else 'BUTTON')
        for j,key in enumerate(o['stitch_channels']):
            for f,val in [(1,0),(6+(5-j)*3 if i else 6,0),(12+(5-j)*3 if i else 28,100),(36+j*3 if i else 36,100),(42+j*3 if i else 57,0)]:
                o[key]=float(val)
                o.keyframe_insert(data_path=f'["{key}"]',frame=f)
    animate(ob,i)
    turn=bpy.data.objects.new('Turn',None)
    ctx.collection.objects.link(turn)
    turn.location=(x,0,0)
    ctx.view_layer.update()
    for part in [ob,body,o]:
        part.parent=turn
        part.matrix_parent_inverse=turn.matrix_world.inverted()
    for f in range(1,62,3):
        turn.rotation_euler.z=(-1)**i*.39*sin((f-1)*pi/30)
        turn.keyframe_insert('rotation_euler',frame=f)
    items.append(o)
    if cut=='JACKET':
        from pathlib import Path
        stitch.live.write(o,Path('runtime')/('zip.stc' if i==0 else 'buttons.stc'))
    sc.frame_set(1)
bpy.ops.object.camera_add(location=(0,-7,1.01))
cam=sc.camera=ctx.object
cam.rotation_euler=(pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=5.46
tools.activate(ctx,items[0])
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('AutoFit.blend'))
from mathutils.bvhtree import BVHTree
import json
checks=[]
def evaluated_tree(obj,dg):
    ev=obj.evaluated_get(dg)
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
for f in range(1,62):
    sc.frame_set(f)
    if f in (1,10,20,30,40,50,60) or '--check-all' in sys.argv:
        dg=ctx.evaluated_depsgraph_get()
        checks.append([f,*[len(evaluated_tree(o,dg).overlap(evaluated_tree(b,dg))) for o,b in zip(items,bodies)]])
        print('Body overlap',checks[-1],flush=True)
    if f in (1,10,30,44,61) or '--film' in sys.argv:
        sc.render.filepath=os.path.abspath('frames/range%03d.png'%f)
        bpy.ops.render.render(write_still=True)
with open('autofit_checks.json','w') as out:json.dump(checks,out)
