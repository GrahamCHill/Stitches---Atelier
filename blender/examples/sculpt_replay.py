# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the same sculpt field on saved, moving kimono surfaces, without bpy."""
from pathlib import Path
import sys
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender/stitch'))
from sculpt_field import Field

def candidates(a,b,same):
    """Sweep triangle AABBs along the vertical axis."""
    lo,hi=a.min(1),a.max(1)
    low,high=b.min(1),b.max(1)
    order=low[:,2].argsort()
    starts=low[order,2].searchsorted(lo[:,2]-(high-low)[:,2].max()-1e-8)
    ends=low[order,2].searchsorted(hi[:,2]+1e-8)
    i=np.repeat(np.arange(len(a)),ends-starts)
    j=order[np.arange(len(i))+np.repeat(starts-(ends-starts).cumsum()+ends-starts,ends-starts)]
    valid=i<j if same else np.ones(len(i),dtype=bool)
    for axis in (0,1,2):
        valid&=(lo[i,axis]<=high[j,axis])&(low[j,axis]<=hi[i,axis])
        i,j=i[valid],j[valid]
        valid=np.ones(len(i),dtype=bool)
    return i,j


def intersections(x,faces,body=None):
    a=x[faces]
    b=a if body is None else body
    i,j=candidates(a,b,body is None)
    if body is None:
        adjacent=(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))
        i,j=i[~adjacent],j[~adjacent]
    # Separating-axis test, including in-plane edge normals for coplanar pairs.
    l,r=a[i],b[j]
    e,f=np.roll(l,1,axis=1)-l,np.roll(r,1,axis=1)-r
    n,m=np.cross(e[:,0],e[:,1]),np.cross(f[:,0],f[:,1])
    axes=[n,m]+[np.cross(e[:,p],f[:,q]) for p in range(3) for q in range(3)]
    axes.extend(np.cross(norm,edges[:,p]) for norm,edges in ((n,e),(m,f)) for p in range(3))
    keep=np.ones(len(i),dtype=bool)
    for axis in axes:
        a1=np.einsum('nij,nj->ni',l,axis)
        b1=np.einsum('nij,nj->ni',r,axis)
        tol=1e-10*np.linalg.norm(axis,axis=1)
        keep&=(a1.min(1)<=b1.max(1)+tol)&(b1.min(1)<=a1.max(1)+tol)
    return i[keep],j[keep]


def dab(field,x,px,pz,radius):
    # Orthographic front ray against the current surface.
    points=field.deform(x)
    a,b,c=points[field.tris].transpose(1,0,2)
    e,f=b-a,c-a
    det=e[:,0]*f[:,2]-e[:,2]*f[:,0]
    det[abs(det)<1e-14]=np.nan
    s=((px-a[:,0])*f[:,2]-(pz-a[:,2])*f[:,0])/det
    t=((pz-a[:,2])*e[:,0]-(px-a[:,0])*e[:,2])/det
    hits=np.flatnonzero((s>=0)&(t>=0)&(s+t<=1))
    if not len(hits):raise ValueError((px,pz))
    y=a[:,1]+e[:,1]*s+f[:,1]*t
    face=hits[y[hits].argmin()]
    normal=np.cross(e[face],f[face])
    field.dab(x,points,(px,y[face],pz),normal/np.linalg.norm(normal),face,[0,1,0],radius)


def main():
    src=root/'frames/kimotion'
    out=root/'frames/sculpt-replay'
    out.mkdir(exist_ok=True)
    base=np.load(src/'base.npz')
    faces=base['faces'].astype(int)
    field=Field(faces)
    rest=np.load(src/'001.npz')['x'].astype(float)
    index=0
    for sign in (1,-1):
        for start,end in [((.094,.075),(.203,.17)),((.137,.04),(.234,.123)),((.225,.035),(.284,.065))]:
            for px,pz in np.linspace(start,end,13):
                cursor=(sign*px+.0001,pz+1.2947,.035)
                dab(field,rest,*cursor)
                if index%2==0:
                    np.savez(out/f'dab{index//2:02}.npz',x=field.deform(rest),cursor=cursor)
                index+=1
    amplitude=np.linalg.norm(field.deform(rest)-rest,axis=1)
    print('Edited vertices',len(field.indices),'peak mm',amplitude.max()*1000,flush=True)
    assert len(field.indices) and amplitude.max()>.005
    report=[]
    for frame in range(1,104):
        data=np.load(src/f'{frame:03}.npz')
        x=data['x'].astype(float)
        current=field.deform(x).astype('f').astype(float)
        delta=np.linalg.norm(current-x,axis=1)
        assert np.allclose(delta,amplitude,atol=2e-6)
        body=data['body'].astype(float)
        i,j=intersections(current,faces,body[base['body']])
        k,l=intersections(current,faces)
        if len(i)+len(k):print(frame,'body',i[:8],'self',k[:8],l[:8],flush=True)
        report.append([frame,len(i),len(k),len(field.indices),round(delta.max()*1e6)])
        np.savez(out/f'{frame:03}.npz',x=current,body=body)
    np.savetxt(out/'audit.csv',report,fmt='%d',delimiter=',',comments='',
               header='frame,body_intersections,self_intersections,sculpt_vertices,max_offset_um')
    assert not np.asarray(report)[:,1:3].any()
    print('103 frames passed')

if __name__=='__main__':main()
