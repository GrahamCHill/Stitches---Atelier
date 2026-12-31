# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit the Godot runtime output against the original animated triangles."""
import sys, zlib, io
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'blender')
from stitch.surface_check import audit

rate=int(sys.argv[sys.argv.index("--physics-hz")+1]) if "--physics-hz" in sys.argv else 20
folder = Path(sys.argv[sys.argv.index('--')+1])
cuts = sys.argv[sys.argv.index('--')+2:] or ['CARGO','DRESS','HOODIE','JACKET']
if cuts==['--challenge']: cuts += ['HOODIE','JACKET','CARGO','DRESS']
errors = 0
for idx,h in enumerate([1.81,1.68,1.87,1.60]):
    project = Path('demo') if Path('demo/block0.dat').exists() else Path('godot/live')
    stream = io.BytesIO(zlib.decompress((project/f'block{idx}.dat').read_bytes()[4:]))

    def read(dtype='<i4'):
        size = int.from_bytes(stream.read(4),'little')
        return np.frombuffer(stream.read(size), dtype=dtype)

    def track():
        f = read().reshape(-1,3).tolist()
        x = read('<f4').reshape(-1,3)
        return f,x[:,[0,2,1]]*[1,-1,1]

    joints = read('<f4').reshape(13,3)
    bf,rest = track()
    for cut in ('HOODIE','JACKET','CARGO','DRESS'):
        faces,base = track()
        if cut == 'DRESS':
            for _ in range(3): read()
        ids,uv,reverse,trim = (read() for _ in range(4))
        assert np.array_equal(ids[reverse].reshape(-1,3)[:,::-1],faces)
        if cut not in cuts: continue
        belt = abs(base[:,2]/h-.61)<.022
        for i in range(1+(31 if "--challenge" in cuts else 96)*rate//20):
            body = np.fromfile(folder/f'body_{idx}_{i:03}.pose','<f4').reshape(-1,3)[:,[0,2,1]]*[1,-1,1]
            assert body.shape==rest.shape and np.isfinite(body).all()
            tree = BVHTree.FromPolygons(body.tolist(),bf,all_triangles=True)
            v = np.fromfile(folder/f'{cut}_{idx}_{i:03}.bin','<f4').reshape(-1,3)
            assert np.isfinite(v).all() and len(v)==len(base)+2*(cut=='CARGO')
            v = v[:,[0,2,1]]*[1,-1,1]
            x = v[:len(base)]
            pts = [Vector(a) for a in x]
            hits,folds,gaps = audit(pts,faces,tree)
            extra = []
            bad = len(hits)+len(folds)+int(min(gaps)<=0)
            if cut == 'CARGO':
                cloth = BVHTree.FromPolygons(pts,faces,all_triangles=True)
                for j,center in enumerate(v[-2:]):
                    gap = min(t.find_nearest(Vector(center))[3] for t in (cloth,tree))-.006*h/1.81
                    k = len(x)-676+j*338
                    front = x[k:k+169]
                    rear = x[k+169:k+338]
                    hull = [list(np.subtract(f,k)) for f in faces[-1296+j*648:][:648]]
                    for a in range(156,168):
                        hull.extend([(a,a+1,a+169),(a+169,a+1,a+170)])
                    sealed = BVHTree.FromPolygons(x[k:k+338].tolist(),hull,all_triangles=True)
                    ray = Vector((.56,.32,.78)).normalized()
                    origin = Vector(center)
                    n = 0
                    for _ in range(30):
                        p = sealed.ray_cast(origin,ray)[0]
                        if p is None: break
                        n += 1
                        origin = p+ray*.000001
                    bad += int(gap<=0 or n%2==0)
                    extra.extend([gap*1000,n%2,np.linalg.norm(front[6]-base[k+6])*1000])
            elif cut=='DRESS':
                extra = [np.max(np.array(gaps)[belt])*1000,
                         np.mean(np.array(gaps)[belt])*1000]
            errors += bad
            if bad:
                print('LOC',cut,idx,i,[(a,x[faces[a]].mean(0).round(3)) for a,b in (hits+folds)[:1]])
            print('QA',idx,cut,i,len(hits),len(folds),round(min(gaps)*1000,4),bad,*[round(float(e),4) for e in extra],flush=True)
assert not errors, errors

print("Verified block geometry")
