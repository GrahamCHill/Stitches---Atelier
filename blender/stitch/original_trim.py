# SPDX-License-Identifier: GPL-3.0-or-later
"""Fit the individual islands of original garment accessories. No new faces."""
import numpy as np
from .trim_fit import Surface, front
from .tailor_motion import unit


def split_mesh(t, count):
    """Connected components, in original vertex order. Includes all tiny parts."""
    parent = np.arange(count)
    i = t.ravel()
    j = np.roll(t, 1, 1).ravel()
    while True:
        prev = parent.copy()
        np.minimum.at(parent, i, prev[j])
        np.minimum.at(parent, j, prev[i])
        parent = parent[parent]
        if np.array_equal(prev, parent):
            break
    return [np.flatnonzero(parent == root) for root in np.unique(parent)]


def smooth(points, passes=3):
    a = points.copy()
    for _ in range(passes):
        a[1:-1] = .5*a[1:-1] + .25*(a[2:]+a[:-2])
    return a


def guide(surface, x, z, clearance=.004):
    # Sample one smooth depth field for both sides of each fabric panel.
    x0,x1=x.min(),x.max()
    z0,z1=z.min(),z.max()
    U,V=np.meshgrid(np.linspace(x0,x1,19),np.linspace(z0,z1,19))
    depth=surface.depth(U,V)
    # Limit slopes across an occluded ray or a sharp compression crease.
    for _ in range(10):
        q=np.pad(depth,1,mode='edge')
        depth=np.minimum(depth,np.minimum(q[1:-1,2:],q[1:-1,:-2])+(x1-x0)*.09)
        depth=np.minimum(depth,np.minimum(q[2:,1:-1],q[:-2,1:-1])+(z1-z0)*.07)
    for _ in range(5):
        roll=np.pad(depth,1,mode='edge')
        depth=np.minimum(depth,(roll[1:-1,2:]+roll[1:-1,:-2]+roll[2:,1:-1]+roll[:-2,1:-1])*.25)
    u=np.clip((x-x0)*18/(x1-x0),0,17.99999)
    v=np.clip((z-z0)*18/(z1-z0),0,17.99999)
    i=u.astype(int)
    j=v.astype(int)
    return ((j+1-v)*((i+1-u)*depth[j,i]+(u-i)*depth[j,i+1])
            +(v-j)*((i+1-u)*depth[j+1,i]+(u-i)*depth[j+1,i+1]))-clearance


def follow_wire(wire, path, axis, reverse=False, closed=False):
    """Parallel sections along an existing seam, retaining each wire radius."""
    sections=wire.reshape(len(path),-1,3)
    offsets=sections-sections.mean(1,keepdims=True)
    radius=np.linalg.norm(offsets,axis=2)
    vec=np.roll(path,-1,0)-np.roll(path,1,0)
    if not closed:
        vec[0]=path[1]-path[0]
        vec[-1]=path[-1]-path[-2]
    b=unit(np.cross(vec,axis))
    a=unit(np.cross(b,vec))
    theta=np.arange(sections.shape[1])*2*np.pi/sections.shape[1]
    return (path[:,None]+radius[:,:,None]*(np.cos(theta)[None,:,None]*a[:,None]
            +np.sin(theta)[None,:,None]*b[:,None])).reshape(-1,3)


