"""Audit the exact linear skin inputs or an engine trace with Blender BVHs."""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
import sys
root=Path(__file__).resolve().parents[2]/'godot'
app=root/'live'
if '--package' in sys.argv:
    root=Path.cwd()
    app=root/'demo'
file=(app/'footwear.dat').open('rb')
trace=(root/'frames/footwear.bin').open('rb') if '--trace' in sys.argv else None
def n():return int.from_bytes(file.read(4),'little')
def block(dtype='<f4'):return np.frombuffer(file.read(n()),dtype)
fails={}
for person in range(2):
    bones=n()
    poses=np.array([[block().reshape(3,4) for b in range(bones)] for f in range(35)])
    parts=[]
    for k in range(14):
        p=block().reshape(-1,3)
        normal=block()
        w=block().reshape(-1,4,2)
        faces=[]
        for _ in range(n()):
            block()
            faces.extend(block('<i4').reshape(-1,3).tolist())
        parts.append((p,w,faces))
    for f,pose in enumerate(poses):
        trees=[]
        for k,(p,w,faces) in enumerate(parts):
            if trace:
                q=np.frombuffer(trace.read(p.size*4),'<f4').reshape(-1,3)
            else:
                skin=np.einsum('ni,nijk->njk',w[:,:,1],pose[w[:,:,0].astype(int)])
                q=np.einsum('ijk,ik->ij',skin[:,:,:3],p)+skin[:,:,3]
            assert np.isfinite(q).all()
            tree=BVHTree.FromPolygons(q.tolist(),faces,all_triangles=True)
            for a in range(k):
                if a>=2 and (a-2)//2!=(k-2)//2:continue
                hits=tree.overlap(trees[a])
                if hits:
                    key=(person,a,k)
                    if key not in fails:print(key,f,len(hits),flush=True)
                    fails[key]=fails.get(key,0)+1
            trees.append(tree)
if trace:assert not trace.read(1)
print('70 poses, 840 shoe frames',fails,flush=True)
assert not fails

