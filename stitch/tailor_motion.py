# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixed-index clearance fitting for animated cloth meshes, in metres."""
import numpy as np
from .game_fit import tree,pairs

def unit(X):
    return X/np.maximum(np.linalg.norm(X,axis=-1,keepdims=True),1e-10)

def adjacency(t,N):
    a,b=t.ravel(),np.roll(t,1,axis=1).ravel()
    i,j=np.r_[a,b],np.r_[b,a]
    deg=np.maximum(1,np.bincount(i,minlength=N))
    def avg(x):
        if x.ndim==1:return np.bincount(i,x[j],minlength=N)/deg
        return np.stack([np.bincount(i,v[j],minlength=N) for v in x.T],1)/deg[:,None]
    return avg

def smooth_region(mask,avg,steps):
    w=mask.astype(float)
    for i in range(steps):w=np.maximum(w,avg(w)*1.11)
    return np.minimum(w*1.35,1.)

def solve(p,t,body,layout,steps=32,verbose=False):
    N=len(p)
    u,v,g=layout.T
    t=t[g[t].max(1)!=5]
    faces=t.tolist()
    avg=adjacency(t,N)
    def normals():
        a,b,c=p[t].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        ns=np.stack([np.bincount(t.ravel(),np.repeat(v,3),minlength=N) for v in n.T],1)
        ns=unit(ns)
        for _ in range(3):ns=avg(ns)
        return unit(ns)
    for k in range(steps):
        bv=tree(p,faces)
        hits=pairs(bv,faces)
        skin=[a for a,b in bv.overlap(body)]
        if verbose:print(k,len(hits),len(skin),end=' | ')
        if not skin and not hits:break
        contact=np.zeros(N)
        contact[t[skin]]=1
        folds=np.zeros(N)
        if hits:folds[t[np.ravel(hits)]]=1
        region=smooth_region(np.maximum(folds,contact),avg,4)
        if hits:
            w=smooth_region(folds,avg,6)
            for _ in range(11 if k<2 else 5):
                p+=.73*w[:,None]*(avg(p)-p)
        if hits and k>1:
            # Shift the inside of the sleeve down along the armhole,
            # rather than separating the two sides into the avatar.
            w=smooth_region(folds,avg,8)
            upper=np.where(g>1,-np.cos(2*np.pi*v),2*v-1)
            if np.any(g==3):
                p[:,2]+=.006*w*np.clip(2*upper,-1,1)
        if not skin:continue
        ns=normals()
        correction=np.zeros_like(p)
        pressure=np.zeros(N)
        for i in np.flatnonzero(region>.04):
            near,n,_,d=body.find_nearest(p[i])
            signed=np.dot(n,p[i]-near)
            if d>.043:continue
            if signed<.004:
                correction[i]=np.asarray(n)*(.005-signed)
                pressure[i]=min(.012,(.004-signed)*1.1)
        pressure=np.maximum(pressure,.005*contact)
        for _ in range(4):
            pressure=np.maximum(pressure*.87,avg(pressure))
        p+=ns*pressure[:,None]*region[:,None]*.72+.65*correction
        for _ in range(1):
            p+=.10*region[:,None]*(avg(p)-p)
    if verbose:print()
    return p

def gusset(p,t,layout):
    u,v,g=layout.T
    t=t[g[t].max(axis=1)!=5]
    avg=adjacency(t,len(p))
    out=p.copy()
    for part in (3,4):
        if not any(g==part):continue
        idx=np.where(g==part)[0][0]
        seams=np.unique(t[(t==idx).any(axis=1)])
        tip=seams[g[seams]==0][0]
        w=np.zeros(len(p))
        w[tip]=1
        for _ in range(31):w=.3*w+.7*avg(w)
        w/=w.max()
        # Build a wider seam bed over the split between arm and torso.
        sleeve=np.where(g==part)[0]
        count=(u[sleeve]==u[idx]).sum()
        rings=p[sleeve].reshape(-1,count,3)
        axis=unit(rings[min(9,len(rings)-1)].mean(0)-rings[0].mean(0))
        down=unit(axis+np.array([0.,0.,-1.]))
        span=.126 if count>20 else .108
        out+=down*span*w[:,None]**.65
        for _ in range(16):
            out+=.7*np.clip((w**.8)*3,0,1)[:,None]*(avg(out)-out)
    # Keep the shoulder and neck openings out of the underarm relaxation.
    return out


