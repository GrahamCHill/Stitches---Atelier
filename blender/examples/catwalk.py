"""Reproducible walk-to-run scene. Run Blender from the repository."""
import bpy,sys,os,math
from math import pi,sin,cos
from mathutils import Vector as V
sys.path.insert(0, os.path.abspath("blender"))
sys.path.insert(0, os.path.abspath("blender/examples"))
import stitch,stride
from stitch import tools,closures,atelier
from stitch.textiles import mat
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc=ctx.scene
START=17
LENGTH=86
sc.frame_end=START+LENGTH-1
sc.render.fps=20
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=1920
sc.render.resolution_y=840
sc.render.resolution_percentage=100
sh=sc.display.shading
sh.color_type='MATERIAL'
sh.show_specular_highlight=False
sh.show_cavity=True
sh.cavity_type='BOTH'
sh.curvature_ridge_factor=1.
sh.curvature_valley_factor=1.45
sc.display.render_aa='8'
sc.world=bpy.data.worlds.new('Dove')
sc.world.color=(.20,.228,.25)
sc.view_settings.view_transform='Standard'
views='--views' in sys.argv
quick='--test' in sys.argv
cases=[('HOODIE','asian-male','maxmuscle-averageweight',.56,1.83,(.094,.177,.138)),
       ('JACKET','african-female','averagemuscle-averageweight',1.,1.71,(.49,.245,.112)),
       ('CARGO','caucasian-male','averagemuscle-maxweight',.28,1.79,(.216,.223,.134)),
       ('GOWN','caucasian-female','averagemuscle-maxweight',.42,1.70,(.365,.056,.081))]
items=[]
bodies=[]
for i,(cut,name,build,strength,h,color) in enumerate(cases):
    before=set(sc.objects)
    points,faces,j=stride.load(name,build,strength,h)
    x=(i-1.5)*1.29
    body=stitch.create(ctx,name,points,faces,(x,0,0))
    bodies.append(body)
    for m in [mat('Porcelain',(.38,.34,.3)),mat('Ink',(.027,.035,.049)),mat('Ankle socks',(.08,.081,.079)),mat('Sole',(.008,.012,.016))]:
        body.data.materials.append(m)
    for p in body.data.polygons:
        p.use_smooth=True
        u,y,z=p.center/h
        if cut=='CARGO':
            p.material_index=int(.47<z<.75 and (abs(u)<.125 or z>.707))
        elif cut!='GOWN':
            p.material_index=int(z<.55 or abs(u)<.108 and z<.783)
        if abs(u)>.16 and z>.48:p.material_index=0
        if z<.075:p.material_index=2
        if z<.012:p.material_index=3
    rig=stride.skeleton(ctx,body,h,j)
    s=sc.stitch
    s.style=cut
    s.body=body
    s.density=24 if quick else 32
    s.fit_passes=1
    s.soft_cut=True
    s.layer_hem=27
    s.wrinkle=[.86,.67,.76,.82][i]
    s.ease=[9,10,6,7][i]
    s.folds=0
    s.fit_hem=[18,13,14,16][i]
    s.flare=55
    s.gathers=1.5
    s.pleats=7
    s.length=60
    s.opening=2.2
    ctx.view_layer.update()
    bpy.ops.stitch.fit_avatar()
    o=ctx.object
    items.append(o)
    assert o.modifiers.get("Consistent faces") is not None
    print('fit',cut,tuple(o.location),o.dimensions[:],flush=True)
    m=closures.cloth(o)
    m.collision_settings.use_self_collision=True
    body.collision.thickness_outer=.003
    a=sc.atelier
    a.levels=a.thickness=0
    a.pattern='PLAIN'
    a.relax=0
    a.base=color
    a.thread=tuple(t*1.55 for t in color)
    a.knit_band=39 if cut=='HOODIE' else 29
    a.binding=12
    a.texture=.6
    atelier.style(o,a)
    mesh=o.data
    mesh.materials.append(mat('Binding',tuple(t*.59 for t in color)))
    mesh.materials.append(mat('Top seam',tuple(t*.87 for t in color)))
    layout=mesh.attributes['stitch_layout'].data
    for p in mesh.polygons:
        vs=[layout[k].vector for k in p.vertices]
        sleeve=all(v.z in (3,4) for v in vs)
        t=sum(v.x for v in vs)/len(vs)
        z=sum(mesh.attributes['stitch_grain'].data[k].vector.z for k in p.vertices)/len(vs)
        if sleeve and t>.88:p.material_index=1
        if all(abs(v.z)<=1 for v in vs):
            if cut in {'HOODIE','JACKET'} and z<.041-s.fit_hem*.01:p.material_index=1
            if cut=='GOWN' and (abs(z)<.026 or z<-.535):p.material_index=1
            if cut=='CARGO' and z>-.041:p.material_index=1
        if cut=='CARGO' and all(v.z in (6,7) for v in vs):
            if t>.943:p.material_index=1
            elif .398<t<.55:p.material_index=2
        if cut=='HOODIE' and all(v.z==5 for v in vs) and t>.925:p.material_index=1
    ctx.view_layer.update()
    if cut=='JACKET':
        sc.stitch_closures.amount=97
        bpy.ops.stitch.closure(action='ZIP')
        tools.activate(ctx,o)
    if cut in {'JACKET','GOWN'}:
        s.fit_collar=14 if cut=='JACKET' else 10
        s.fit_trim=tuple(t*.51 for t in color)
        bpy.ops.stitch.bound_details()
    if cut!='GOWN':
        bpy.ops.stitch.add_pockets()
    if cut=='HOODIE':
        tr=sc.stitch_trim
        tr.kind='CORD'
        tr.placement='GARMENT'
        tr.cord=17
        tr.yarn=(.70,.58,.40)
        tr.dy=9
        bpy.ops.stitch.trim()
        tools.activate(ctx,o)
    extra=[]
    if cut=='CARGO':
        s.style='TEE'
        s.ease=8
        s.fit_hem=8
        s.density=24
        s.wrinkle=.45
        bpy.ops.stitch.fit_avatar()
        tee=ctx.object
        extra.append(tee)
        for v in tee.data.vertices:
            if v.co.z<.055:
                tee.vertex_groups['Anchors'].add([v.index],.83,'REPLACE')
                v.co.x*=1.048
                v.co.y*=1.075
        tee.data.update()
        tee.data.materials.clear()
        tee.data.materials.append(mat('Jersey',(.042,.062,.091)))
        closures.cloth(tee).collision_settings.use_self_collision=True
    stride.footwear(ctx,body,rig,j,h)
    stride.pose(rig,j,body,h,i,START,LENGTH)
    turn=bpy.data.objects.new('Track',None)
    ctx.collection.objects.link(turn)
    turn.location=(x,0,0)
    ctx.view_layer.update()
    for part in [rig,body,o]+extra:
        part.parent=turn
        part.matrix_parent_inverse=turn.matrix_world.inverted()
    if views:
        import triptych
        triptych.place(sc,turn,before,x,cut)
    else:turn.rotation_euler.z=.78 if i in (0,2) else .53
    sc.frame_set(1)
