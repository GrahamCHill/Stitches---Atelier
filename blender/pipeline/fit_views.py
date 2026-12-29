"""Render the live fitted scene and check cloth against the complete body."""
import os,sys,bpy,math,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Fitted.blend'))
ctx=bpy.context
sc=ctx.scene
cam=sc.camera
items=sorted([o for o in sc.objects if o.get('stitch_motion')],key=lambda o:o.location.x)
bodies=sorted([o for o in sc.objects if o.name.startswith('A-pose')],key=lambda o:o.location.x)
def tree(mesh):
    return BVHTree.FromPolygons([v.co for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
avatar=tree(bodies[0].data)
if '--film' in sys.argv:
    results=[]
    for f in range(1,86):
        sc.frame_set(f)
        dg=ctx.evaluated_depsgraph_get()
        hits=[len(avatar.overlap(tree(o.evaluated_get(dg).data))) for o in items]
        results.append([f,*hits])
        if any(hits):print(f,hits,flush=True)
        sc.render.filepath=os.path.abspath('frames/fitted%03d.png'%f)
        bpy.ops.render.render(write_still=True)
    with open('fit_checks.json','w') as out:json.dump(results,out)
    print('Max intersections',max(max(r[1:]) for r in results))
else:
    for f in range(1,45):sc.frame_set(f)
    sc.render.engine='CYCLES'
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world.use_nodes=True
    nodes=sc.world.node_tree.nodes
    light=nodes.new('ShaderNodeLightPath')
    mix=nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.42,.45,.52,1)
    mix.inputs[2].default_value=(.126,.14,.16,1)
    sc.world.node_tree.links.new(light.outputs['Is Camera Ray'],mix.inputs[0])
    sc.world.node_tree.links.new(mix.outputs[0],nodes['Background'].inputs[0])
    for pos,power,size,col in [((-1.5,-1.4,2),130,1.4,(1,.84,.70)),((1.4,-1.1,1),60,1.1,(.85,.9,1)),((.3,.8,1.6),145,.9,(1,.91,.8))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        ob=ctx.object
        ob.rotation_euler=(Vector((0,0,.25))-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.energy=power
        ob.data.size=size
        ob.data.color=col
    def render(name,x,angle,scale,w,h):
        d=Vector((math.sin(angle),-math.cos(angle),.055))
        cam.location=Vector((x,0,.28))+d*6
        cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=scale
        sc.render.resolution_x=w
        sc.render.resolution_y=h
        sc.render.filepath=os.path.abspath(name+'.png')
        bpy.ops.render.render(write_still=True)
    render('Fitted',0,0,2.12,1920,934)
    for j in (0,1):
        for i in (0,1):
            for ob in (bodies[i],items[i],*items[i].children):
                ob.hide_render=i!=j
        render('frames/side%d'%j,items[j].location.x,1.27 if j==0 else -1.27,1.01,680,900)
        render('frames/back%d'%j,items[j].location.x,2.55 if j==0 else -2.55,1.04,870,900)