def pull(p,t,layout,body,steps=25,verbose=False,lift=.002):
    # Untwist pinched folds as a whole before pushing them back onto the skin.
    t=t[layout[t,2].max(1)!=5]
    faces=t.tolist()
    avg=adjacency(t,len(p))
    u,v,g=layout.T
    best=1e6
    for j in range(steps):
        bv=tree(p,faces)
        hits=pairs(bv,faces)
        skin=[i for i,l in bv.overlap(body)]
        if verbose:print((len(hits),len(skin)),end='')
        if not hits and not skin:return p
        if len(hits)+len(skin)<best:
            best=len(hits)+len(skin);saved=p.copy()
        if hits and (not skin or j%3==0):
            m=np.zeros(len(p));m[t[np.ravel(hits)]]=1
            w=smooth_region(m,avg,10)
            arm=(g==3)|(g==4)
            ang=np.pi*np.where(arm,2*v,v)
            y=np.where(arm,-np.sin(ang),g*np.sin(ang))
            d=np.stack([.14*np.where(arm,np.sign(g-3.5),np.sign(u)),y,-np.cos(ang)],1)
            for _ in range(4):d=avg(d)
            # Apply the lift over a broader footprint than the smoothing.
            delta=w[:,None]*d
            for _ in range(24):
                p+=.75*w[:,None]*(avg(p)-p)+lift*delta
            continue
        m=np.zeros(len(p));m[t[skin]]=1
        w=smooth_region(m,avg,3)
        adjust=np.zeros_like(p)
        for i in np.where(w>.1)[0]:
            hit,n,_,d=body.find_nearest(p[i])
            depth=np.dot(n,p[i]-hit)
            if d<.07:
                adjust[i]=np.asarray(n)*max(.004*m[i],.005-depth)
        for _ in range(2):adjust=.7*adjust+.3*avg(adjust)
        p+=adjust*1.2
    return saved


def neck_edge(t,layout):
    r,s,g=layout.T
    row=np.where((g==5)&(r==r[g==5].min()))[0]
    seam=np.unique(t[(g[t]==5).any(1)&(g[t]!=5).any(1)])
    seam=seam[g[seam]!=5]
    # Follow the shared edge chain from the left front tip.
    adj={i:set() for i in seam}
    for tri in t[(g[t]==5).sum(1)==1]:
        i,j=tri[g[tri]!=5]
        adj[i].add(j);adj[j].add(i)
    start=next(i for i in np.unique(t[(t==row[0]).any(1)]) if i in adj and len(adj[i])==1)
    chain=[start]
    while len(chain)<len(row):chain.append(next(iter(adj[chain[-1]]-set(chain))))
    return np.array(chain)

def hood(p,layout,chain,reach=.063,lift=.063):
    seam=p[chain]
    mid=len(chain)//2
    right=unit(seam[-1-mid//2]-seam[mid//2])
    back=unit(seam[mid]-.5*(seam[0]+seam[-1]))
    up=unit(np.cross(right,back))
    back=np.cross(up,right)
    basis=np.stack([right,back,up])
    origin=.5*(seam[mid//2]+seam[-1-mid//2])
    local=(seam-origin)@basis.T
    r,s,g=layout.T
    u=r[g==5]
    b=(s[g==5]-.5)*np.pi
    base=local[np.rint(s[g==5]*(len(chain)-1)).astype(int)]
    c=np.cos(b)**2
    # Turn the lower edge back in towards the shoulder blades. Broaden the
    # crown over the back and add shallow tension folds at the two sides.
    crown=c**1.98
    fold=np.sin(13*b+.75*np.sin(5*u))**2*c*(1-c)
    x=base[:,0]*(1-u)+u*.136*np.sin(1.81*b)
    x+=.009*np.sin(np.pi*u)*np.sin(2*b)
    y=base[:,1]+reach*c*np.sin(u*(1.36+1.37*c))-.013*(1-c)*u
    y+=u*c*(1-c)*.135-.034*u*fold
    z=base[:,2]+lift*np.sin(.78*np.pi*u)+.028*u*(1-c)-.193*crown*u**1.82
    z+=.042*crown*u**14+.024*fold*u
    # Round the fold under the edge of the hood instead of tapering to a spike.
    y-=.022*crown*u**6
    z-=.021*crown*u**2+.009*np.cos(8*b)*c*u
    x+=.016*np.sin(3*b)*u
    p[g==5]=origin+np.stack([x,y,z],1)@basis
    return p



