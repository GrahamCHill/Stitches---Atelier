# SPDX-License-Identifier: GPL-3.0-or-later
"""Build indexed, cloth-bound tailoring meshes from each fitted rest garment."""
import numpy as np
from scipy.spatial import cKDTree
from native_gallery import arrays,root,cuts
from cloth_contacts import unit

gold=(240,181,92)
thread=(219,181,138)
wine=(84,35,49)


def build(index,cut):
    x,faces,_,_,_,trim=list(arrays(index))[cut+1]
    scale=[1.81,1.68,1.87,1.6][index]/1.81
    x=x.astype(float)/scale
    cloth=faces[np.max(faces,axis=1)<trim]
    if cut==2:cloth=faces[-1296:]
    a,b,c=x[cloth].transpose(1,0,2)
    e,f=b-a,c-a
    normal=np.cross(e,f)
    verts,colors,tris=[],[],[]

    def hit(origin,d):
        den=normal@d
        t=np.sum(normal*(a-origin),axis=1)/np.where(abs(den)>1e-10,den,1)
        p=origin+t[:,None]*d-a
        valid=(t>0)&(abs(den)>1e-10)
        for v in (np.cross(e,p),np.cross(p,f),np.cross(f-e,p-e)):
            valid&=(v*normal).sum(1)>=-1e-13
        if not valid.any():raise ValueError((index,cut,origin))
        return origin+d*t[valid].min()

    front=np.array([0,0,1.])
    def sample(u,y,z):
        return hit(np.array([u,y,.45]),-front)+z*front

    def grid(v,color,wrap=True,closed=False):
        base=len(verts)
        m,n=v.shape[:2]
        verts.extend(v.reshape(-1,3))
        colors.extend([color]*(m*n))
        for i in range(m if closed else m-1):
            for j in range(n if wrap else n-1):
                l=base+i*n
                h=base+(i+1)%m*n
                k=(j+1)%n
                tris.extend([(l+j,l+k,h+j),(h+j,l+k,h+k)])

    def tube(line,r,color,closed=False,n=7):
        line=np.array(line)
        tangent=unit(np.roll(line,-1,0)-np.roll(line,1,0) if closed else np.gradient(line,axis=0))
        axis=np.eye(3)[np.argmin(abs(tangent).max(axis=0))]
        u=unit(np.cross(tangent,axis))
        v=np.cross(tangent,u)
        theta=(np.arange(n)*np.pi*2/n)[:,None]
        grid(line[:,None,:]+r*(u[:,None,:]*np.cos(theta)+v[:,None,:]*np.sin(theta)),color,True,closed)

    def eye(p,r,d=front):
        t=np.arange(20)[:,None]*np.pi/10
        tube(p+r*(np.sin(t)*[0,1,0]+np.cos(t)*np.cross([0,1,0],d)),.0016,gold,True)

    if cut==3:
        angles=np.arange(112)*np.pi/56
        directions=np.column_stack((np.sin(angles),np.zeros(len(angles)),np.cos(angles)))
        rows=[]
        for y in np.linspace(1.104,1.149,9):
            o=np.array([0,y,.025])
            rows.append(np.array([hit(o,d)+d*.0055 for d in directions]))
        rows=np.array(rows)
        # Closed cross section with an inner lining, rolled rims and two welts.
        grid(np.concatenate([rows,(rows-.002*directions)[::-1]]),wine,True,True)
        for i in [0,8]:tube(rows[i],.0016,wine,True)
        for i in [1,7]:tube(rows[i]+.00055*directions,.00055,thread,True,5)
        rim=[]
        for u,y,a0 in ((.024,1.14,0),(-.024,1.14,1),(-.024,1.113,2),(.024,1.113,3)):
            for t in np.linspace(a0,a0+1,7)*np.pi/2:
                rim.append(sample(u+.006*np.cos(t),y+.006*np.sin(t),.011))
        tube(rim,.003,gold,True,10)
        tube([sample(0,y,.012) for y in (1.107,1.146)],.002,gold)
        tube([sample(u,1.126,.013) for u in (0,.031)],.0016,gold)
        for u in [-.067,.067]:
            tube([sample(u,y,.010) for y in np.linspace(1.101,1.152,9)],.004,wine)
    if cut==2:
        for k,sign in enumerate([-1,1]):
            outer=x[len(x)-676+k*338:len(x)-507+k*338].reshape(13,13,3)
            d=np.array([sign,0.,0.])
            for row in (outer[:,0],outer[:,-1],outer[0],outer[-1],outer[-2]):
                tube(row+d*.002,.0026,(62,71,41))
                tube(row+d*.0046,.00048,thread,n=5)
            for j in (2,10):eye(outer[11,j]+d*.005,.004,d)
    if cut==1:
        for u in [-.016,.019]:
            for off,tint,r in [(0,(94,42,24),.0019),(.004,thread,.00052)]:
                tube([sample(u+off,y,.0023) for y in np.linspace(1.104,1.42,44)],r,tint)
        for off in (-.006,.006):
            pts=np.array([sample(u,1.356+off+.035*u,.003) for u in np.linspace(.055,.135,19)])
            tube(pts,.004,(126,61,36))
            tube(pts+front*.004,.00055,thread)
    if cut==0:
        for sign in [-1,1]:
            p=sample(.072*sign,1.472,.004)
            eye(p,.007)
            line=np.array([sample(sign*(.072+.009*np.sin(t*4)),1.472-.151*t,.007+.01*np.sin(t*2)) for t in np.linspace(0,1,36)])
            tube(line,.0038,(201,186,157),n=10)
            tube([line[-1],line[-1]-[0,.019,0]],.0044,gold,n=10)
            tube([sample(sign*u,1.444+.68*u,.003) for u in np.linspace(0,.096,30)],.0023,(34,53,72))
    # Store a local frame per trim vertex. Project onto the nearest triangle
    # and carry the signed normal offset into every simulated pose.
    v=np.asarray(verts)
    tree=cKDTree((a+b+c)/3)
    near=tree.query(v,k=12)[1]
    t=unit(normal[near])
    rel=v[:,None]-a[near]
    h=(rel*t).sum(2)
    den=np.maximum(1e-20,(normal[near]*t).sum(2))
    u=(np.cross(rel,f[near])*t).sum(2)/den
    w=(np.cross(e[near],rel)*t).sum(2)/den
    dist=h*h+.001*(np.maximum(-u,0)**2+np.maximum(-w,0)**2+np.maximum(u+w-1,0)**2)
    sel=(np.arange(len(v)),np.argmin(dist,axis=1))
    bind=cloth[near[sel]]
    params=np.column_stack([u[sel],w[sel],h[sel]*scale])
    return [bind.astype('<i4'),params.astype('<f4'),np.array(tris,'<i4'),np.array(colors,'<f4')/255]


if __name__=='__main__':
    for i in range(4):
        with (root/f'trim{i}.dat').open('wb') as out:
            for c in range(4):
                parts=build(i,c)
                print(i,c,len(parts[0]),len(parts[2]),flush=True)
                for data in parts:
                    raw=data.astype('f' if data.dtype.kind=='f' else 'i').tobytes()
                    out.write(len(raw).to_bytes(4,'little'))
                    out.write(raw)
