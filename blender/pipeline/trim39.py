import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

from stitch.trim_fit import *
A={c:np.load(c+'.npy') for c in groups}
os.makedirs('final39',exist_ok=True)
faces={}
mats={}
uv={}
for f in (map(int,sys.argv[sys.argv.index('--')+1:]) if '--' in sys.argv else range(17,103)):
 with np.load('ready/%d.npz'%f) as data:P=dict(data)
 hit={}
 for cut,(n,b,parts,shoes) in groups.items():
    if cut=='TEE':continue
    body=tree(P[b],T[b].tolist())
    if cut=='CARGO':
        hem(P[n],A[cut])
        tee=groups['TEE'][0]
        untuck(P[tee],T[tee],body,tree(P[n],T[n].tolist()))
    for sh in shoes:footwear(P[sh])
    panels=attachments(cut,P[n],T[n],A[cut])
    assert len(parts)==len(panels)
    objects={b:body,n:tree(P[n],T[n].tolist())}
    if cut=='CARGO':objects[tee]=tree(P[tee],T[tee].tolist())
    for label,panel in zip(parts,panels):
        P[label],tt,m,tex=panel.result()
        if label in faces:
            assert np.array_equal(faces[label],tt) and np.array_equal(mats[label],m)
        faces[label]=tt
        mats[label]=m
        uv[label]=tex
        sb=tree(P[label],tt.tolist())
        contacts=len(pairs(sb,tt))
        if contacts:hit[label]=contacts
        for k,ob in objects.items():
            count=len(sb.overlap(ob))
            if count:hit[(label,k)]=count
        objects[label]=sb
 np.savez('final39/%d.npz'%f,**P)
 print(f,hit,flush=True)
np.savez('faces39.npz',**faces)
np.savez('mats39.npz',**mats)
np.savez('uv39.npz',**uv)

