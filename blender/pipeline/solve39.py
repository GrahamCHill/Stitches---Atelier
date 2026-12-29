import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

from stitch.tailor_motion import *
import time
os.makedirs('fixed',exist_ok=True)
for f in range(int(sys.argv[-2]),int(sys.argv[-1])):
    start=time.time()
    P=dict(np.load('raw%d.npz'%f))
    results={}
    for cut in ('CARGO','GOWN','TEE','JACKET','HOODIE'):
        n,b,*_=groups[cut]
        t=T[n]
        layout=np.load(cut+'.npy')
        p=P[n].astype(float)
        if cut=='TEE':
            center=np.array([.645,-.042])
            xy=p[:,:2]-center
            p[:,:2]+=.030*xy/np.maximum(.08,np.linalg.norm(xy,axis=1)[:,None])*np.clip((1.24-p[:,2:])/0.13,0,1)
        body=tree(P[b],T[b].tolist())
        p=gusset(p,t,layout)
        p=solve(p,t,body,layout,steps=30)
        faces=t[layout[t,2].max(1)!=5].tolist()
        bv=tree(p,faces)
        results[cut]=[len(pairs(bv,faces)),len(bv.overlap(body))]
        if cut=='CARGO':cargo=bv
        if cut=='TEE':results[cut].append(len(bv.overlap(cargo)))
        np.save('fixed/%s%d'%(cut,f),p)
    print(f,round(time.time()-start,1),{k:v for k,v in results.items() if any(v)},flush=True)
