import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

from stitch.original_trim import *
from stitch.refine import silhouette
A={c:np.load(c+'.npy') for c in groups}
os.makedirs('final40',exist_ok=True)
spec={'HOODIE':['CORD','POCKET'],'JACKET':['BINDING','POCKET','left','pull','right'],'CARGO':['POCKET'],'GOWN':['BINDING'],'TEE':[]}
D={}
for cut,(n,b,parts,shoes) in groups.items():
 for k,label in enumerate(parts):
    key='original/'+cut+str(k)
    src=np.load(key+'.npy')
    ids=split_mesh(T[label],len(src))
    D[label]=(spec[cut][k],src,ids)
for f in (map(int,sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else range(17,103)):
 with np.load('final39/%d.npz'%f) as data:P=dict(data)
 hit={}
 for cut,(n,b,parts,shoes) in groups.items():
    if cut=='TEE':continue
    body=tree(P[b],T[b].tolist())
    P[n]=silhouette(P[n],T[n],A[cut],cut,body)
    objects={'body':body,cut:tree(P[n],T[n].tolist())}
    if cut=='CARGO':
        tee=groups['TEE'][0]
        P[tee]=silhouette(P[tee],T[tee],A['TEE'],'TEE',body,objects[cut])
        objects['TEE']=tree(P[tee],T[tee].tolist())
    for k,label in enumerate(parts):
        kind,src,ids=D[label]
        name=cut[0]+str(k)
        v=fit_original(cut,kind,src,ids,P[n],T[n],A[cut]).astype('f')
        P[label]=v
        tt=T[label]
        sb=tree(v,tt.tolist())
        contacts=pairs(sb,tt)
        if contacts:
            import collections
            sub=np.zeros(len(v),int)
            for j,indices in enumerate(ids):sub[indices]=j
            idx=sub[tt[:,0]]
            bad=collections.Counter((int(idx[u]),int(idx[w])) for u,w in contacts)
            hit[name]=[len(contacts),bad.most_common(4)]
        for other,bv in objects.items():
            h=sb.overlap(bv)
            if h:hit[name+'-'+other]=len(h)
        objects[name]=sb
 np.savez('final40/%d.npz'%f,**P)
 print(f,hit,flush=True)

