# SPDX-License-Identifier: GPL-3.0-or-later
"""Pattern-based attachment surfaces for fixed-index game tracks."""
import numpy as np
from .game_fit import tree,pairs
from .tailor_motion import unit,adjacency

def hem(p,layout,shorten=4.4):
    for g in (6,7):
        ids=np.where(layout[:,2]==g)[0].reshape(-1,48)
        rows=p[ids]
        idx=np.arange(len(rows))
        s=idx-shorten*np.clip((idx-31)/19,0,1)**1.35
        j=s.astype(int)
        p[ids]=rows[j]+(rows[j+1]-rows[j])*(s-j)[:,None,None]

def footwear(p):
    # Only the archived ten-ring shoe needs an ankle correction.
    if len(p)!=320:return
    r=p.reshape(10,32,3)
    back=unit(r[2,8]-r[2,24])
    up=unit(np.cross(r[2,0]-r[2,16],back))
    r[7:]+=.008*back-.014*up
    c=r.mean(1,keepdims=True)
    r[6:]+=(r[6:]-c[6:])*np.array([.035,.10,.12,.245])[:,None,None]

def untuck(p,t,body,layer=None):
    bv=tree(p,t.tolist())
    hits=pairs(bv,t)
    if not hits:return
    d=adjacency(t,len(p))(p)-p
    ids=np.unique(t[np.array(hits)])
    for amount in (.12,.25,.45,.7,.95):
        for selection in [ids,*ids]:
            q=p.copy()
            q[selection]+=d[selection]*amount
            bv=tree(q,t.tolist())
            if not pairs(bv,t) and not bv.overlap(body) and (layer is None or not bv.overlap(layer)):
                p[:]=q
                return True
    return False


# Slots: cloth, turned edge, seam, metal, cord, shadow.
class Panels:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
        self.materials=[]
        self.uv=[]

    def grid(self,xyz,mat=0,wrap=False):
        rows,cols=xyz.shape[:2]
        j,i=np.mgrid[:rows-1,:cols if wrap else cols-1]
        offset=sum(len(v) for v in self.vertices)
        a=j*cols+i+offset
        b=j*cols+(i+1)%cols+offset
        tri=np.stack([a,b,b+cols,a,b+cols,a+cols],-1)
        self.faces.append(tri.reshape(-1,3))
        self.vertices.append(xyz.reshape(-1,3))
        self.materials.extend(np.repeat(np.broadcast_to(mat,i.shape),2))
        self.uv.append(np.stack([i,j,i+1,j,i+1,j+1,i,j,i+1,j+1,i,j+1],-1).reshape(-1,2)/[cols if wrap else cols-1,rows-1])

    def result(self):
        return (np.concatenate(self.vertices).astype('f'),np.concatenate(self.faces).astype('i'),
                np.array(self.materials,'i'),np.concatenate(self.uv).astype('f'))


class Surface:
    """Cast only on the selected pattern so an arm cannot capture a pocket."""
    def __init__(self,p,t,origin,up,out):
        right=unit(np.cross(up,out))
        self.axes=np.array([right,np.cross(up,right),up])
        self.origin=origin
        self.points=(p-origin)@self.axes.T
        self.bv=tree(self.points,t.tolist())

    def depth(self,x,z):
        result=np.empty(x.size)
        for k,(a,b) in enumerate(zip(x.ravel(),z.ravel())):
            h=self.bv.ray_cast((a,-.6,b),(0,1,0))[0]
            result[k]=h.y if h else np.nan
        if not np.isfinite(result).all():
            raise ValueError('Trim exceeds the pattern at %s'%self.origin)
        return result.reshape(x.shape)

    def world(self,x,y,z):
        return self.origin+np.stack(np.broadcast_arrays(x,y,z),-1)@self.axes

    def sew(self,panel,x,z,h,material):
        panel.grid(self.world(x,self.depth(x,z)-h,z),material)


def coords(rows,cols):
    v,u=np.mgrid[:rows+1,:cols+1]
    return u/cols,v/rows

def edge(u,v):
    return np.minimum.reduce((u,v,1-u,1-v))

def pocket(panel,surface,x0,z0,width,height):
    u,v=coords(24,24)
    x=x0+width*(u-.5)*np.minimum(1,.86+1.7*v)
    z=z0+height*(v-.5)
    e=edge(u,v)
    flap=np.clip((v-.71)*24,0,1)
    stud=np.hypot((u-.5)*width,(v-.815)*height)
    h=.0035+np.minimum(1,18*e)*(.004+.002*np.cos(u*np.pi*6)+.005*flap)
    h+=.0025*np.exp(-(stud/.005)**2)
    m=np.where((e<.04)|(abs(v-.71)<.018),1,np.where(flap>.5,2,0))
    m[19:21,11:13]=3
    panel_mat=m[:-1,:-1].copy()
    panel_mat[:,-1]=1
    panel_mat[-1]=1
    surface.sew(panel,x,z,h,panel_mat)

def neckline(panel,p,a):
    u,v,g=a.T
    sel=(abs(g)==1)&(v>.999)
    side=(g==0)&(v>.999)&(abs(u)>max(abs(u[sel])))
    sel|=side&(abs(u)==min(abs(u[side])))
    # Layout order runs left to right on both panels.
    ring=np.vstack([p[sel&(g!=1)],p[sel&(g==1)][::-1]])
    out=ring-ring.mean(0)
    out[:,2]=0
    rib=np.array([ring+np.array([0,0,z])+unit(out)*d for z,d in
                  ((.002,0),(.004,.0006),(.012,.0008),(.014,0))])
    panel.grid(rib,np.array([[1],[0],[2]]),wrap=True)

