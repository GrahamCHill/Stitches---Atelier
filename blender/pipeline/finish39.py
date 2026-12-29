import sys,os,numpy as np,glob,json
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import tree,pairs
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri']

from stitch.tailor_motion import *
os.makedirs('bodyfit',exist_ok=True)
for f in range(int(sys.argv[-2]),int(sys.argv[-1])):
 P=dict(np.load('raw%d.npz'%f))
 fails={}
 for cut,(n,b,*_) in groups.items():
    a=np.load(cut+'.npy')
    t=T[n];t=t[a[t,2].max(1)!=5]
    body=tree(P[b],T[b].tolist())
    p=np.load('fixed/'+cut+str(f)+'.npy')
    for lift in [.003,.002,.001,.0036,.0015,.0024,.0005]:
        p=pull(p,t,a,body,steps=26,lift=lift)
        bv=tree(p,t.tolist())
        score=len(pairs(bv,t)),len(body.overlap(bv))
        if sum(score)==0:break
    if any(score):fails[cut]=score
    np.save('bodyfit/'+cut+str(f),p)
 print(f,fails,flush=True)
