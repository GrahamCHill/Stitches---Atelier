"""Relax only crossed mannequin triangles. Preserve vertex order and all faces."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gait_data import DATA,TAGS,FRAMES,load
from check_motion import tree
sys.path.insert(0,str(DATA.parents[1]/'blender/examples'))
import stride
for tag in (['HOODIE'] if '--hoodie' in sys.argv else TAGS):
    proxies,parts=load(tag)
    source=DATA/(tag+'_stride.dat')
    poses=np.fromfile(source,'<f4').reshape(len(FRAMES),-1,3)
    first=len(proxies)
    for name,(p,_,_,t) in parts.items():
        if name.endswith('_Model'):break
        first+=len(p)
    tris=np.array(t)
    edges=np.unique(np.concatenate([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]]),axis=0)
    neighbors=[set() for _ in p]
    for a,b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    adj=[np.array(list(s)) for s in neighbors]
    faces=[set(f) for f in t]
    if tag=='HOODIE':
        rest=np.array(stride.load('asian-male','maxmuscle-averageweight',.56,1.83)[0])
    for index,pose in enumerate(poses):
        q=pose[first:first+len(p)]
        if tag=='HOODIE':
            for side in [-1,1]:
                x=side*rest[:,0]
                hand=x>.53
                a=rest[hand].mean(0)
                b=q[hand].mean(0)
                u,_,v=np.linalg.svd((rest[hand]-a).T@(q[hand]-b))
                rot=u@v
                if np.linalg.det(rot)<0:
                    u[:,-1]*=-1
                    rot=u@v
                w=np.clip((x-.48)/.065,0,1)[:,None]
                q+=w*((rest-a)@rot+b-q)
        orig=q.copy()
        def crossings(x):
            bv=tree(x,t)
            return [(a,b) for a,b in bv.overlap(bv) if a<b and faces[a].isdisjoint(faces[b])]
        hits=crossings(q)
        if not hits:continue
        for step in range(14):
            ids=np.unique(tris[np.ravel(hits)])
            ring=set(ids)
            for _ in range(1+step//5):
                ring.update(j for i in list(ring) for j in neighbors[i])
            v=np.array(list(ring))
            for _ in range(3):
                q[v]=q[v]*.4+np.array([q[adj[i]].mean(0) for i in v])*.6
            hits=crossings(q)
            if not hits:break
        print(tag,index,len(hits),round(float(np.linalg.norm(q-orig,axis=1).max())*1000,2),flush=True)
    poses.tofile(source)