def front(p,t,a,split=False):
    u,v,g=a.T
    mid=p[(g==-1)&(abs(u)<.001)]
    if len(mid)<2:raise ValueError('No front seam for the trim kit')
    if split:
        mid=mid.reshape(-1,2,3).mean(1)
    up=unit(mid[-1]-mid[0])
    diff=abs(abs(u)-.3125)
    side=(g==-1)&(diff<=diff[g==-1].min()+1e-6)
    right=p[side&(u>0)].mean(0)-p[side&(u<0)].mean(0)
    surface=Surface(p,t[(abs(g[t])<=1).all(1)],mid[0],up,np.cross(right,up))
    return surface,(mid-mid[0])@surface.axes.T

def hoodie(p,t,a):
    surface,line=front(p,t,a)
    pocket_bag=Panels()
    u,v=coords(18,36)
    x=(u-.5)*(.224-.096*np.maximum(v-.28,0))
    z=.050+.130*v
    h=.0045+.006*np.minimum(1,edge(u,v)*14)
    m=np.zeros((18,36),int)
    m[[0,-1]]=1
    m[:,[0,-1]]=1
    m[5:,[1,-2]]=2
    y=surface.depth(x,z)
    for _ in range(4):
        # Bridge the valleys between compression folds without cutting their peaks.
        q=np.pad(y,1,'edge')
        y=np.minimum(y,.25*(q[1:-1,2:]+q[1:-1,:-2]+q[2:,1:-1]+q[:-2,1:-1]))
    pocket_bag.grid(surface.world(x,y-h,z),m)
    laces=Panels()
    for sign in [-1,1]:
        s=np.linspace(0,1,39)
        z=line[-1,2]-(.181+.008*sign)*(1-s)-.005
        x=sign*(.029+.014*s+.005*np.sin(6*s))
        depth=surface.depth(x,z)
        for _ in range(4):
            depth[1:-1]=np.minimum(depth[1:-1],.5*(depth[2:]+depth[:-2]))
        theta=np.arange(8)*np.pi/4
        r=np.where(s[:,None]<.09,.0036,.00265)
        tube=surface.world(x[:,None]+r*np.sin(theta),depth[:,None]-.008-r*np.cos(theta),z[:,None])
        laces.grid(tube,np.where(s[:-1,None]<.09,3,4),wrap=True)
    return [laces,pocket_bag]


def jacket(p,t,a):
    surface,line=front(p,t,a,split=True)
    binding,flaps,left,pull,right=[Panels() for _ in range(5)]
    neckline(binding,p,a)
    # Both halves of the closed zipper use the same longitudinal profile.
    z=np.linspace(.008,line[-1,2]-.003,161)
    x=np.interp(z,line[:,2],line[:,0])
    y=np.interp(z,line[:,2],line[:,1])
    for sign in (-1,1):
        depth=surface.depth(x+sign*.016,z)
        y=np.minimum(y,depth)
    for _ in range(6):
        y[1:-1]=np.minimum(y[1:-1],.5*(y[2:]+y[:-2]))
    for sign,tape in [(-1,left),(1,right)]:
        u,v=coords(14,4)
        wx=sign*(.075+.034*v)+.015*(u-.5)
        wz=.056+.098*v-sign*.005*(u-.5)
        surface.sew(binding,wx,wz,.004+.002*np.sin(np.pi*u),[1,2,0,1])
        pocket(flaps,surface,.081*sign,line[-1,2]-.106,.084,.103)
        dx=np.array([.00008,.0025,.004,.010,.012])
        dy=np.array([.006,.006,.004,.004,.0028])
        m=np.tile([3,5,1,2],(160,1))
        m[::2,0]=1
        if sign<0:dx,dy,m=-dx[::-1],dy[::-1],m[:,::-1]
        tape.grid(surface.world(x[:,None]+dx,y[:,None]-dy,z[:,None]),m)
    u,v=coords(12,6)
    z1=z[-1]-.032+.030*v
    x1=np.interp(z1,z,x)+(u-.5)*(.009+.007*v)
    y1=np.interp(z1,z,y)-.008-.002*np.sin(np.pi*u)-.004*(1-v)
    m=np.full((12,6),3)
    m[2:6,2:4]=5
    pull.grid(surface.world(x1,y1,z1),m)
    return [binding,flaps,left,pull,right]

def cargo(p,t,a):
    bag=Panels()
    for g in (6,7):
        mask=a[:,2]==g
        rows=len(np.unique(a[mask,0]))
        r=p[mask].reshape(rows,-1,3)
        if rows<18:raise ValueError('Use a finer pattern for thigh pockets')
        c=r.mean(1)
        axis=unit(c[5]-c[17])
        out=(r[6:16,round(r.shape[1]*11/48)]-c[6:16]).mean(0)
        surface=Surface(p,t[mask[t].all(1)],c[11],axis,out)
        pocket(bag,surface,0,0,.128,.149)
    return [bag]

def attachments(cut,p,t,a):
    if cut=='GOWN':
        collar=Panels()
        neckline(collar,p,a)
        return [collar]
    return {'HOODIE':hoodie,'JACKET':jacket,'CARGO':cargo}[cut](p,t,a)

