# SPDX-License-Identifier: GPL-3.0-or-later
"""Pattern relaxation and unilateral stretch constraints."""
import numpy as np


def limit(sim, surface):
    a,b,_,rest,*_=sim.groups[0]
    a,b=sim.weld.index[a],sim.weld.index[b]
    dynamic=getattr(sim,'dynamic_relax',False)
    target=rest*(1.14 if dynamic else 1.045)
    mobility=np.ones(len(surface))
    # Without the native accelerator use the existing tangential Jacobi
    # projection across all sewn panels once the obi is fitted.
    weight_mask=1. if dynamic else sim.relax_weight
    np.minimum.at(mobility,sim.weld.index,(1-sim.pin)*weight_mask)
    f=sim.relax_faces
    tri=surface[f]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normal=np.zeros_like(surface)
    for col in f.T:np.add.at(normal,col,n)
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1)[:,None])
    start=surface.copy()
    for _ in range(24):
        d=surface[b]-surface[a]
        length=np.linalg.norm(d,axis=1)
        active=length>target
        if not np.any(active):break
        i,j=a[active],b[active]
        move=d[active]*(1-target[active]/length[active])[:,None]
        count=np.bincount(np.r_[i,j],minlength=len(surface))
        weight=.87*mobility[:,None]/np.maximum(2,count)[:,None]
        np.add.at(surface,i,move*weight[i])
        np.add.at(surface,j,-move*weight[j])

        dist=np.einsum("ij,ij->i",surface-start,normal)
        surface-=normal*(dist-np.clip(dist,-.004*sim.scale,.004*sim.scale))[:,None]

def propose(data,sim):
    """Return a revised cut without changing the source or solver."""
    import copy
    from .draft_solver import build
    if data.get('relaxed'):
        raise ValueError("Already relaxed. Undo before trying another fit")
    if data.get("anchors") or any(data.get("brushes",{}).values()):
        raise ValueError("Relax before painting anchors or fabric controls")
    ids=[]
    cache={}
    geom=build(data,data['spacing'],ids,cache)
    if len(ids)!=len(sim.x) or not geom[3]:
        raise ValueError("Settle the current pattern first")
    a,b,_,r,*_=sim.groups[0]
    strain=np.linalg.norm(sim.x[a]-sim.x[b],axis=1)/np.maximum(r,1e-9)-1
    revised=copy.deepcopy(data)
    pieces=revised['pieces']
    if data.get("cut")=="KIMONO":
        # Lift the four matching shoulder seams together. Leave the waist,
        # side widths and hem alone. Do not lengthen the back neck
        # by the full shoulder rise or the facing pulls across the neck.
        k=data['scale']
        flat=np.asarray(geom[0])/k
        mid=(flat[a]+flat[b])*.5
        mask=(mid[:,2]>.15)&(abs(mid[:,0])<.27)
        if not mask.any() or len(pieces)!=4 or any(len(p['points'])!=8 for p in pieces):
            raise ValueError("Restore the four kimono shoulder panels")
        load=float(np.percentile(strain[mask],95))
        amount=k*min(1.,max(0.,(load-.08)/.30))
        if amount<.05*k:raise ValueError("Shoulder strain already low")
        for i,p in enumerate(pieces):
            pts=p['points'][::-1] if i<2 else p['points']
            for index,d in ((1,.055),(4,.065),(5,.09),(3,.026),(6,.055 if i%2 else 0)):
                pts[index][1]+=amount*d
            pts[5][0]+=(-1 if i<2 else 1)*amount*.02
    else:
        # Fit a small symmetric in-plane extension tensor to each piece.
        # The three coefficients predict strain along a unit edge (x,y)
        # as xx*x*x + 2*xy*x*y + yy*y*y. Never shrink a compressed fold.
        xy=np.concatenate([cache[i][1][-1] for i in range(len(pieces))])
        direction=xy[b]-xy[a]
        direction/=np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-9)
        changed=False
        owner=np.asarray(ids)[a]
        for i,p in enumerate(pieces):
            use=owner==i
            x,y=direction[use].T
            response=np.clip(strain[use]-.035,0,.12)
            if not len(x) or np.max(response)<.005:continue
            xx,xy_term,yy=np.linalg.lstsq(np.stack((x*x,2*x*y,y*y),axis=1),response,rcond=None)[0]
            vals,axes=np.linalg.eigh([[xx,xy_term],[xy_term,yy]])
            if vals.max()<.001:continue
            transform=np.eye(2)+(axes*np.clip(vals,0,.045))@axes.T
            center=np.mean(p['points'],axis=0)
            def move(point):
                return (center+transform@(np.asarray(point)-center)).tolist()
            p['points']=[move(v) for v in p['points']]
            p['handles']={key:move(v) for key,v in p['handles'].items()}
            p['lines']=[[kind,move(start),move(end),width] for kind,start,end,width in p['lines']]
            changed=True
        if not changed:raise ValueError("No sustained stretch to relax")
    revised['relaxed']=True
    return revised
