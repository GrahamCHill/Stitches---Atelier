"""Extract fixed index tracks from Blender Catmull-Clark base vertices and bound accessories."""
import bpy,os,numpy as np
from mathutils import Vector
sc=bpy.context.scene
os.makedirs('frames/game',exist_ok=True)
roots=[o for o in sc.objects if o.get('stitch_fitted')]
sources=list(dict.fromkeys([x for o in roots for x in [o,*o.children,o.modifiers['Fit | Clearance'].target,*o.modifiers['Fit | Clearance'].target.children] if x.type=='MESH']))
for f in range(17,103):
    sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    arrays={}
    for o in sources:
        ev=o.evaluated_get(dg)
        a=np.empty(len(ev.data.vertices)*3,np.float32)
        ev.data.vertices.foreach_get('co',a)
        p=a.reshape(-1,3)[:len(o.data.vertices)]
        matrix=np.array(ev.matrix_world,dtype=np.float32)
        arrays[o.name]=p@matrix[:3,:3].T+matrix[:3,3]
        assert len(p)==len(o.data.vertices)
    np.savez('frames/game/raw%d.npz'%f,**arrays)
    if f%10==0:print('Sampled',f,flush=True)
sc.frame_set(17)
for o in sources:
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=o.data
    if o in roots:
        layout=np.array([p.vector[:] for p in m.attributes['stitch_layout'].data])
        np.save('frames/game/'+o['cut'],layout)
    t=np.array([p.vertices[:] for p in m.loop_triangles],np.int32)
    np.savez('frames/game/top%d.npz'%sources.index(o),name=o.name,tri=t)
import json
with open('frames/game/groups.json','w') as out:
    json.dump({o['cut']:[o.name,o.modifiers['Fit | Clearance'].target.name,[x.name for x in o.children],[x.name for x in o.modifiers['Fit | Clearance'].target.children if x.type=='MESH']] for o in roots},out)
