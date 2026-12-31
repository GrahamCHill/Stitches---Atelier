# SPDX-License-Identifier: GPL-3.0-or-later
"""Standalone fixed-step solver for the raylib and SDL clients. Y up, metres."""
import numpy as np
from kernel import lib
import ctypes as ct

if lib:
    P,I=ct.c_void_p,ct.c_int
    lib.drape_step.argtypes=[P,P,P,P,I,P,P,I,P,I,P,I,P,ct.c_float,ct.c_float,P]
    lib.seat.argtypes=[P,I,I,P,I,ct.c_float]
    lib.relax.argtypes=[P,P,P,P,P,I,I]
    lib.skin_points.argtypes=[P,P,I,P,P]
    lib.relax.restype=lib.seat.restype=lib.skin_points.restype=None
from scipy.spatial.transform import Rotation
from native_gallery import arrays
from cloth_contacts import Contacts, unit, dot

HEIGHTS=(1.81,1.68,1.87,1.60)
PARENT=(-1,0,1,0,3,4,1,6,0,8,9,1,11)


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3-2*t)


def limit(x,cap):
    return x*np.minimum(1.,cap/np.maximum(1e-9,np.linalg.norm(x,axis=1)))[:,None]


class Skin:
    def __init__(self,rest,joints,h,dress=False):
        self.rest=rest
        x,y,z=(rest/h).T
        side=np.where(x>0,3,8)
        threshold=.073+.035*np.clip((.76-y)/.18,0,1)
        arm=np.maximum(smooth(threshold,threshold+.098,abs(x))*smooth(.47,.61,y),
                       smooth(.185,.22,abs(x))*smooth(.365,.435,y))
        leg=(1-smooth(.43,.534,y))*(1+(smooth(0,.023,abs(x))-1)*smooth(.34,.435,y))
        self.skirt=np.flatnonzero(y<.57) if dress else []
        arm[self.skirt]=leg[self.skirt]=0
        spine=smooth(.52,.675,y)
        head=smooth(.795,.875,y)
        shoulder=joints[side+3]
        elbow=smooth(-.08,.08,(np.linalg.norm(rest-shoulder,axis=1)-np.linalg.norm(joints[side+4]-shoulder,axis=1))/h)
        knee=smooth(-.105,.105,joints[side+1,1]/h-y)
        ankle=smooth(-.028,.063,joints[side+2,1]/h-y)
        leg*=1-arm
        trunk=np.maximum(0,1-arm-leg)
        weights=[trunk*(1-spine),trunk*spine*(1-head),trunk*spine*head,
                 leg*(1-knee),leg*knee*(1-ankle),leg*knee*ankle,arm*(1-elbow),arm*elbow]
        self.groups=[]
        for i in range(13):
            w=weights[i if i<8 else i-5]
            idx=np.flatnonzero((w>0)&((i<3)|(side==(3 if i<8 else 8))))
            self.groups.append((idx,w[idx,None]))

        self.map=np.concatenate([np.rec.fromarrays([idx,np.full(len(idx),j),w[:,0]],
                                   dtype='i4,i4,f4') for j,(idx,w) in enumerate(self.groups)])

    def skin(self,pose,points=None):
        points=self.rest if points is None else points
        if lib:
            points=np.ascontiguousarray(points,'f')
            pose=np.ascontiguousarray(pose,'f')
            if pose.shape!=(13,4,4) or points.shape!=self.rest.shape:raise ValueError('Invalid skin data')
            result=np.zeros_like(points)
            lib.skin_points(points.ctypes.data,self.map.ctypes.data,len(self.map),pose.ctypes.data,result.ctypes.data)
            return result
        result=np.zeros_like(points)
        for (idx,w),m in zip(self.groups,pose):
            if len(idx):
                result[idx]+=(points[idx]@m[:3,:3].T+m[:3,3])*w
        return result


