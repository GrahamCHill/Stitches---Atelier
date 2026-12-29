# SPDX-License-Identifier: GPL-3.0-or-later
"""Shape hems, necklines and a dropped hood without changing the input indices."""
import numpy as np
from .tailor_motion import unit,adjacency,neck_edge
from .game_fit import tree,pairs


def silhouette(p,t,a,cut,body,layer=None):
    if cut not in ('TEE','JACKET','HOODIE','GOWN'):return p
    u,v,g=a.T
    old=p.copy()
    q=p.astype(float)
    if cut!='GOWN':
        # Rank rows from the stitched hem. v alone is constant below the armhole.
        row=np.full(len(p),999,int)
        for part in (-1,0,1):
            for col in np.unique(u[g==part]):
                ids=np.where((g==part)&(u==col))[0]
                copies=2 if cut=='JACKET' and part==-1 and col==0 else 1
                row[ids]=np.arange(len(ids))//copies
        hem=np.where(row==0)[0]
        center=q[hem].mean(0)
        d=q[:,:2]-center[:2]
        theta=np.arctan2(d[:,1],d[:,0])
        w=np.clip(1-row/15,0,1)**2
        band=np.clip((5.5-row)/2.,0,1)
        ripple=np.cos(11*theta+.21*row)+.36*np.sin(19*theta-.22*row)
        gather=np.exp(-((row-6.4)/3.8)**2)
        radius=(-.009 if cut=='HOODIE' else -.005)*band
        radius+=gather*(.005+.003*ripple)+w*.0018*np.sin(6*theta)
        if cut=='TEE':
            radius*=.68
        q[:,:2]+=radius[:,None]*unit(d)
        q[:,2]+=w*(.004*np.sin(3*theta)+.0025*np.cos(5*theta)-.009)
        # Let the back hang a little longer. Preserve the jacket's rail.
        q[:,2]-=.009*np.maximum(0,np.sin(theta))*w
    avg=adjacency(t,len(p))
    neckline=(v>.999)&(abs(u)<=.33)&(abs(g)<=1)
    if cut!='HOODIE':
        # Ease scalloped shoulder junctions and roll the neck edge out slightly.
        right=(u>0)&neckline&(g==0)
        left=(u<0)&neckline&(g==0)
        if right.any() and left.any():
            center=.5*(q[right].mean(0)+q[left].mean(0))
            out=unit((q-center)*[1,1,0])
            q[neckline]+=.0028*out[neckline]
            q[neckline,2]+=.004
            for _ in range(2):
                q[neckline,2]=.72*q[neckline,2]+.28*avg(q)[neckline,2]
    else:
        hood=g==5
        k=u[hood]
        phi=(v[hood]-.5)*np.pi
        spread=np.sin(phi)**2
        center=q[neckline].mean(0)
        base=q[hood]
        base[:,2]-=k*(.042*spread+.013*np.cos(phi)**2)
        base[:,0]+=.016*k*np.sin(2*phi)
        base[:,1]+=.008*k*np.sin(8*phi+k*4)*np.cos(phi)**2
        base[:,1]-=.011*k*spread
        base[:,2]+=.006*np.sin(4*phi+3*k)*k
        q[hood]=base
    # Always assess the whole, triangulated result, including the hood and hem.
    for factor in (1,.82,.6,.4,.2):
        fit=(old+factor*(q-old)).astype('f')
        bv=tree(fit,t.tolist())
        if not bv.overlap(body) and (layer is None or not bv.overlap(layer)) and not pairs(bv,t):
            return fold_opening(fit,t,a,body) if cut=='HOODIE' else fit
    return fold_opening(old,t,a,body) if cut=='HOODIE' else old


def fold_opening(p,t,a,body):
    """Shape the front edges independently of the fabric hanging behind the neck."""
    grid = a[:,2] == 5
    r,s,_ = a[grid].T
    side = np.minimum(s,1-s)
    points = p[grid].astype(float)
    edge = points.reshape(len(np.unique(r)), -1, 3)
    middle = (edge[:,0]+edge[:,-1])/2
    right = unit(edge[:,-1]-edge[:,0])
    across = right[np.searchsorted(np.unique(r),r)]
    origin = middle[np.searchsorted(np.unique(r),r)]
    front = np.clip(1-side*3.1,0,1)
    # Draw in the open ends, lower the stand and ease the two shoulder peaks.
    pull = (1-np.exp(-10*r))*(.74*front**3+.19*front)
    points -= across * (pull*np.sum((points-origin)*across,1))[:,None]
    points[:,2] -= (.032*front+.019*np.exp(-((side-.185)/.09)**2))*r
    points[:,1] += .011*front*r
    for amount in (1.,.8,.6,.4):
        result=p.copy()
        result[grid]+=amount*(points-p[grid])
        result=close_throat(result,t,a)
        bv=tree(result,t.tolist())
        if not bv.overlap(body) and not pairs(bv,t):
            return result
    return p

def close_throat(p,t,a):
    # Maintain a narrow slit along both bound edges without welding a single
    # vertex or introducing a seam across the original opening.
    g=a[:,2]==5
    seam=neck_edge(t,a)
    ids=np.flatnonzero(g).reshape(-1,len(seam))
    pairs=np.vstack([seam[[0,-1]],ids[:,[0,-1]]])
    center=p[pairs].mean(1)
    axis=unit(p[pairs[:,1]]-p[pairs[:,0]])
    offset=axis*.00105
    p[pairs[:,0]]=center-offset
    p[pairs[:,1]]=center+offset
    return p
