# SPDX-License-Identifier: GPL-3.0-or-later
import ctypes as ct
import numpy as np
from kernel import lib
from native_gallery import root
from cloth_contacts import unit

if lib:
    P,I=ct.c_void_p,ct.c_int
    lib.attach.argtypes=[P,I,P,P,I,P]
    lib.shade.argtypes=[P,P,P,P,I,I,P,P,P]
    lib.shade.restype=None


class Trim:
    def __init__(self,file):
        def read(dtype):
            raw=file.read(int.from_bytes(file.read(4),'little'))
            return np.frombuffer(raw,dtype).reshape(-1,3)
        self.idx=read('i')
        self.params=read('f')
        self.tri=read('i')
        self.color=read('f')

    def deform(self,x):
        if lib:
            x=np.ascontiguousarray(x,'f')
            out=np.empty_like(self.params)
            if lib.attach(x.ctypes.data,len(x),self.idx.ctypes.data,self.params.ctypes.data,len(out),out.ctypes.data):
                raise ValueError('Incompatible trim topology')
            return out
        a,b,c=x[self.idx].transpose(1,0,2)
        u,v,h=self.params.T[:,:,None]
        return a+(b-a)*u+(c-a)*v+unit(np.cross(b-a,c-a))*h


def load(index):
    with (root/f'trim{index}.dat').open('rb') as f:
        return [Trim(f) for _ in range(4)]


class Batch:
    def __init__(self,actor,index,cut,kind):
        self.kind=kind
        if kind==2:
            self.trim=actor.details[cut]
            self.faces=self.trim.tri
            self.ids=np.arange(len(self.trim.idx),dtype='i')
            self.uv=np.zeros((len(self.ids),2),'f')
            self.tri=self.faces.astype('H')
            self.color=np.full((len(self.ids),4),255,'B')
            self.color[:,:3]=self.trim.color*255
            return
        rest,self.faces,ids,uv,tri,n=actor.meshes[cut+1 if kind else 0]
        self.ids=np.ascontiguousarray(ids,'i')
        self.uv=np.ascontiguousarray(uv.copy(),'f')
        self.uv[:,1]=1-self.uv[:,1]
        self.tri=np.ascontiguousarray(tri,'H')
        self.color=np.full((len(ids),4),255,'B')
        if kind:
            self.uv[ids>=n]=.001
            if cut==1:self.color[ids>=n,:3]=[240,181,92]
            if cut==2:self.color[ids>=n,:3]=[89,103,63]
        else:
            self.color[:,:3]=[(188,136,106),(146,86,56),(216,162,129),(223,167,136)][index]
            x,y,z=(rest/actor.h).T
            covered=(y>.056)&(y<.563)&(abs(x)<.17)
            if cut==2:covered=(y>.49)&(y<.847)&(abs(x)<.25)
            if cut==3:covered=(y>.46)&(y<.56)&(abs(x)<.12)
            self.color[covered,:3]=[44,55,67]

    def views(self,x,bases,zoom=None,scale=1.):
        if self.kind==2:x=self.trim.deform(x)
        if zoom is not None:x=(x-zoom)*(8.8/1.12)
        x=np.ascontiguousarray(x,'f')
        n=np.empty_like(x)
        if lib:
            lib.normals(x.ctypes.data,len(x),self.faces.ctypes.data,self.faces.size,n.ctypes.data)
        else:
            a,b,c=x[self.faces].transpose(1,0,2)
            area=np.cross(b-a,c-a)
            n.fill(0)
            for i in self.faces.T:np.add.at(n,i,area)
            n=unit(n)
        if scale!=1.:x=x*scale
        for j,base in enumerate(bases):
            if lib:
                pos=np.empty((len(self.ids),3),'f')
                color=np.empty_like(self.color)
                base=np.asarray(base,'f')
                lib.shade(x.ctypes.data,n.ctypes.data,self.ids.ctypes.data,self.color.ctypes.data,
                          len(self.ids),j,base.ctypes.data,pos.ctypes.data,color.ctypes.data)
            else:
                s,c=np.sin(j*np.pi/2),np.cos(j*np.pi/2)
                rot=np.array([[c,0,-s],[0,1,0],[s,0,c]],'f')
                pos=np.ascontiguousarray(x[self.ids]@rot+np.array(base,'f'))
                color=self.color.copy()
                l=.55+.55*np.maximum(0,(n[self.ids]@rot)@[-.46,.59,.66])
                color[:,:3]=np.minimum(255,color[:,:3]*l[:,None])
            yield pos,self.uv,color,self.tri
