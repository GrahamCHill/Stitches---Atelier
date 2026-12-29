"""Play saved scene, count body/cloth overlaps and render Cycles or motion."""
import os,sys,bpy,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('AutoFit.blend'))
ctx=bpy.context
sc=ctx.scene
items=sorted([o for o in sc.objects if o.get('stitch_fitted')],key=lambda o:o.matrix_world.translation.x)
def tree(ob,dg):
    ev=ob.evaluated_get(dg)
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
if '--film' in sys.argv:
    results=[]
    for f in range(1,62):
        sc.frame_set(f)
        dg=ctx.evaluated_depsgraph_get()
        hits=[]
        for item in items:
            body=item.modifiers['Fit | Clearance'].target
            hits.append(len(tree(body,dg).overlap(tree(item,dg))))
        results.append([f,*hits])
        sc.render.filepath=os.path.abspath('frames/live%03d.png'%f)
        bpy.ops.render.render(write_still=True)
    with open('frames/range_report.json','w') as out:json.dump(results,out)
    print('peak overlaps',[max(c) for c in zip(*results)])
else:
    for f in range(1,33):sc.frame_set(f)
    sc.render.engine='CYCLES'
    sc.cycles.samples=7
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.35,.4,1)
    for i,item in enumerate(items):
        x=item.matrix_world.translation.x
        for delta,power,size,col in [((-.7,-1.15,2.4),43,.8,(1,.89,.78)),((.52,.58,2.1),58,.75,(.94,.97,1))]:
            bpy.ops.object.light_add(type='AREA',location=(x+delta[0],delta[1],delta[2]))
            ob=ctx.object
            ob.rotation_euler=(Vector((x,0,1.3))-ob.location).to_track_quat('-Z','Y').to_euler()
            ob.data.energy=power
            ob.data.size=size
            ob.data.color=col
    sc.camera.data.ortho_scale=5.22
    sc.camera.location.z=1.21
    sc.render.resolution_x=2880
    sc.render.resolution_y=834
    sc.render.filepath=os.path.abspath('frames/collection.png')
    bpy.ops.render.render(write_still=True)
