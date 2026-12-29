import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

from stitch.tailor_motion import *
os.makedirs('ready',exist_ok=True)
a=np.load('HOODIE.npy')
chain=neck_edge(T[groups['HOODIE'][0]],a)
for f in range(17,103):
 with np.load('raw%d.npz'%f) as data:P=dict(data)
 errors={}
 for cut in ['CARGO','GOWN','HOODIE','TEE','JACKET']:
    n,b,_,shoes=groups[cut]
    p=np.load('bodyfit/'+cut+str(f)+'.npy')
    body=tree(P[b],T[b].tolist())
    t=T[n]
    p=p.astype(np.float32)
    if cut=='HOODIE':hood(p,a,chain)
    bv=tree(p,t.tolist())
    if cut=='CARGO':cargo=bv
    for j in range(4):
        hits=[len(pairs(bv,t)),len(bv.overlap(body)),len(bv.overlap(cargo)) if cut=='TEE' else 0]
        if not any(hits):break
        if cut=='TEE' and hits[2]:
            lo=(p[:,2]<1.23)
            p[lo,:2]+=.003*unit(p[lo,:2]-np.array([.645,-.042]))
        elif cut=='HOODIE':hood(p,a,chain,.12+.01*j,.074+.005*j)
        else:p=pull(p.astype(float),t,np.load(cut+'.npy'),body,steps=12,lift=.0015+.0005*j).astype(np.float32)
        bv=tree(p,t.tolist())
    if any(hits):errors[cut]=hits
    P[n]=p
    for sh in shoes:
        v=P[sh]
        sb=tree(v,T[sh].tolist())
        r=[len(pairs(sb,T[sh])),len(sb.overlap(body)),len(sb.overlap(bv))]
        if any(r):errors[sh]=r
 np.savez('ready/%d.npz'%f,**P)
 print(f,errors,flush=True)
