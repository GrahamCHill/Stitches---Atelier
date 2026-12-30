# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender BVH check on the full runtime belt, including keepers and buckle."""
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

def read(file,dtype):
    return np.frombuffer(file.read(int.from_bytes(file.read(4),'little')),dtype).reshape(-1,3)

root=Path('demo') if Path('demo/block0.dat').exists() else Path('godot/live')
import io,zlib
errors=0
for index in range(4):
    stream=io.BytesIO(zlib.decompress((root/f'block{index}.dat').read_bytes()[4:]))
    def skip():
        stream.read(int.from_bytes(stream.read(4),'little'))
    for _ in range(21):skip()
    faces=read(stream,'i').tolist()
    n=len(read(stream,'f'))
    with (root/f'trim{index}.dat').open('rb') as stream:
        for _ in range(12):skip()
        ids=read(stream,'i')
        params=read(stream,'f')
        tris=read(stream,'i').tolist()
    for arg in sys.argv[sys.argv.index('--')+1:]:
        folder=Path(arg)
        steps=32 if '--challenge' in sys.argv else 97
        if arg=='--challenge':continue
        for frame in range(steps):
            x=np.fromfile(folder/f'DRESS_{index}_{frame:03}.bin','f').reshape(-1,3)
            assert len(x)==n
            a,b,c=x[ids].transpose(1,0,2)
            u,v,h=params.T[:,:,None]
            norm=np.cross(b-a,c-a)
            y=a+(b-a)*u+(c-a)*v+norm*h/np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-10)
            cloth=BVHTree.FromPolygons(x.tolist(),faces,all_triangles=True)
            belt=BVHTree.FromPolygons(y.tolist(),tris,all_triangles=True)
            hits=belt.overlap(cloth)
            if hits:
                print("Belt overlap",index,frame,hits[:3])
                errors+=1
        print("Belt checked",folder,index,flush=True)
assert not errors,errors
print("Belt clearance passed")