def pockets(src,ids,cut,p,t,a):
    dst=src.copy()
    cargo=cut=='CARGO'
    jacket=cut=='JACKET'
    nr,nc=(12,15) if jacket else (13,19)
    count=len(ids) if not cargo else len(ids)//2
    if not cargo:
        surface,line=front(p,t,a,jacket)
    for side in ((-1,1) if cut!='HOODIE' else (0,)):
        if cargo:
            leg=a[:,2]==(6 if side<0 else 7)
            rows=len(np.unique(a[leg,0]))
            r=p[leg].reshape(rows,-1,3)
            c=r.mean(1)
            lo,hi=round(rows*.1),round(rows*.33)
            out=(r[lo:hi,round(r.shape[1]*11/48)]-c[lo:hi]).mean(0)
            surface=Surface(p,t[leg[t].all(1)],c[round(.22*rows)],unit(c[lo]-c[hi]),out)
        section=ids[(count if side>0 and cargo else 5 if side>0 else 0):]
        if cargo:
            # Recover coordinates along the thigh from the original drafting plane.
            x=(src[:,0]-.115*side)*.626 + .78*side*src[:,1]
            x*=.78
            z=(src[:,2]+.392)*.83
        elif jacket:
            x=src[:,0]*.88
            z=src[:,2]-src[section[0],2].min()+line[-1,2]-.153
        else:
            x=src[:,0]*.716
            z=(src[:,2]-src[section[0],2].min())*.80+.051
        if side:
            flap_ids=section[3 if jacket else 5].reshape(-1,2*nc)
            z[flap_ids]=z[flap_ids].mean(1)[:,None]
        local=np.stack((x,np.zeros_like(x),z),1)
        block=section[:11 if cargo else 5]
        pick=np.concatenate(block)
        local[pick,1]=guide(surface,x[pick],z[pick],.0068 if not side else .005)
        for flap in range(1 if side==0 else 2):
            base=(3 if jacket else 5)*flap
            rows=6 if flap and jacket else nr
            panel=block[base].reshape(rows,2*nc)
            face,lining=panel[:,:nc],panel[:,nc:][:,::-1]
            u=np.linspace(-1,1,nc)
            v=np.linspace(0,1,rows)[:,None]
            lift=.0025+(.002 if jacket else .0045)*(1-u*u)*np.sin(np.pi*v)
            if cargo and not flap:
                lift+=.0015*np.cos(3*np.pi*u)*np.sin(np.pi*v)
            if flap:
                lift+=.011
            local[face,1]-=lift
            # Arch the cap into the panel. Chords spanning multiple columns
            # project outside the boundary instead of across the side walls.
            for j,sign in ((0,-1),(-1,1)):
                local[face[j],2]=local[face[j],2].mean()-sign*(.00135 if flap else .0035)*(1-u*u)
            local[lining]=local[face]+[0,.0031 if not side else .00165,0]
            for k,j in enumerate((1,nc-2) if not (flap and jacket) else ()):
                indices=block[base+1+k]
                centers=local[face[:,j]]-[0,.003,0]
                local[indices]=follow_wire(src[indices],centers,[0,-1,0])
            if not jacket:
                for k,j in enumerate((1,-2)):
                    indices=block[base+3+k]
                    centers=local[face[j]]-[0,.00575,0]
                    local[indices]=follow_wire(src[indices],centers,[0,0,1])
            if flap:
                stud=block[-1]
                center=local[face[2 if jacket else 4,nc//2]]
                delta=src[stud]-src[stud].mean(0)
                if cargo:
                    delta=delta@np.array([[.626,-side*.78,0],[side*.78,.626,0],[0,0,1]])
                local[stud]=center+delta-[0,.0045,0]
        dst[pick]=surface.world(*local[pick].T)
    return dst


def cords(src,ids,p,t,a):
    surface,line=front(p,t,a)
    dst=src.copy()
    for offset in (0,4):
        base,inset,lace,end=ids[offset:offset+4]
        curve=src[lace].reshape(-1,10,3).mean(1)
        x=.91*curve[:,0]
        z=line[-1,2]-.024+.815*curve[:,2]
        y=surface.depth(x,z)
        y=np.minimum(y,smooth(y,6))
        y[:4]=min(y[:6].min(),surface.depth(x[:6]+.005,z[:6]).min(),surface.depth(x[:6]-.005,z[:6]).min())
        path=np.stack([x,y-.0145-.004*np.sin(np.linspace(0,np.pi,len(x))),z],1)
        for piece,d in [(base,.0065),(inset,.0097)]:
            delta=src[piece]-src[piece].mean(0)
            dst[piece]=surface.world(*(delta+[x[0],y[0]-d,z[0]]).T)
        coords=follow_wire(src[lace],path,[0,-1,0])
        dst[lace]=surface.world(*coords.T)
        tip=src[end]-src[end].mean(0)
        dst[end]=surface.world(*(tip+path[-1]-[0,0,.010]).T)
    return dst


def closed_zip(src,ids,p,t,a,part):
    surface,line=front(p,t,a,True)
    # Single rail prevents the two staggered banks drifting apart during bends.
    height=line[-1,2]
    rows=np.linspace(.004,height-.005,121)
    xx=np.interp(rows,line[:,2],line[:,0])
    yy=np.interp(rows,line[:,2],line[:,1])
    for side in (-1,1):
        yy=np.minimum(yy,surface.depth(xx+side*.016,rows))
    for _ in range(10):
        yy=np.minimum(yy,smooth(yy,2))
    xx=smooth(xx,2)
    local=src.copy()
    if part=='pull':
        for sub,offset in zip(ids,(.0115,.0151,.0198)):
            local[sub,1]-=src[sub,1].max()+offset
        local[:,2]+=height-.014
    else:
        tape,cord=ids[:2]
        side=np.sign(src[tape,0].mean())
        cross=src[tape].reshape(-1,12,3)
        distance=np.linspace(rows[0],rows[-1],len(cross))
        local[tape,0]=src[tape,0]-side*(abs(src[tape,0]).min()-.00018)
        local[tape,1]=(cross[:,:,1]-cross[:,:,1].mean(1)[:,None]).ravel()-.004
        local[tape,2]=np.repeat(distance,12)
        path=np.stack([np.full_like(distance,.0036*side),np.full_like(distance,-.0056),distance],1)
        local[cord]=follow_wire(src[cord],path,[0,-1,0])
        teeth=np.stack(ids[2:])
        xyz=src[teeth]
        # Retain the tooth profiles. Undo the rest rail tilt then reseat at
        # constant arc intervals to keep all original teeth and their pitch.
        section=xyz.reshape(len(xyz),6,12,3)
        tangent=unit((section[:,:,0]-section[:,:,5]).mean(1))
        tangent[:,0]=0
        tangent=unit(tangent)
        tangent*=np.sign(tangent[:,2:])
        normal=np.cross(tangent,[1,0,0])
        delta=xyz-xyz.mean(1,keepdims=True)
        total=len(teeth)
        pitch=(rows[-1]-rows[0])/224
        if side<0:
            centers=rows[-1]-pitch*(2*np.arange(total)[::-1]+.5)
        else:
            centers=rows[0]+pitch*(np.arange(total)+.5)
            centers[-3:]=rows[-1]-pitch*np.array([5.5,3.5,1.5])
        local[teeth,0]=xyz[:,:,0]-side*abs(src[tape,0]).min()
        local[teeth,1]=-.0078+(delta*normal[:,None]).sum(2)
        local[teeth,2]=centers[:,None]+.76*(delta*tangent[:,None]).sum(2)
    local[:,0]+=np.interp(local[:,2],rows,xx)
    local[:,1]+=np.interp(local[:,2],rows,yy)
    return surface.world(*local.T)


def binding(src,ids,p,t,a):
    jacket=len(ids)>2
    dst=src.copy()
    u,v,g=a.T
    rim=(abs(g)==1)&(v>.999)
    side=(g==0)&(v>.999)&(abs(u)>max(abs(u[rim])))
    rim|=side&(abs(u)==min(abs(u[side])))
    ring=np.vstack([p[rim&(g!=1)],p[rim&(g==1)][::-1]])
    # Roll to match the original shoulder seam order, starting right of center.
    index=6
    ring=np.roll(ring,-index,axis=0)
    outer,cord=ids[:2]
    if len(ring)*12!=len(outer):
        raise ValueError("Neck edge and binding resolution differ")
    center=ring.mean(0)
    across=unit((ring-center)*[1,1,0])
    # Smooth small radial dents while following the neckline during flexion.
    base=ring+across*.001+[0,0,.003]
    height=.018 if jacket else .010
    if jacket:
        # Taper the two front ends down to the original zipper stop.
        end=base[[0,-1]].mean(0)
        base[[0,-1]]=(base[[0,-1]]-end)*.31+end
        base[[0,-1],2]-=.001
        rise=np.full(len(base),height)
        rise[[0,-1]]=.011
        rise[[1,-2]]=.015
    else:
        rise=np.full(len(base),height)
    old=src[outer].reshape(-1,12,3)
    rel=old-old.mean(1)[:,None]
    old_axis=unit((old.mean(1)-old.mean((0,1)))*[1,1,0])
    zz=(rel[:,:,2]-rel[:,:,2].min(1)[:,None])/np.ptp(rel[:,:,2],1)[:,None]
    width=(rel*old_axis[:,None]).sum(2)+.007*(zz-.5)
    shape=base[:,None]+across[:,None]*(width-.003*zz)[:,:,None]
    shape[:,:,2]+=rise[:,None]*zz
    dst[outer]=shape.reshape(-1,3)
    path=base-.003*across
    path[:,2]+=rise+.0035
    dst[cord]=follow_wire(src[cord],path,[0,0,1],closed=not jacket)
    if jacket:
        surface,line=front(p,t,a,True)
        for offset in (2,4):
            welt,stitch=ids[offset:offset+2]
            rings=src[welt].reshape(-1,12,3)
            x=.935*rings[:,:,0]
            z=.053+rings[:,:,2]-rings[:,:,2].min()
            sample=guide(surface,x,z,.0078)
            w=(x-x.mean(1)[:,None])/np.maximum(1e-9, np.ptp(x,1)[:,None]*.5)
            y=sample[:,0:1]+(sample[:,5:6]-sample[:,0:1])*(x-x[:,0:1])/(x[:,5:6]-x[:,0:1])
            y+=np.min(sample-y,axis=1)[:,None]
            y+=np.where(np.arange(12)<6,-1.,1.)*(.0015+.00025*(1-w*w))
            z[:]=z.mean(1)[:,None]
            dst[welt]=surface.world(x,y,z).reshape(-1,3)
            centers=np.stack([x[:,0],y[:,0]-.0029,z[:,0]],1)
            local=follow_wire(src[stitch],centers,[0,-1,0])
            dst[stitch]=surface.world(*local.T)
    return dst


def fit_original(cut,kind,src,ids,p,t,a):
    if kind=='POCKET':
        return pockets(src,ids,cut,p,t,a)
    if kind=='CORD':
        return cords(src,ids,p,t,a)
    if kind=='BINDING':
        return binding(src,ids,p,t,a)
    if kind in ('left','right','pull'):
        return closed_zip(src,ids,p,t,a,kind)
    raise ValueError('Unrecognized sewing layout')








def original_layout(source, child, cut, triangles):
    """Identify editable accessory sweeps by their connected ring structure.

    Unknown layouts and animated fasteners keep the general displacement binding.
    Never assume an arbitrary imported mesh has a particular sweep order.
    """
    kind=child.get('accessory')
    if kind not in ('BINDING','CORD','POCKET','ZIP'):
        return None
    src=np.array([v.co[:] for v in child.data.vertices])
    ids=split_mesh(triangles,len(src))
    counts=list(map(len,ids))
    panel=[494,78,78,114,114]
    layouts={
        ('HOODIE','CORD'):[144,144,330,20]*2,
        ('HOODIE','POCKET'):panel,
        ('JACKET','POCKET'):[360,72,72,180,24]*2,
        ('CARGO','POCKET'):(panel*2+[24])*2,
    }
    if kind=='ZIP' and child.get('stitch_zip') and cut=='JACKET':
        if source.get('stitch_motion') or source.get('stitch_zipped',0)<95:
            return None
        if counts==[64,40,240]:
            kind='pull'
        elif counts[:2]==[684,342] and counts[2:] in ([72]*3,[72]*221):
            kind='left' if src[ids[0],0].mean()<0 else 'right'
        else:
            return None
    elif kind=='BINDING' and cut in ('GOWN','JACKET'):
        if len(ids)<2 or counts[0]!=2*counts[1] or counts[0]%12:
            return None
        if counts[2:]!=([180,90]*2 if cut=='JACKET' else []):
            return None
    elif counts!=layouts.get((cut,kind)):
        return None
    return kind,src,ids
