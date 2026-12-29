"""Run with background Blender. Check both characters, every shoe and both gaits."""
import bpy,sys,os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'blender'),str(root/'blender/examples')]
import stitch, stride
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
out=root/'frames/footwork'
out.mkdir(parents=True,exist_ok=True)
cases=[('asian-male','maxmuscle-averageweight',.84,1.87),
       ('african-female','averagemuscle-maxweight',.52,1.61)]
colors=[((.73,.65,.47),(.023,.16,.131)),((.38,.115,.034),(.093,.032,.016)),
        ((.255,.037,.046),(.059,.011,.011)),((.42,.175,.052),(.2,.064,.018)),
        ((.04,.06,.082),(.046,.247,.34)),((.042,.22,.134),(.82,.65,.35))]
frames=list(range(9,31))+list(range(58,71))
if '--quick' in sys.argv:frames=[1,10,20,58,60,62,65,68]
characters=[]
for i,(name,build,strength,h) in enumerate(cases):
    points,faces,j=stride.load(name,build,strength,h)
    body=stitch.create(ctx,name,points,faces,(0,0,0))
    rig=stride.skeleton(ctx,body,h,j)
    stride.pose(rig,j,body,h,0,9,70)
    sc.stitch.body=body
    shoes=[]
    for k,(style,label) in enumerate(stitch.footwear.STYLES):
        assert bpy.ops.stitch.footwear(style=style,upper=colors[k][0],accent=colors[k][1])=={'FINISHED'}
        pair=list(ctx.selected_objects)
        assert len(pair)==2 and all(o.find_armature()==rig and all(v.groups for v in o.data.vertices) for o in pair)
        shoes.append(pair)
    characters.append((body,rig,shoes))

def evaluated(ob):
    ev=ob.evaluated_get(ctx.evaluated_depsgraph_get())
    return BVHTree.FromObject(ev,ctx.evaluated_depsgraph_get())

