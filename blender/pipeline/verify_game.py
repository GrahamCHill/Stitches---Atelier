"""Reimport all eight files into separate empty scenes and compare sampled geometry."""
import bpy,numpy as np,os,json
def signature(scene,items):
    summary={o.name:[] for o in items}
    for f in range(17,103):
        scene.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        for ob in items:
            ev=ob.evaluated_get(dg)
            m=ev.data
            a=np.empty(len(m.vertices)*3,np.float32)
            m.vertices.foreach_get('co',a)
            M=np.array(ev.matrix_world)
            p=a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
            ids=np.empty(len(m.loops),np.int32)
            m.loops.foreach_get('vertex_index',ids)
            # Compare triangle corners so material and UV splits do not affect the test.
            corners=p[ids]
            assert np.isfinite(corners).all() and len(ids)==3*len(m.polygons)
            summary[ob.name].append([len(m.polygons),*corners.min(0),*corners.max(0),*corners.mean(0),*corners.std(0)])
    return summary
sc=bpy.context.scene
ref=signature(sc,[o for o in sc.objects if o.get('game_track')])
report={}
for tag in ('HOODIE','JACKET','CARGO','GOWN'):
    names={n for n in ref if n.startswith(tag) or tag=='CARGO' and n=='TEE'}
    for ext in ('glb','fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
        sc.render.fps=20
        file=tag+'.'+ext
        path=os.path.abspath('Game38/'+file)
        if ext=='glb':bpy.ops.import_scene.gltf(filepath=path)
        else:bpy.ops.import_scene.fbx(filepath=path,anim_offset=0)
        items=[o for o in sc.objects if o.type=='MESH']
        data=signature(sc,items)
        assert set(data)==names,(set(data)^names)
        errors={}
        for n,v in data.items():
            delta=np.abs(np.array(v)-np.array(ref[n]))
            assert delta[:,0].max()==0
            errors[n]=float(delta[:,1:].max())
        report[file]=dict(frames=86,objects=len(items),triangles=sum(v[0][0] for v in data.values()),max_error_m=max(errors.values()),errors=errors)
        print('ROUNDTRIP',file,len(items),max(errors.values()),flush=True)
        with open('Game38/roundtrip.json','w') as out:json.dump(report,out,indent=2)
assert max(v['max_error_m'] for v in report.values())<.0001