class Actor:
    def __init__(self,index):
        self.meta={}
        self.meshes=list(arrays(index,self.meta))
        self.joints=self.meta['joints']
        self.h=HEIGHTS[index]
        self.scale=self.h/1.81
        self.bind=[Skin(m[0],self.joints,self.h,i==4) for i,m in enumerate(self.meshes)]
        self.cut=None
        self.wind=np.zeros(3)
        self.mass=np.array([.2,.75])
        self.buttons=np.ones(6)
        self.opens=np.zeros(6)

    def reset(self,cut):
        self.cut=cut
        self.dress_previous=self.dress_body=None
        self.dress_speed=np.zeros_like(self.bind[4].rest,dtype="f")
        x,faces,_,_,_,trim=self.meshes[cut+1]
        self.trim=trim
        self.offset=np.zeros_like(x)
        self.velocity=self.offset.copy()
        self.previous=self.prior=None
        self.contacts=Contacts(len(x),faces,trim if cut==1 else len(x))
        self.load_state=[(None,np.zeros(3),0.,0.) for _ in range(2)]
        self.opens.fill(0.)
        a,b=faces.ravel(),np.roll(faces,-1,axis=1).ravel()
        keep=(a<b)&(b<trim)
        self.a,self.b=a[keep],b[keep]
        u,v,_=(x/self.h).T
        f=1-smooth(.52,.78,v)
        if cut==2:f=.13*(1-smooth(.26,.43,v))
        if cut==1:f*=smooth(.01,.064,abs(u))
        f[trim:]=0.
        self.free=f.astype("f")

    def stress_pose(self,tick):
        u=tick/31
        bend=np.sin(2*np.pi*u)**2
        jump=max(0.,1-((u-.5)/.16)**2)
        rot=np.zeros((13,3))
        rot[0,1]=1.45*np.sin(2*np.pi*u)
        rot[1,0]=-.32*bend
        for j,s in enumerate((1,-1)):
            k=3+5*j
            rot[k:k+5,0]=np.array([-.84,1.68,-.84,-.85,-.58])*bend
            rot[k+3,2]=s*(.72*jump-.1)
        local=Rotation.from_euler('zxy',rot[:,[2,0,1]]).as_matrix()
        return self.transforms(local,self.joints[0,1]*(jump*.32-.27*bend))

    def gait(self,time):
        run=smooth(1.75,2.55,time)
        t=2*np.pi*(.9*time+.58*max(time-2.15,0))
        stride=(.32+.19*run)*np.sin(t)
        rot=np.zeros((13,3))
        rot[0,1]=.085*np.sin(t)
        rot[1]=[-.035-.11*run,-.16*np.sin(t),0]
        rot[2,0]=.025+.08*run
        for j,s in enumerate((1,-1)):
            k=3+5*j
            bend=.10+(.57+.47*run)*max(0,np.cos(t)*s)**2
            rot[k:k+5,0]=[-s*stride-.06,bend,s*stride*.38+.05-bend*.23,s*stride,-.22-.43*run]
            rot[k+3,2]=-s*(.21+.055*run)
        local=Rotation.from_euler('zxy',rot[:,[2,0,1]]).as_matrix()
        return self.transforms(local,((.015+.034*run)*np.cos(t)**2-.012)*self.scale)

    def transforms(self,local,lift):
        pose=np.tile(np.eye(4),(13,1,1))
        for i,parent in enumerate(PARENT):
            pose[i,:3,:3]=local[i]
            pose[i,:3,3]=self.joints[i]-local[i]@self.joints[i]
            if i:pose[i]=pose[parent]@pose[i]
            else:pose[i,1,3]+=lift
        return pose.astype('f')

    def jacket(self):
        self.opens+=np.clip(1-self.buttons-self.opens,-.2,.2)
        x=self.bind[2].rest.copy()
        x[:,0]+=(self.meta['buttons']@self.opens)*.036*self.scale
        stride=(len(x)-self.trim)//6
        faces=self.meshes[2][1]
        if lib:
            lib.seat(x.ctypes.data,len(x),self.trim,faces.ctypes.data,faces.size,.0012*self.scale)
            return x
        front=x[faces[faces[:,0]<self.trim]]
        for j in range(6):
            start=self.trim+j*stride
            center=x[start+stride-2]
            a=front[:,0]
            subset=front[(a[:,2]>0)&(abs(a[:,1]-center[1])<.075)&(abs(a[:,0]-center[0])<.09)]
            a,b,c=subset.transpose(1,0,2)
            e,f=b-a,c-a
            det=e[:,0]*f[:,1]-e[:,1]*f[:,0]
            p=np.vstack((x[start:start+20:2],center))[:,None,:]-a
            with np.errstate(invalid='ignore',divide='ignore'):
                u=(p[:,:,0]*f[:,1]-p[:,:,1]*f[:,0])/det
                v=(e[:,0]*p[:,:,1]-e[:,1]*p[:,:,0])/det
                valid=(abs(det)>1e-7)&(u>=0)&(v>=0)&(u+v<=1)
                if valid.any():
                    lift=(u*e[:,2]+v*f[:,2]-p[:,:,2])[valid].max()
                    x[start:start+stride,2]+=lift+.0012*self.scale
        return x

    def discrete_drape(self,target,body,dt):
        """Portable path for systems without the shared collision kernel."""
        rest=self.bind[4].rest
        movable=(rest[:,1]<.567*self.h).astype('f')
        a,b=self.a,self.b
        active=(movable[a]+movable[b])>0
        a,b=a[active],b[active]
        length=np.linalg.norm(rest[a]-rest[b],axis=1)
        prev=target if self.dress_previous is None else self.dress_previous
        prior=body if self.dress_body is None else self.dress_body
        fixed=movable==0
        x=prev.copy()
        h=dt/8
        for i in range(1,9):
            old=x.copy()
            x+=self.dress_speed*(.963**(160*h)*h)+(self.wind+[0,-9.81,0])*h*h
            x[fixed]=prev[fixed]+(target[fixed]-prev[fixed])*(i/8)
            for _ in range(9):
                delta=x[b]-x[a]
                corr=delta*(.18*(1-length/np.maximum(1e-7,np.linalg.norm(delta,axis=1))))[:,None]
                np.add.at(x,a,corr*movable[a,None])
                np.add.at(x,b,-corr*movable[b,None])
            self.contacts.project(x,prior+(body-prior)*(i/8),self.meshes[0][1])
            self.dress_speed=(x-old)/h
        self.dress_body=body.copy()
        return x

    def drape(self,x,body,dt):
        if not lib:
            return self.discrete_drape(x,body,dt)
        rest,faces=self.meshes[4][:2]
        arrays=[np.ascontiguousarray(a,'f') for a in (x,rest,
            self.dress_previous if self.dress_previous is not None else x,self.dress_speed,
            body,self.dress_body if self.dress_body is not None else body,self.wind+[0,-9.81,0])]
        x,rest,prev,vel,skin,last,acc=arrays
        tris=np.ascontiguousarray(self.meshes[0][1],'i')
        faces=np.ascontiguousarray(faces,'i')
        stats=np.zeros(3,dtype=np.int32)
        if lib.drape_step(x.ctypes.data,rest.ctypes.data,prev.ctypes.data,vel.ctypes.data,len(x),
                          skin.ctypes.data,last.ctypes.data,len(skin),tris.ctypes.data,tris.size,
                          faces.ctypes.data,faces.size,acc.ctypes.data,.567*self.h,dt,stats.ctypes.data):
            raise ValueError('Invalid cloth topology')
        self.contacts.hits+=stats[:2]
        self.contacts.swept+=stats[2]
        self.dress_body=skin.copy()
        return x

    def fit(self,x,body):
        ids,anchors,weights=self.meta['waist']
        delta=x[ids]-body[anchors]
        x[ids]-=delta*(weights*np.maximum(0,1-.013*self.scale/np.maximum(np.linalg.norm(delta,axis=1),1e-7)))[:,None]

    def pouch(self,x,j,dt):
        prev,vel,sag,speed=self.load_state[j]
        grid=x[len(x)-676+338*j:len(x)-338+338*j]
        inner=grid[169:]
        up=unit(inner[45]-inner[6])
        current=(inner[6]-prev)/dt if prev is not None else np.zeros(3)
        force=np.clip((np.array([0,9.81,0])+(current-vel)/dt)@up,0,19)
        goal=min(.016,self.mass[j]*force/550)
        for _ in range(5):
            speed+=((goal-sag)*625-speed*50)*dt/5
            sag+=speed*dt/5
        self.load_state[j]=(inner[6].copy(),current,sag,speed)
        v,u=np.indices((13,13))
        blend=np.exp(-((u-6)/4)**2-(v/5)**2).reshape(-1,1)
        grid[:169]+=blend*(unit(grid[:169]-inner)*(.012*(self.mass[j]>0)+.65*sag)-up*sag)*self.scale
        return (grid[19]+inner[19])*.5

    def step(self,cut,time,pose=None,dt=.05):
        """Optional pose is 13 global pose * inverse bind transforms in Y-up space."""
        if self.cut!=cut:self.reset(cut)
        demo=pose is None
        if demo:pose=self.gait(time)
        body=self.bind[0].skin(pose)
        target=self.bind[cut+1].skin(pose,self.jacket() if cut==1 else None)
        if demo:
            floor=body[:,1].min()
            body[:,1]-=floor
            target[:,1]-=floor
        if cut==3:
            self.fit(target,body)
            x=self.drape(target,body,dt)
            self.dress_previous=x.copy()
            return body,x,np.empty((0,3),dtype='f')
        if self.previous is None:self.previous=self.prior=target
        inertia=limit(2*self.previous-self.prior-target,.04)
        gravity,travel=(.055,.014)
        self.velocity=.71*self.velocity-.33*self.offset+self.free[:,None]*(gravity*(self.wind+[0,-9.81,0])*dt*dt+.19*inertia)
        x=(target+self.offset+self.velocity).astype('f')
        a,b=self.a,self.b
        if lib:
            lib.relax(x.ctypes.data,target.ctypes.data,a.ctypes.data,b.ctypes.data,self.free.ctypes.data,len(a),len(x))
        else:
            length=np.linalg.norm(target[a]-target[b],axis=1)
            for _ in range(2):
                d=x[b]-x[a]
                correction=d*(.22*(1-length/np.maximum(1e-6,np.linalg.norm(d,axis=1))))[:,None]
                np.add.at(x,a,correction*self.free[a,None])
                np.add.at(x,b,-correction*self.free[b,None])
        x=target+limit(x-target,travel*self.free)
        centers=[self.pouch(x,j,dt) for j in range(2)] if cut==2 else []
        before=x.copy()
        self.contacts.project(x,body,self.meshes[0][1])
        delta=limit(x-target,travel*self.free)
        self.velocity=delta-self.offset
        self.velocity[np.any(before!=x,axis=1)]=0
        self.offset=delta
        self.prior,self.previous=self.previous,target
        return body,x,np.asarray(centers,dtype='f')