if '--render' not in sys.argv:
    failures=[]
    for i,(body,rig,shoes) in enumerate(characters):
        for f in frames:
            sc.frame_set(f)
            avatar=evaluated(body)
            for k,pair in enumerate(shoes):
                shapes=[evaluated(o) for o in pair]
                for ob,bvh in zip(pair,shapes):
                    hits=bvh.overlap(avatar)
                    if hits:
                        faults=[ob.data.polygons[a] for a,b in hits]
                        faults=[(p.material_index,tuple(round(1000*x) for x in p.center)) for p in faults]
                        failures.append((i,f,ob.name,len(hits),faults[::max(1,len(hits)//3)]))
                if shapes[0].overlap(shapes[1]):
                    failures.append((i,f,k,'foot-to-foot'))
    for row in failures:print('CLIP',*row,flush=True)
    print('Checked',len(frames)*24,'shoe frames, failures',len(failures),flush=True)
    assert not failures
    # An unrigged, transformed copy should work without named bones or weights.
    sc.frame_set(1)
    body=stitch.create(ctx,'Rig test',points,faces,(1.7,-.29,.41))
    body.rotation_euler.z=.87
    sc.stitch.body=body
    ctx.view_layer.update()
    assert bpy.ops.stitch.leg_rig()=={'FINISHED'}
    arm=body.find_armature()
    assert arm and arm.pose.bones.get('Foot.L')
    pairs=[]
    for style,_ in stitch.footwear.STYLES:
        assert bpy.ops.stitch.footwear(style=style)=={'FINISHED'}
        pairs.extend(ctx.selected_objects)
    assert len(pairs)==12
    for angle in (0,.26,-.29):
        for side,sign in [('L',1),('R',-1)]:
            foot=arm.pose.bones['Foot.'+side]
            foot.rotation_mode='XYZ'
            foot.rotation_euler.x=angle*sign
        ctx.view_layer.update()
        avatar=evaluated(body)
        for shoe in pairs:
            assert shoe.find_armature()==arm and shoe.matrix_world==body.matrix_world
            assert not evaluated(shoe).overlap(avatar),(shoe.name,angle)
    print('Generated lower-body rig passed',flush=True)

else:
    from math import pi
    sc.render.engine='CYCLES'
    sc.cycles.samples=5
    sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    prefs=ctx.preferences.addons['cycles'].preferences
    if 'OPTIX' in {t[0] for t in prefs.get_device_types(ctx)}:
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        if any(d.type=='OPTIX' for d in prefs.devices):
            for d in prefs.devices:d.use=d.type=='OPTIX'
            sc.cycles.device='GPU'
            sc.cycles.denoiser='OPTIX'
    sc.render.resolution_x=3840
    sc.render.resolution_y=960
    sc.render.resolution_percentage=100
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Softbox')
    sc.world.color=(.49,.52,.55)
    def material(title,c):
        m=bpy.data.materials.new(title)
        m.diffuse_color=(*c,1.)
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*c,1.)
        bs.inputs['Roughness'].default_value=.64
        return m
    bpy.ops.mesh.primitive_plane_add(size=200)
    ctx.object.data.materials.append(material('Limestone',(.455,.435,.387)))
    for xyz,power,size,color in [((-3,-4,5),620,4,(1,.88,.74)),((4,-2,3),350,3,(.88,.95,1)),((0,2,4),820,4,(1,.91,.81))]:
        bpy.ops.object.light_add(type='AREA',location=xyz)
        lamp=ctx.object
        lamp.data.energy=power
        lamp.data.size=size
        lamp.data.color=color
        lamp.rotation_euler=(Vector((0,0,.54))-lamp.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(0,-10,2.24))
    cam=sc.camera=ctx.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=8.85
    cam.rotation_euler=(Vector((0,0,.94))-cam.location).to_track_quat('-Z','Y').to_euler()
    views=[]
    for i,(body,rig,shoes) in enumerate(characters):
        h=cases[i][-1]
        # Generated rest coordinates keep the sportswear boundaries smooth in motion.
        skin=(.54,.34,.222) if i==0 else (.269,.138,.088)
        jersey=(.023,.102,.092) if i==0 else (.408,.075,.031)
        ink=(.018,.027,.036)
        stripe=(.81,.71,.51)
        m=material('Motion study',ink)
        tree=m.node_tree
        tex=tree.nodes.new('ShaderNodeTexCoord')
        xyz=tree.nodes.new('ShaderNodeSeparateXYZ')
        ramp=tree.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation='CONSTANT'
        ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
        stops=[(0,skin),(.232,ink),(.242,stripe),(.247,ink),(.538,jersey),
               (.732,stripe),(.739,jersey),(.749,stripe),(.752,jersey),(.844,skin)]
        for j,(t,c) in enumerate(stops):
            el=ramp.color_ramp.elements.new(t) if j else ramp.color_ramp.elements[0]
            el.color=(*c,1.)
        tree.links.new(tex.outputs['Generated'],xyz.inputs[0])
        tree.links.new(xyz.outputs['Z'],ramp.inputs[0])
        tree.links.new(ramp.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])
        body.data.materials.append(m)
        for p in body.data.polygons:p.use_smooth=True
        group=bpy.data.collections.new('Motion '+str(i))
        sc.collection.children.link(group)
        for ob in [body,rig,*sum(shoes,[])]:
            group.objects.link(ob)
            sc.collection.objects.unlink(ob)
        body.location.x=rig.location.x=30+3*i
        group.instance_offset=body.location
        row=[]
        for k in range(3):
            view=bpy.data.objects.new(['Front','Side','Back'][k],None)
            sc.collection.objects.link(view)
            view.instance_type='COLLECTION'
            view.instance_collection=group
            view.rotation_euler.z=k*pi/2
            view.location.x=(3*i+k-2.5)*cam.data.ortho_scale/6
            row.append(view)
        views.append(row)
    for k,(style,_) in enumerate(stitch.footwear.STYLES):
        for body,rig,shoes in characters:
            for j,pair in enumerate(shoes):
                for shoe in pair:shoe.hide_render=j!=k
        for n,f in enumerate(frames):
            file=out/f'{style}-{n:03}.png'
            if '--resume' in sys.argv and file.exists():continue
            sc.frame_set(f)
            dg=ctx.evaluated_depsgraph_get()
            for i,(body,rig,shoes) in enumerate(characters):
                foot=min(v.co.z for v in body.evaluated_get(dg).data.vertices)
                shoe=min(v.co.z for o in shoes[k] for v in o.evaluated_get(dg).data.vertices)
                for view in views[i]:view.location.z=max(0.,foot)-shoe
            sc.render.filepath=str(file)
            bpy.ops.render.render(write_still=True)
            if '--still' in sys.argv:break
