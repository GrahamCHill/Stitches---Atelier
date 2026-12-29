"""Compare Godot's actual surface buffers and sampled weights with the source bake."""
import numpy as np
import os,sys,json,glob,itertools,struct
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
base='godot/frames/gd40/'
folder='frames/game/'
labels=json.load(open('Game40/contacts.json'))['objects']
source={name:info['source'] for name,info in labels.items()}
tri={}
for filename in glob.glob(folder+'top*.npz'):
    with np.load(filename) as data:tri[str(data['name'])]=data['tri']

def canonical(t):
    f=np.sort(t,axis=1)
    return f[np.lexsort(f.T)]

def convert(xyz):
    return np.column_stack([xyz[:,0],-xyz[:,2],xyz[:,1]])

def word(f):
    return struct.unpack('<I',f.read(4))[0]

def vertices(f):
    return np.frombuffer(f.read(word(f)),dtype='<f').reshape(-1,3)

def read_buffers():
    data={}
    P=dict(np.load(folder+'final40/17.npz'))
    with open(base+'targets.bin','rb') as f:
        for _ in range(word(f)):
            name=f.read(word(f)).decode('utf8')
            src=source[name]
            p=P[src]
            kd=KDTree(len(p))
            for i,x in enumerate(p):kd.insert(x,i)
            kd.balance()
            surfaces=word(f)
            mode=word(f)
            vs=[]
            faces=[]
            shapes=[]
            count=0
            for s in range(surfaces):
                v=vertices(f)
                vs.append(v)
                t=np.frombuffer(f.read(word(f)),dtype='<i4').reshape(-1,3)
                faces.append(t+count)
                count+=len(v)
                n=word(f)
                assert n==157,(name,n)
                start=f.tell()
                shapes.append(np.memmap(base+'targets.bin',mode='r',dtype='<f',offset=start,shape=(n,*v.shape)))
                f.seek(n*v.nbytes,1)
            coords=convert(np.vstack(vs))
            ids=np.array([kd.find(x)[1] for x in coords])
            t=np.vstack(faces)
            assert np.array_equal(canonical(ids[t]),canonical(tri[src])),(name,t.shape,tri[src].shape,np.max(abs(coords-p[ids])))
            data[name]=(mode,vs,shapes,t,ids,ids[t])
            print('SURFACE',name,mode,len(t),len(ids),flush=True)
    return data

buffers=read_buffers()
assert len(buffers)==26
if '--check' in sys.argv:sys.exit(0)
log=json.load(open(base+'playback.json'))
weights=json.load(open(base+'weights.json'))
assert {(angle,f) for angle,f,e in log['checks']}==set(itertools.product(range(3),range(17,175)))
report={'godot':log,'frames':{}}
worst=0.
total=0
for frame in range(17,175):
    raw=np.load(folder+'final40/%d.npz'%frame)
    objects={}
    errors={}
    hits={}
    for name,(mode,vs,shapes,t,ids,weld) in buffers.items():
        active=weights[name][str(frame)]
        xyz=[]
        for v,deltas in zip(vs,shapes):
            part=v.copy()
            for index,value in active:
                delta=deltas[index] if mode==1 else deltas[index]-v
                part+=value*delta
            xyz.append(part)
        p=convert(np.vstack(xyz))
        assert np.isfinite(p).all()
        err=float(np.linalg.norm(p-raw[source[name]][ids],axis=1).max())
        errors[name]=err
        worst=max(worst,err)
        bv=tree(p,t.tolist())
        objects[name]=bv
        if not name.endswith('_Model'):
            h=pairs(bv,weld)
            if h:hits[name]=len(h)
    raw.close()
    for x,y in itertools.combinations(objects,2):
        count=len(objects[x].overlap(objects[y]))
        if count:hits[x+' / '+y]=count
    total+=sum(hits.values())
    if hits or frame%10==0 or frame==17:print(frame,max(errors.values()),hits,flush=True)
    report['frames'][frame]=dict(max_errors_m=errors,contacts=hits)
    if worst>.001:raise ValueError(str(errors))
report['summary']=dict(meshes=26,samples=158,views=3,contacts=total,max_vertex_error_m=worst,max_weight_error=max(x[2] for x in log['checks']))
print(report['summary'])
with open('Game40/godot.json','w') as out:json.dump(report,out,indent=2)
assert not total and worst<.0001 and report['summary']['max_weight_error']<.0001