bpy.ops.object.camera_add(location=(0,-7,.94))
cam=sc.camera=ctx.object
cam.rotation_euler=(pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=5.24
if views:triptych.camera(sc,cam,sh,quick)
elif '--studio' in sys.argv:
    sc.render.engine='CYCLES' if '--beauty' in sys.argv else 'BLENDER_WORKBENCH'
    sh.show_shadows=True
    sh.shadow_intensity=.33
    sc.cycles.samples=8
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.use_persistent_data=True
    sc.view_settings.view_transform='AgX' if '--beauty' in sys.argv else 'Standard'
    if '--beauty' in sys.argv:sc.view_settings.look='AgX - Medium High Contrast'
    cp=ctx.preferences.addons['cycles'].preferences
    if 'OPTIX' in [v[0] for v in cp.get_device_types(ctx)]:
        cp.compute_device_type='OPTIX'
        cp.refresh_devices()
        for d in cp.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in cp.devices):sc.cycles.device='GPU'
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.016))
    ctx.object.data.materials.append(mat('Stage',(.21,.23,.265)))
    cam.location.z=1.89
    cam.rotation_euler.x=pi/2-.135
    for pos,power,size,col in [((-3,-3,5),600,4,(1,.89,.8)),((4,-2,3),280,3,(.73,.84,1)),((1,2.5,4),800,3,(1,.96,.9))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        light=ctx.object
        light.rotation_euler=(V((0,0,1))-V(pos)).to_track_quat('-Z','Y').to_euler()
        light.data.energy=power
        light.data.size=size
        light.data.color=col
tools.activate(ctx,items[0])
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
sc.frame_set(1)
for f,name in [(START,'Walk'),(START+34,'Accelerate'),(START+48,'Run')]:sc.timeline_markers.new(name,frame=f)
sc.render.filepath='//frames/stride'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('frames/stride_test.blend' if quick else 'Fit37.blend' if views else 'Stride.blend'))
if '--cache' in sys.argv:
    exec(compile(open('blender/pipeline/cache_fit.py').read(),'blender/pipeline/cache_fit.py','exec'))
for f in range(1,1 if '--cache' in sys.argv else sc.frame_end+1):
    sc.frame_set(f)
    if f in (1,21,33,69,79,94) or '--film' in sys.argv and f>=START:
        sc.render.filepath=os.path.abspath(('frames/trio%03d.png' if views else 'frames/walk%03d.png')%f)
        bpy.ops.render.render(write_still=True)
    if quick and f==79:break
