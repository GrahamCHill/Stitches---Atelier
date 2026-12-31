# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit attached trim against the animated body, and the closed belt against the dress."""
import sys
import io
import zlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

def array(file,dtype='i'):
    return np.frombuffer(file.read(int.from_bytes(file.read(4),'little')),dtype)

def mesh(vertices,triangles):
    return BVHTree.FromPolygons(vertices.tolist(),triangles,all_triangles=True)

root=Path('demo') if Path('demo/block0.dat').exists() else Path('godot/live')
args=sys.argv[sys.argv.index('--')+1:]
rate=int(sys.argv[sys.argv.index("--physics-hz")+1]) if "--physics-hz" in sys.argv else 20
steps=1+(31 if '--challenge' in args else 96)*rate//20
folder=Path(args[0])
failed=0
for index in range(4):
    base=io.BytesIO(zlib.decompress((root/f'block{index}.dat').read_bytes()[4:]))
    array(base)
    skin=array(base).reshape(-1,3).tolist()
    array(base)
    with (root/f'trim{index}.dat').open('rb') as stream:
        for style in ('HOODIE','JACKET','CARGO','DRESS'):
            faces=array(base).reshape(-1,3).tolist()
            count=len(array(base))//3
            for _ in range(7 if style=='DRESS' else 4):array(base)
            ids=array(stream).reshape(-1,3)
            params=array(stream,'f').reshape(-1,3)
            tris=array(stream).reshape(-1,3).tolist()
            array(stream)
            if '--cut' in args and style!=args[args.index('--cut')+1]:continue
            for frame in range(steps):
                x=np.fromfile(folder/f'{style}_{index}_{frame:03}.bin','f').reshape(-1,3)[:count]
                body=np.fromfile(folder/f'body_{index}_{frame:03}.pose','f').reshape(-1,3)
                a,b,c=x[ids].transpose(1,0,2)
                u,v,h=params.T[:,:,None]
                norm=np.cross(b-a,c-a)
                y=a+(b-a)*u+(c-a)*v+norm*h/np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-10)
                assert np.isfinite(y).all()
                trim=mesh(y,tris)
                hits=trim.overlap(mesh(body,skin))
                belt=trim.overlap(mesh(x,faces)) if style=='DRESS' else []
                if hits or belt:
                    failed+=1
                    print('TRIM HIT',index,style,frame,hits[:2],belt[:2])
            print('Trim checked',index,style,steps,flush=True)
assert failed==0,failed
print('Verified trim clearance')
