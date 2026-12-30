# SPDX-License-Identifier: GPL-3.0-or-later
"""Build indexed, cloth-bound tailoring meshes from each fitted rest garment."""
import numpy as np
from scipy.spatial import cKDTree
from native_gallery import arrays,root,cuts
from cloth_contacts import unit

gold=(229,160,79)
thread=(219,181,138)
wine=(103,55,67)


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
        start=len(verts)
        grid(line[:,None,:]+r*(u[:,None,:]*np.cos(theta)+v[:,None,:]*np.sin(theta)),color,True,closed)

        # Close the jacket placket and pocket piping on their existing rings.
        if cut==1 and not closed and r>=.001:
            end=start+(len(line)-1)*n
            for j in range(1,n-1):
                tris.extend([(start,start+j+1,start+j),(end,end+j,end+j+1)])

    def stitches(line,direction,spacing=.0046,r=.00036):
        line=np.asarray(line)
        for a,b in zip(line[:-1],line[1:]):
            count=max(1,round(np.linalg.norm(b-a)/spacing))
            for j in range(count):
                tube([a+(b-a)*(j+t)/count+direction*r*np.sin(t*np.pi)
                      for t in (.07,.5,.93)],r,thread,n=5)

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
        for y in np.linspace(.4,7.6,14):
            k=int(y)
            tube(rows[k]+(rows[k+1]-rows[k])*(y-k),.00078,wine,True,5)
        for i in [1,7]:
            rim=rows[i]+.001*directions
            stitches(np.vstack((rim,rim[0])),np.array([0,0,0]),r=.00042)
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
                stitches(row+d*.0046,d)
            for j in (2,10):eye(outer[11,j]+d*.005,.004,d)
    if cut==1:
        for u in [-.016,.019]:
            for off,tint,r in [(0,(94,42,24),.0019),(.004,thread,.00052)]:
                rail=[sample(u+off,y,.0023) for y in np.linspace(1.104,1.42,71)]
                if off:stitches(rail,front)
                else:tube(rail,r,tint)
        for off in (-.006,.006):
            pts=np.array([sample(u,1.356+off+.035*u,.003) for u in np.linspace(.055,.135,19)])
            tube(pts,.004,(126,61,36))
            stitches(pts+front*.004,front)
    if cut==0:
        for sign in [-1,1]:
            p=sample(.072*sign,1.472,.004)
            eye(p,.007)
            line=np.array([sample(sign*(.072+.009*np.sin(t*4)),1.472-.151*t,.007+.01*np.sin(t*2)) for t in np.linspace(0,1,36)])
            # A three-ply cord with helical lays and ferrule rings.
            tube(line,.0031,(160,141,117),n=10)
            t=np.linspace(0,len(line)-1,230)
            center=np.array([np.interp(t,np.arange(len(line)),p) for p in line.T]).T
            for phase in np.arange(3)*np.pi*2/3:
                theta=phase+t*4.6
                offset=.00272*np.column_stack((np.sin(theta),np.zeros_like(t),np.cos(theta)))
                tube(center+offset,.00125,(212,195,167),n=5)
            for drop in (.003,.006,.0165):
                theta=np.arange(16)*np.pi/8
                ring=np.column_stack((.0044*np.sin(theta),np.full_like(theta,-drop),.0044*np.cos(theta)))
                tube(line[-1]+ring,.0005,(132,77,35),True,5)
            tube([line[-1],line[-1]-[0,.019,0]],.0044,gold,n=10)
            tube([sample(sign*u,1.444+.68*u,.003) for u in np.linspace(0,.096,30)],.0023,(34,53,72))
            stitches([sample(sign*u,1.438+.68*u,.002) for u in np.linspace(0,.095,25)],front)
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
    if cut==1:
        # Bind two concentric die-stamped rims directly to each moving button.
        for j in range(6):
            first=trim+82*j
            theta=np.arange(32)*np.pi/16
            for radius,tint in ((.0064,gold),(.0049,(140,86,41))):
                paths=x[first+81]+np.column_stack([radius*np.cos(theta),radius*np.sin(theta),np.full(32,.00125)])
                start=len(verts)
                tube(paths,.00067,tint,True,6)
                ids=np.arange(first+40,first+60)
                # A local frame carried by the face of the button.
                basis=ids[[0,7,14]]
                a,b,c=x[basis]
                frame=np.array([b-a,c-a,unit(np.cross(b-a,c-a))])
                local=(np.array(verts[start:])-a)@np.linalg.inv(frame)
                local[:,2]*=scale
                bind=np.vstack((bind,np.tile(basis,(len(local),1))))
                params=np.vstack((params,local))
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
