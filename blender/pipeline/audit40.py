"""Audit the evaluated game meshes, including all body triangles and trim."""
import bpy,os,sys,numpy as np,json,glob,hashlib,itertools
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
sample='frames/game/'
original={}
for file in glob.glob(sample+'top*.npz'):
    with np.load(file) as d:original[str(d['name'])]=d['tri']
parts={}
sc=bpy.context.scene
objects={o.name:o for o in sc.objects if o.type=='MESH' and o.get('game_track')}
assert len(objects)==26
os.makedirs('Game40',exist_ok=True)
report={'scene':bpy.path.basename(bpy.data.filepath),'objects':{},'frames':{}}
total=0
worst=0
for f in range(17,175):
    sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    fr={'self':{},'between':{},'body_max_delta_m':{}}
    bvs={}
    raw=np.load(sample+('raw%d.npz' if f<103 else 'final40/%d.npz')%f)
    for name,o in objects.items():
        label=o['game_track']
        ev=o.evaluated_get(dg)
        m=ev.data
        assert not ev.hide_render and not any(p.hide for p in m.polygons)
        xyz=np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',xyz)
        mat=np.array(ev.matrix_world,dtype='f')
        p=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        assert np.isfinite(p).all()
        t=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',t)
        t=t.reshape(-1,3)
        assert len(t)==len(m.polygons)
        assert np.array_equal(t, parts[label] if label in parts else original[label])
        if f==17:
            report['objects'][name]=dict(source=label,vertices=len(p),triangles=len(t),indices_sha256=hashlib.sha256(t.tobytes()).hexdigest())
        bv=bvs[name]=tree(p,t.tolist())
        if name.endswith('_Model'):
            ref=raw[label]
            assert p.shape==ref.shape
            error=float(abs(p-ref).max())
            worst=max(worst,error)
            fr['body_max_delta_m'][name]=error
        else:
            fr['self'][name]=len(pairs(bv,t))
    raw.close()
    for a,b in itertools.combinations(sorted(objects),2):
        fr['between'][a+' / '+b]=len(bvs[a].overlap(bvs[b]))
    report['frames'][f]=fr
    count=sum(fr['self'].values())+sum(fr['between'].values())
    total+=count
    if count or f%10==0:print(f,count,{k:v for d in ['self','between'] for k,v in fr[d].items() if v},flush=True)
report['summary']=dict(frames=158,objects=len(objects),pair_checks=158*len(fr['between']),self_checks=158*len(fr['self']),contacts=total,max_body_delta_m=worst,body_triangles=sum(item['triangles'] for key,item in report['objects'].items() if key.endswith('_Model')))
print(report['summary'],flush=True)
with open('Game40/contacts.json','w') as file:json.dump(report,file,indent=2)
assert total==0 and worst<1e-6


