import sys,json,os,glob,numpy as np
sys.path.insert(0, os.path.abspath("blender"))
from stitch.game_fit import fit,tree,pairs
from mathutils.kdtree import KDTree
os.chdir('frames/game')
groups=json.load(open('groups.json'))
T={}
for file in glob.glob('top*.npz'):
    with np.load(file) as d:T[str(d['name'])]=d['tri'].tolist()
full=T.copy()
for body in {g[1] for g in groups.values()}:
    T[body]=np.array(T[body])[np.load(body+'.npy')].tolist()
for frame in range(int(sys.argv[-2]),int(sys.argv[-1])):
    with np.load('raw%d.npz'%frame) as data:P=dict(data)
    audit={'baseline':{},'self':{},'contacts':{}}
    trees={}
    for cut in ['CARGO','TEE','GOWN','HOODIE','JACKET']:
        o,body,parts,shoes=groups[cut]
        if body not in trees:trees[body]=tree(P[body],T[body])
        p=P[o].copy()
        if cut=='TEE':
            center=np.array([.645,-.042])
            xy=p[:,:2]-center
            p[:,:2]+=.023*xy/np.maximum(.08,np.linalg.norm(xy,axis=1)[:,None])*np.clip((1.24-p[:,2:])/0.13,0,1)
        p,audit['baseline'][cut]=fit(p,T[o],trees[body],trees[groups['CARGO'][0]] if cut=='TEE' else None)
        if parts:
            kd=KDTree(len(p))
            for i,v in enumerate(P[o]):kd.insert(v,i)
            kd.balance()
            delta=p-P[o]
            for part in parts:
                ids=np.fromiter((kd.find(v)[1] for v in P[part]),dtype=int)
                P[part]+=delta[ids]
        P[o]=p
        for key in [o,*parts,*shoes]:
            if key in trees:continue
            bv=trees[key]=tree(P[key],T[key])
            audit['self'][key]=len(pairs(bv,T[key]))
    for body in set(g[1] for g in groups.values()):
        keys=[body]
        for o,b,parts,shoes in groups.values():
            if b==body:keys.extend([o,*parts,*shoes])
        keys=list(dict.fromkeys(keys))
        for i,k in enumerate(keys):
            for other in keys[:i]:
                audit['contacts'][other+' / '+k]=len(trees[k].overlap(trees[other]))
    audit['unmasked']={}
    for body in {g[1] for g in groups.values()}:
        avatar=tree(P[body],full[body])
        for o,b,parts,shoes in groups.values():
            if body==b:
                for key in [o,*parts,*shoes]:audit['unmasked'][key]=len(avatar.overlap(trees[key]))
    np.savez('export%d.npz'%frame,**P)
    with open('checks%d.json'%frame,'w') as out:json.dump(audit,out)
    print(frame,{cut:audit['self'][o] for cut,(o,*_) in groups.items()},flush=True)
