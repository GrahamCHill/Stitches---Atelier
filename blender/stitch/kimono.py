# SPDX-License-Identifier: GPL-3.0-or-later
"""Diagonal wrap, faced neck edge and adjustable sash for the pattern studio."""
import bpy
import numpy as np
from .draft_solver import build, Cloth
from .seam_join import Weld


def draft(height):
    k=height/1.81
    panels=[]
    for i in range(4):
        pts=[(.237,-.49),(.222,-.054),(.36,-.289),(.503,-.068),(.235,.224),(.091,.26)]
        pts+= [(0,.242),(0,-.49)] if i%2 else [(-.114,-.066),(-.114,-.49)]
        if i<2:pts=[(-x,z) for x,z in reversed(pts)]
        panels.append(dict(points=[[x*k,z*k] for x,z in pts],handles={},lines=[],angle=0,
                           depth=(.14,.19,.18,.19)[i]*k,warp=.96,weft=.72))
    seams=[[[1,0],[3,6],True]]
    for i in (0,2):
        for j in (4,3,1,0):
            edge=6-j if i==0 else j
            seams.append([[i,edge],[i+1,edge],False])
    return dict(pieces=panels,seams=seams,spacing=.028*k,cut='KIMONO',scale=k)


def grip(sim,ids,flat,k,tension):
    """Cinch the waist and resist relative sliding of the two cloth layers.
    No fixed targets. Each spring pushes both endpoints equally.
    """
    x,_,z=flat.T
    band=(abs(z+.125)<.057)&(abs(x)<.23)
    a,b,_,rest,_,_=sim.groups[0]
    mask=band[a]&band[b]
    rest[mask]*=1-.19*tension
    left=np.flatnonzero(band&(ids==2)&(abs(x)<.115))
    right=np.flatnonzero(band&(ids==0)&(abs(x)<.115))
    if not len(left) or not len(right):
        raise ValueError("Both front panels must cross the waist")
    # Triangulate the grip across layers. Preserve in-plane separation and
    # leave enough thickness between the facing and the inside panel.
    delta=flat[left,None,::2]-flat[right,::2]
    d2=np.sum(delta**2,axis=2)
    i,j=np.where(d2<.043**2)
    if not len(i):raise ValueError("Extend both fronts across the centre line")
    a,b=left[i],right[j]
    indices=np.r_[a,b]
    degree=np.bincount(indices,minlength=len(x))
    sim.groups.append((a,b,np.full(len(a),.88*tension),k*np.sqrt(d2[i,j]+.018**2),
                       np.maximum(2,degree)[:,None],indices))
    # Set the underlap against the avatar first, then separate the facing.
    sim.clearance[(ids==2)&(x<.14)&(z<.20)]=.017*k


def fit(data,body,origin,tension):
    tension=float(np.clip(tension,0,1))
    ids=[]
    geom=build(data,data['spacing'],ids)
    k=data['scale']
    ids=np.asarray(ids)
    flat=np.asarray(geom[0])/k
    sim=Cloth(geom,body,origin)
    sim.live_preview=True
    sim.arrange(data,ids)
    grip(sim,ids,flat,k,tension)
    if data.get('relaxed'):
        waist=(abs(flat[:,2]+.125)<.057)&(abs(flat[:,0])<.224)
        influence=np.clip((.125-flat[:,2])/.175,0.,1.)*np.clip((.32-abs(flat[:,0]))/.09,0.,1.)
    def settle():
        sim.advance()
        if data.get("relaxed"):
            slip=np.median((sim.x[waist,2]/k-flat[waist,2]))
            dz=np.clip(-.044-slip,-.006,.006)*k*influence
            sim.x[:,2]+=dz
            sim.old[:,2]+=dz
    for _ in range(50):settle()
    sim.weld=Weld(len(ids),sim.links,sim.faces)
    sim.weld.project(sim.x)
    sim.weld.project(sim.old)
    for _ in range(6):settle()
    sim.cut='KIMONO'
    sim.scale=k
    if data.get("relaxed"):
        sim.relax_faces=np.asarray(sim.weld.faces)
        sim.relax_weight=np.clip((flat[:,2]+.015)/.14,0.,1.)
        for _ in range(7):settle()
        sim.advance()
    sim.wrap=Wrap(sim,data,flat,ids,tension)
    sim.wrap.bind(sim,flat,ids)
    # Preserve the fitted cut and wrap reference. Load spreading starts
    # only once the entire sewn garment has settled.
    sim.dynamic_relax=bool(data.get("relaxed"))
    return sim


