# SPDX-License-Identifier: GPL-3.0-or-later
"""Surface-bound hardware and open-top cargo pouches on live blocks."""
import numpy as np


class Attachments:
    def __init__(self,sim,flat):
        w=sim.weld
        self.base=len(w.size)
        self.faces=list(w.faces)
        self.offsets=[]
        self.solver=sim
        self.sources=list(range(self.base))
        self.pockets=[]
        self.scale=sim.scale
        if hasattr(sim,'zip'):
            self.row=[w.index[r] for r in sim.zip.edges]
            n=self.base
            # Slider with a narrower pull tab folded into its lower end.
            self.outline=np.array([[-.009,.009],[.009,.009],[.009,-.006],[.004,-.008],
                                   [.004,-.026],[-.004,-.026],[-.004,-.008],[-.009,-.006]])
            self.sources.extend([self.row[0][0]]*16)
            for a,b,c in [(0,1,2),(0,2,3),(0,3,6),(0,6,7),(6,3,4),(6,4,5)]:
                self.faces.extend([(n+a,n+b,n+c),(n+8+c,n+8+b,n+8+a)])
            for i in range(8):
                j=(i+1)%8
                self.faces.extend([(n+i,n+8+i,n+j),(n+j,n+8+i,n+8+j)])
        elif sim.cut=='CARGO':
            self.fabric=np.asarray(w.faces)
            self.pocket_grids=[]
            for sign in (-1,1):
                self.add_pocket(np.asarray(flat)[w.corners].reshape(-1,3,3)/self.scale,sign)
        self.neighbors=[set() for _ in self.sources]
        for f in self.faces:
            for a,b in zip(f,f[1:]+f[:1]):
                self.neighbors[a].add(b)
                self.neighbors[b].add(a)

    def add_pocket(self,flat,sign):
        # Unroll the front and rear cutting planes around the outer seam.
        # Locate a rectangular pouch grid in that chart, then carry every
        # attachment with barycentric weights as the underlying thigh moves.
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        u,y,z=flat.transpose(2,0,1)
        side=np.sign(y)
        dist=(np.interp(z,[-.92,-.67,-.396],[.282,.265,.273])-sign*u)*side
        verts=np.stack((dist,z,np.zeros_like(z)),axis=-1).reshape(-1,3)
        chart=BVHTree.FromPolygons(verts.tolist(),np.arange(len(verts)).reshape(-1,3).tolist(),all_triangles=True)
        n=len(self.sources)
        cols,rows=13,13
        count=cols*rows
        bind=[]
        weights=[]
        for j in range(rows):
            for i in range(cols):
                sample=Vector(((i-6)*.011,-.646+j*.014,0))
                hit,_,face,d=chart.find_nearest(sample)
                if d>.004:
                    raise ValueError("Keep the pocket grid inside the outer thigh panels")
                basis=verts[face*3:face*3+3].copy()
                basis[:,2]=1
                weight=np.linalg.solve(basis.T,[hit.x,hit.y,1])
                bind.append(self.fabric[face])
                weights.append(weight)
        self.sources.extend([int(a[np.argmax(b)]) for a,b in zip(bind,weights)]*2)
        # Two sheets share three gussets. The fourth edge is the open lip.
        def quad(a,b,c,d):
            if sign<0:
                b,d=d,b
            self.faces.extend([(a,b,c),(a,c,d)])
        for j in range(rows-1):
            for i in range(cols-1):
                a=n+j*cols+i
                quad(a,a+1,a+1+cols,a+cols)
                a+=count
                quad(a,a+cols,a+1+cols,a+1)
        for i in range(cols-1):
            a=n+i
            quad(a,a+count,a+count+1,a+1)
        for j in range(rows-1):
            a=n+j*cols
            quad(a,a+cols,a+cols+count,a+count)
            a+=cols-1
            quad(a,a+count,a+count+cols,a+cols)
        self.pocket_grids.append((np.asarray(bind),np.asarray(weights),cols,rows,sign))
        lip=np.arange(count-cols,count)
        self.pockets.append((None,None,lip,np.arange(n,n+count),np.arange(n+count,n+2*count)))

    def positions(self,x):
        sim=self.solver
        output=[x]
        if hasattr(sim,'zip'):
            a,b=self.row
            path=(x[a]+x[b])*.5
            # Collision relaxation must not pull apart the fastened row.
            locked=sim.zip.t<=sim.zip.closed+1e-8
            tangent=np.gradient(path,axis=0)
            across=np.cross(tangent,[0,-1,0])
            across/=np.maximum(np.linalg.norm(across,axis=1)[:,None],1e-8)
            delta=across[locked]*(.00036*self.scale)
            x[a[locked]]=path[locked]+delta
            x[b[locked]]=path[locked]-delta
            pos=sim.zip.closed*(len(path)-1)
            i=min(int(pos),len(path)-2)
            up=path[i+1]-path[i]
            center=path[i]+up*(pos-i)
            up/=max(np.linalg.norm(up),1e-8)
            side=np.cross(up,[0,-1,0])
            side/=max(np.linalg.norm(side),1e-8)
            normal=np.cross(side,up)
            shape=center+(self.outline[:,0,None]*side+self.outline[:,1,None]*up)*self.scale
            # Seat the slider against both tapes, allowing room for the pull.
            from mathutils.bvhtree import BVHTree
            cloth=BVHTree.FromPolygons(x.tolist(),sim.weld.faces,all_triangles=True)
            hardware=[tuple(k-self.base for k in f) for f in self.faces[len(sim.weld.faces):]]
            for offset in range(1,31):
                cap=np.vstack([shape+normal*(offset*.001+d)*self.scale for d in (0,.005)])
                if not BVHTree.FromPolygons(cap.tolist(),hardware,all_triangles=True).overlap(cloth):
                    break
            output.append(cap)
        if self.pockets:
            normals=np.zeros_like(x)
            a,b,c=x[self.fabric].transpose(1,0,2)
            for tri in self.fabric.T:
                np.add.at(normals,tri,np.cross(b-a,c-a))
            normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-8)
            for bind,weights,cols,rows,sign in self.pocket_grids:
                base=np.einsum('ij,ijk->ik',weights,x[bind])
                direction=np.einsum('ij,ijk->ik',weights,normals[bind])
                direction/=np.maximum(np.linalg.norm(direction,axis=1)[:,None],1e-8)
                t=np.repeat(np.linspace(0,1,rows),cols)
                depth=.015+.004*np.sin(t*np.pi)+(.005+.020*t**3)*sim.pocket_open
                output.extend([base+direction*depth[:,None]*self.scale,
                               base+direction*.004*self.scale])
        return np.vstack(output)


def assign_trim(mesh,base_faces,style):
    import bpy
    name='Atelier | Brass pull' if style=='JACKET' else 'Atelier | Pocket canvas'
    mat=bpy.data.materials.get(name)
    if not mat:
        mat=bpy.data.materials.new(name)
        mat.diffuse_color=(.97,.68,.25,1) if style=='JACKET' else (.19,.235,.116,1)
    if mesh.materials.find(name)<0:
        mesh.materials.append(mat)
    slot=mesh.materials.find(name)
    if style=='CARGO':
        seam_name="Atelier | Pocket binding"
        seam=bpy.data.materials.get(seam_name) or bpy.data.materials.new(seam_name)
        seam.diffuse_color=(.086,.114,.047,1.)
        if mesh.materials.find(seam_name)<0:
            mesh.materials.append(seam)
    for f in mesh.polygons:
        if f.index>=base_faces:
            f.material_index=slot
            if style=='CARGO':
                local=(f.index-base_faces)%648
                if local>=480 or local%48 in (0,1,44,45):
                    f.material_index=mesh.materials.find(seam_name)
            f.use_smooth=False
