"""Round-trip every morph. Match across material splits and check the triangle set."""
import bpy,numpy as np,os,sys,json,itertools
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
sc=bpy.context.scene

def topology(m):
    ids=np.empty(len(m.loops),np.int32)
    m.loops.foreach_get('vertex_index',ids)
    assert len(ids)==3*len(m.polygons)
    return ids.reshape(-1,3)

def points(ev):
    m=ev.data
    a=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get('co',a)
    M=np.array(ev.matrix_world)
    p=a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    assert np.isfinite(p).all()
    return p

def canonical(t):
    # Accept cyclic permutation and face reordering. Preserve winding.
    j=t.argmin(1)
    face=t[np.arange(len(t))[:,None],(j[:,None]+np.arange(3))%3]
    return face[np.lexsort(face.T)]

ref={}
tri={}
for f in range(17,175):
    sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in sc.objects:
        if ob.get('game_track'):
            ev=ob.evaluated_get(dg)
            ref.setdefault(ob.name,{})[f]=points(ev)
            if f==17:tri[ob.name]=topology(ev.data)

def match(name,p,t):
    source=ref[name][17]
    kd=KDTree(len(source))
    for i,x in enumerate(source):kd.insert(x,i)
    kd.balance()
    index=np.array([kd.find(x)[1] for x in p])
    assert np.array_equal(canonical(index[t]),canonical(tri[name])),name
    return index

report={}
for tag in ('HOODIE','JACKET','CARGO','GOWN'):
    names={n for n in ref if n.startswith(tag) or tag=='CARGO' and n=='TEE'}
    for ext in ('glb','fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
        sc.render.fps=20
        file=tag+'.'+ext
        path=os.path.abspath('godot/playback/outfits/'+file)
        if ext=='glb':bpy.ops.import_scene.gltf(filepath=path)
        else:bpy.ops.import_scene.fbx(filepath=path,anim_offset=0)
        items={o.name:o for o in sc.objects if o.type=='MESH'}
        assert set(items)==names,(set(items)^names)
        mapping={}
        ts={}
        errors={}
        contacts={}
        for f in range(17,175):
            sc.frame_set(f)
            dg=bpy.context.evaluated_depsgraph_get()
            bvs={}
            errors[f]={}
            hits={}
            for n,ob in items.items():
                ev=ob.evaluated_get(dg)
                p=points(ev)
                t=topology(ev.data)
                if f==17:
                    mapping[n]=match(n,p,t)
                    ts[n]=t
                assert np.array_equal(t,ts[n])
                errors[f][n]=float(np.linalg.norm(p-ref[n][f][mapping[n]],axis=1).max())
                bv=bvs[n]=tree(p,t.tolist())
                if not n.endswith('_Model'):
                    # UV and material seams can duplicate the same shared vertex.
                    hits[n]=len(pairs(bv,mapping[n][t]))
            for a,b in itertools.combinations(bvs,2):
                hits[a+' / '+b]=len(bvs[a].overlap(bvs[b]))
            contacts[f]={n:c for n,c in hits.items() if c}
            if contacts[f]:print(file,f,contacts[f],flush=True)
        maximum=max(max(d.values()) for d in errors.values())
        count=sum(sum(d.values()) for d in contacts.values())
        report[file]=dict(frames=158,objects=len(items),triangles=sum(len(t) for t in ts.values()),max_vertex_error_m=maximum,contact_count=count,contacts=contacts,errors_m=errors)
        print('ROUNDTRIP',file,len(items),maximum,count,flush=True)
        with open('Game40/roundtrip.json','w') as out:json.dump(report,out,indent=2)
assert max(v['max_vertex_error_m'] for v in report.values())<.0001
assert sum(v['contact_count'] for v in report.values())==0