class Wrap:
    """Split the actual neckline triangles along the facing folds.
    Barycentric edge samples follow the same cloth through every pose.
    """
    def __init__(self,sim,data,flat,ids,tension):
        self.k=k=sim.scale
        self.tension=tension
        self.origin=np.asarray(sim.origin)
        w=sim.weld
        self.base=len(w.size)
        distance=np.full(len(flat),10.)
        for i,p in enumerate(data['pieces']):
            pts=np.asarray(p['points'])/k
            if len(pts)!=8:raise ValueError("Keep eight corners per kimono panel")
            if i<2:pts=pts[::-1]
            for j in ([5] if i%2 else [5,6]):
                edge=pts[j+1]-pts[j]
                v=flat[ids==i,::2]-pts[j]
                t=np.clip((v@edge)/max(1e-12,edge@edge),0,1)
                distance[ids==i]=np.minimum(distance[ids==i],np.linalg.norm(v-t[:,None]*edge,axis=1))
        dist=np.full(self.base,10.)
        np.minimum.at(dist,w.index,distance)
        self.faces=[]
        self.layers={0:[],2:[]}
        self.mats=[]
        self.uv=[]
        cuts={}
        samples=[]
        # Remap per-corner UVs independently at welded seams.
        for f,corners in zip(w.faces,np.asarray(w.corners).reshape(-1,3)):
            base=[(i,float(dist[i]),np.eye(3)[j]) for j,i in enumerate(f)]
            def split(poly,limit,keep):
                result=[]
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    if (a[1]<=limit)==keep:result.append(a)
                    if min(a[1],b[1])<limit<max(a[1],b[1]):
                        t=(limit-a[1])/(b[1]-a[1])
                        weights=a[2]*(1-t)+b[2]*t
                        m,n=np.argsort(weights)[1:]
                        u,v=sorted((f[m],f[n]))
                        key=(u,v,limit)
                        if key not in cuts:
                            cuts[key]=self.base+len(samples)
                            samples.append((u,v,(limit-dist[u])/(dist[v]-dist[u])))
                        result.append((cuts[key],limit,weights))
                return result
            last=None
            for limit,material in ((.006,2),(.034,1),(.038,2),(None,0)):
                poly=base if last is None else split(base,last,False)
                if limit is not None:poly=split(poly,limit,True)
                for j in range(1,len(poly)-1):
                    tri=[poly[0],poly[j],poly[j+1]]
                    if ids[corners[0]] in self.layers:
                        self.layers[ids[corners[0]]].append(tuple(v[0] for v in tri))
                    self.faces.append(tuple(v[0] for v in tri))
                    self.mats.append(material)
                    self.uv.extend((corners,v[2]) for v in tri)
                last=limit
        self.samples=np.asarray(samples).reshape(-1,3)
        self.start=self.base+len(samples)
        self.fold=np.interp(np.r_[dist,[key[2] for key in cuts]],
                            [0,.006,.034,.038],[.002,.004,.003,0])*k
        self.tri=np.asarray(w.faces)
        self.waist=np.unique(w.index[(abs(flat[:,0])<.224)&(abs(flat[:,2]+.135)<.068)])
        self.band_start=len(self.faces)
        self.angles=np.arange(64)*np.pi/32
        self.dirs=np.stack([np.sin(self.angles),-np.cos(self.angles)],axis=1)
        self.rows=[(-.057,0),(-.054,.003),(-.047,.002),(-.043,.002),
                   (-.006,.002),(0,.005),(.006,.002),(.043,.002),(.047,.002),(.054,.003),(.057,0)]
        for row in range(len(self.rows)-1):
            for i in range(64):
                a=self.start+64*row+i
                b=self.start+64*row+(i+1)%64
                self.faces.extend([(a,b,b+64),(a,b+64,a+64)])
                self.mats.extend([2 if row in (0,2,4,5,7,9) else 3]*2)

    def bind(self,sim,flat,ids):
        # Track the moving torso as a whole, not individual pin targets.
        local=(sim.collider.xyz-self.origin)/self.k
        self.core=(abs(local[:,0])<.18)&(abs(local[:,2]+.11)<.145)
        if self.core.sum()<8:raise ValueError("No waist cross section at the obi")
        self.ref=local[self.core]
        self.pivot=self.ref.mean(axis=0)
        self.ref=self.ref-self.pivot
        self.rotation=np.eye(3)
        self.offset=np.zeros(3)
        self.weights=np.clip(1-abs(flat[:,2]+.135)/.24,0,1)*np.clip((.26-abs(flat[:,0]))/.035,0,1)
        self.outer=np.zeros(self.base,dtype=bool)
        self.outer[sim.weld.index[ids==2]]=True
        panels=ids[np.asarray(sim.weld.corners).reshape(-1,3)[:,0]]
        self.inside=self.tri[panels==0].tolist()

        self.hem=np.clip((-flat[:,2]-.19)/.135,0.,1.)*np.clip((.29-abs(flat[:,0]))/.065,0.,1.)
        # Include the entire side seam under the obi, but leave the sleeves free.
        extent=.239 if hasattr(sim,"relax_faces") else .231
        self.torso=self.tri[np.max(abs(sim.weld.reduce(flat)[self.tri,0]),axis=1)<extent]
        self.band=np.flatnonzero(self.weights>.68)
        self.heights=sim.x[self.band,2]/self.k

    def transport(self,sim,body,delta):
        # A loose skirt crosses both thighs. Transport its inertia with
        # the pelvis instead of alternately pulling it with opposite knees.
        local=(sim.x/self.k-self.offset)@self.rotation.T
        self.follow(body)
        carry=(local@self.rotation+self.offset)*self.k-sim.x
        delta+=(carry-delta)*self.hem[:,None]

    def follow(self,body):
        if len(body.xyz)!=len(self.core):raise ValueError("Obi requires fixed avatar topology")
        current=(body.xyz[self.core]-self.origin)/self.k
        center=current.mean(axis=0)
        u,_,vt=np.linalg.svd(self.ref.T@(current-center))
        if np.linalg.det(u@vt)<0:u[:,-1]*=-1
        self.rotation=u@vt
        self.offset=center-self.pivot@self.rotation

    def friction(self,sim):
        # A tensioned sash resists axial slip, with a finite breakaway
        # distance per step. Radial and circumferential motion remain free.
        local=(sim.x/self.k-self.offset)@self.rotation.T
        slip=self.heights-local[self.band,2]
        lift=np.clip(np.median(slip),-.012,.012)
        shift=self.weights*lift*.74
        shift[self.band]+=.22*np.clip(slip,-.01,.01)
        sim.x+=self.tension*self.k*shift[:,None]*self.rotation[2]
        sim.old+=self.tension*.55*(sim.x-sim.old)

    def layer_clearance(self,x):
        # A folded binding stands proud of its base triangles. Reserve
        # clearance on the outside layer in the moving torso frame.
        from mathutils.bvhtree import BVHTree
        local=(x/self.k-self.offset)@self.rotation.T
        inner=BVHTree.FromPolygons(local.tolist(),self.inside,all_triangles=True)
        for i in np.flatnonzero(self.outer & (abs(local[:,0])<.18)):
            px,py,pz=local[i]
            hit,_,_,_=inner.ray_cast((px,-1,pz),(0,1,0),1.)
            if hit is not None and py>hit.y-.012:
                local[i,1]=hit.y-.012
        return (local@self.rotation+self.offset)*self.k

    def positions(self,x):
        x=self.layer_clearance(x)
        a,b,c=x[self.tri].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        normals=np.zeros_like(x)
        for j in range(3):np.add.at(normals,self.tri[:,j],n)
        u,v,t=self.samples.T
        def expand(values):
            return np.vstack((values,values[u.astype(int)]*(1-t[:,None])+values[v.astype(int)]*t[:,None]))
        normals=expand(normals)
        cloth=expand(x)+normals*(self.fold/np.maximum(1e-12,np.linalg.norm(normals,axis=1)))[:,None]
        # An edge can cross a raised facing between vertex samples.
        # Recheck the actual folded faces and lift the outer layer only.
        from mathutils.bvhtree import BVHTree
        points=cloth.tolist()
        inside=BVHTree.FromPolygons(points,self.layers[0],all_triangles=True)
        for _ in range(8):
            outside=BVHTree.FromPolygons(points,self.layers[2],all_triangles=True)
            contacts=inside.overlap(outside)
            if not contacts:break
            affected={v for _,j in contacts for v in self.layers[2][j]}
            for vertex in list(affected):
                if vertex>=self.base:affected.update(map(int,self.samples[vertex-self.base,:2]))
            x=x.copy()
            x[[v for v in affected if v<self.base]]-=.003*self.k*self.rotation[1]
            cloth=expand(x)+normals*(self.fold/np.maximum(1e-12,np.linalg.norm(normals,axis=1)))[:,None]
            points=cloth.tolist()
        # Support lines enclose the gathered waist without replacing the panels.
        waist=(x[self.waist]-self.offset*self.k)@self.rotation.T
        center=waist.mean(axis=0)
        center[:2]=(waist[:,:2].min(axis=0)+waist[:,:2].max(axis=0))*.5
        # Take the convex support of every torso triangle crossing this
        # slab, including faces dragged upward by a high running knee.
        tri=(x[self.torso]-self.offset*self.k)@self.rotation.T-center
        mask=(tri[:,:,2].min(axis=1)<.061*self.k)&(tri[:,:,2].max(axis=1)>-.061*self.k)
        if not mask.any():raise ValueError("No cloth at obi height")
        support=(tri[mask,:,:2].reshape(-1,2)@self.dirs.T).max(axis=0)
        support+=self.k*(.009+.022*(1-self.tension))
        radii=np.min(support[None,:]/np.maximum(.001,self.dirs@self.dirs.T),axis=1)
        rows=[]
        for z,edge in self.rows:
            xy=self.dirs*(radii[:,None]+edge*self.k)
            rows.append(center+np.column_stack((xy,np.full(64,z*self.k))))
        return np.vstack((cloth,np.vstack(rows)@self.rotation+self.offset*self.k))

    def write(self,obj,x,uv):
        mesh=obj.data
        mesh.from_pydata(self.positions(x).tolist(),[],self.faces)
        mesh.update()
        mesh.materials.clear()
        for name,rgb in [('Indigo',(.045,.112,.214)),('Folded collar',(.028,.045,.103)),
                         ('Gold braid',(.92,.53,.15)),('Obi',(.53,.074,.046))]:
            key='Atelier | Kimono '+name
            mat=bpy.data.materials.get(key) or bpy.data.materials.new(key)
            mat.diffuse_color=(*rgb,1)
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.asarray(self.mats,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.faces),dtype=bool))
        coords=[weights@uv[indices] for indices,weights in self.uv]
        for row in range(len(self.rows)-1):
            for i in range(64):
                for dx,dy in ((0,0),(1,0),(1,1),(0,0),(1,1),(0,1)):
                    coords.append(((i+dx)/64,(row+dy)/(len(self.rows)-1)))
        mesh.uv_layers.new().data.foreach_set('uv',np.asarray(coords,dtype='f').ravel())

