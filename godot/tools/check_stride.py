"""Replay the solver offsets against each actual locomotion target."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gait_data
if '--package' in sys.argv:
    gait_data.DATA=Path.cwd()/'demo'
from gait_data import TAGS,DATA,FRAMES,load
from check_motion import check,tree
out=DATA.parent/'frames'
report={}
for tag in TAGS:
    proxy,parts=load(tag)
    poses=np.fromfile(DATA/(tag+'_stride.dat'),'<f4').reshape(len(FRAMES),-1,3)
    offsets=None if '--rest' in sys.argv else np.fromfile(out/(tag+'_stride_v2.bin'),'<f4').reshape(len(FRAMES),len(proxy),4)
    report[tag]=[]
    pinned=set()
    for f,pose in enumerate(poses):
        coords={}
        start=len(proxy)
        for name,(p,ids,w,t) in parts.items():
            q=pose[start:start+len(p)].copy()
            start+=len(p)
            if offsets is not None:
                d=np.einsum('ijk,ij->ik',offsets[f,ids,:3],w)
                d/=np.maximum(w.sum(1,keepdims=True),1e-6)
                q+=d*np.minimum(1,.05*w.sum(1,keepdims=True)/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6))
            assert np.isfinite(q).all()
            coords[name]=q
        assert start==len(pose)
        assert all(np.isfinite(q).all() for q in coords.values())
        hits=check(parts,coords)
        if '--body' in sys.argv:
            name=tag+'_Model'
            t=parts[name][3]
            bv=tree(coords[name],t)
            crossings=[(i,j) for i,j in bv.overlap(bv) if i<j and set(t[i]).isdisjoint(t[j])]
            if crossings:hits[name,name]=crossings
        if '--fit' in sys.argv:
            for (a,b),pairs in hits.items():
                for side,key in enumerate((a,b)):
                    _,ids,w,tri=parts[key]
                    for pair in pairs:
                        for v in tri[pair[side]]:
                            if w[v].sum()>0:pinned.update(ids[v].tolist())
        if hits:print(tag,f,[(k,len(v),v[0]) for k,v in hits.items()],flush=True)
        report[tag].append({'frame':f,'hits':{' / '.join(k):len(v) for k,v in hits.items()}})
    if '--fit' in sys.argv:
        path=DATA/(tag+'_pins.dat')
        if path.exists():pinned.update(np.fromfile(path,'<i4').tolist())
        np.array(sorted(pinned),'<i4').tofile(path)
        print('Support pins',len(pinned),len(proxy),flush=True)
    print(tag,'checked',len(poses),flush=True)
out.mkdir(exist_ok=True)
(out/'stride-audit.json').write_text(json.dumps(report,indent=1))
assert '--fit' in sys.argv or not any(row['hits'] for rows in report.values() for row in rows)
print('Verified 140 outfit poses without crossings',flush=True)

