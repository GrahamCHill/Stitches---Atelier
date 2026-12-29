"""Replay live GPU inputs in Blender and check indexed triangles on every simulation tick."""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from itertools import combinations
from collections import Counter
import json,os

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/'godot/live'
OUT=ROOT/'godot/frames/live41'
TAGS=['HOODIE','JACKET','CARGO','GOWN']

def load(tag):
    parts={}
    with (DATA/(tag+'.dat')).open('rb') as f:
        def n():return int.from_bytes(f.read(4),'little')
        def arr(cols=1,dtype='<f4'):
            return np.frombuffer(f.read(n()),dtype).reshape(-1,cols)
        proxies=arr(8)
        edges=arr(2,'<i4')
        for i in range(n()):
            name=f.read(n()).decode()
            p,normal,ids,w=arr(3),arr(3),arr(4).astype(int),arr(4)
            tris=[]
            for k in range(n()):
                arr(4)
                tris.append(arr(3,'<i4'))
            parts[name]=(p,ids,w,np.concatenate(tris).tolist())
        assert not f.read()
    return len(proxies),parts

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def deform(part,state,offset):
    """Mirror fabric.gdshader in model space. Rigid camera rotations preserve intersections."""
    p,ids,w,_=part
    jump,bend,turn,twist=state
    x,h,z=p.T
    knee=smooth(.08,.49,h)*(1-smooth(.49,.98,h))
    hip=smooth(.09,1,h)
    upper=smooth(.72,1.24,h)
    z=z+bend*(.165*knee-.1*hip)
    y=h-bend*.245*hip
    lean=bend*.32*upper
    cy,cz=.94-.245*bend,-.1*bend
    y,z=cy+(y-cy)*np.cos(lean)-(z-cz)*np.sin(lean),cz+(y-cy)*np.sin(lean)+(z-cz)*np.cos(lean)
    a=turn+twist*upper
    q=np.column_stack([x*np.cos(a)-z*np.sin(a),y+jump,x*np.sin(a)+z*np.cos(a)])
    budget=w.sum(axis=1,keepdims=True)
    d=np.einsum('ijk,ij->ik',offset[ids],w)/np.maximum(budget,1e-6)
    q+=d*np.minimum(1,.05*budget/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6))
    assert np.isfinite(q).all()
    return q

def tree(p,t):
    return BVHTree.FromPolygons(p.tolist(),t,all_triangles=True)

def check(parts,coords):
    bvs={name:tree(coords[name],part[3]) for name,part in parts.items()}
    hits={}
    for a,b in combinations(parts,2):
        overlap=bvs[a].overlap(bvs[b])
        if overlap:hits[a,b]=overlap
    for a,bv in bvs.items():
        if a.endswith('_Model'):continue
        t=parts[a][3]
        overlap=[(i,j) for i,j in bv.overlap(bv) if i<j and set(t[i]).isdisjoint(t[j])]
        if overlap:hits[a,a]=overlap
    return hits

def run():
    outfits={tag:load(tag) for tag in TAGS}
    width=1+sum(n for n,_ in outfits.values())
    trace=np.fromfile(OUT/'motion.bin','<f4').reshape(360,width,4)
    start=1
    suffix=os.getenv('CHECK_TAG','')
    if suffix and suffix not in TAGS:raise ValueError(suffix)
    report={}
    all_hits={}
    for tag,(n,parts) in outfits.items():
        data=trace[:,start:start+n,:3]
        start+=n
        if suffix and tag!=suffix:continue
        totals=Counter()
        rows=[]
        for frame in range(360):
            q={name:deform(part,trace[frame,0],data[frame]) for name,part in parts.items()}
            hits=check(parts,q)
            counts={' / '.join(k):len(v) for k,v in hits.items()}
            totals.update(counts)
            for (a,b),hit in hits.items():
                all_hits.setdefault(a+' / '+b,{}).setdefault(frame,hit)
            rows.append(dict(step=frame,action=('jump','crouch','turn')[frame//120],intersections=counts))
        report[tag]=dict(triangles={key:len(val[3]) for key,val in parts.items()},frames=rows)
        print(tag,len(rows),sum(bool(r['intersections']) for r in rows),dict(totals),flush=True)
    (OUT/('triangles'+suffix+'.json')).write_text(json.dumps(all_hits))
    (OUT/('intersections'+suffix+'.json')).write_text(json.dumps(report,indent=1))
    if any(r['intersections'] for v in report.values() for r in v['frames']):
        raise RuntimeError('Triangle intersections found')

if __name__=='__main__':run()
