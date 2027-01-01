# SPDX-License-Identifier: GPL-3.0-or-later
"""Pattern geometry and interactive position-based cloth preview."""
import math
import json
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from .freeform import cloth_grid
from .contact import check_folds, separate


def curve(piece, i):
    pts = piece["points"]
    a, b = Vector(pts[i]), Vector(pts[(i+1)%len(pts)])
    c = piece["handles"].get(str(i))
    if c is None:
        return [a,b]
    c = Vector(c)
    return [a.lerp(c,k/10).lerp(c.lerp(b,k/10),k/10) for k in range(11)]


def _panel(p,step,slot,rows):
    points,faces,uv,runs,folds,stiffness=[],[],[],{},[],[]
    check_folds(p["lines"])
    paths = [curve(p,i) for i in range(len(p["points"]))]
    poly = [v for path in paths for v in path[:-1]]
    coords,tris,low,span = cloth_grid(poly,step)
    side = 1 if slot%2 else -1
    side_plane = p.get("side_plane",False)
    dx,dz = p.get("offset",(0,0))
    if 'basis' in p:
        origin,x_axis,y_axis=map(Vector,p['basis'])
        origin+=x_axis.cross(y_axis)*p['depth']
    for v in coords:
        u,h = v.x+dx,v.y+dz
        if 'basis' in p:
            points.append(tuple(origin+x_axis*u+y_axis*h))
            continue
        points.append((side*p["depth"],u,h) if side_plane else (u,side*p["depth"],h))
    uv.extend((((v.x-low.x)*.94/span+slot%2)/2,
               ((v.y-low.y)*.94/span+slot//2)/rows) for v in coords)
    faces.extend(tuple(i for i in (f[::-1] if (side>0)!=side_plane and "basis" not in p else f)) for f in tris)
    angle = math.radians(p["angle"])
    axis = Vector((math.sin(angle),math.cos(angle)))
    edges = {tuple(sorted((a,b))) for f in tris for a,b in zip(f,f[1:]+f[:1])}
    for a,b in sorted(edges):
        w = (coords[a]-coords[b]).normalized().dot(axis)**2
        stiffness.append((a,b,w*p["warp"]+(1-w)*p["weft"]))
    tree = KDTree(len(coords))
    for j,v in enumerate(coords):
        tree.insert((v.x,v.y,0),j)
    tree.balance()
    def nearest(v):
        return tree.find((v.x,v.y,0))[1]
    for i,path in enumerate(paths):
        run = []
        for a,b in zip(path,path[1:]):
            n = max(1,round((a-b).length/step))
            run.extend(nearest(a.lerp(b,k/n)) for k in range(n))
        runs[i] = run+[nearest(path[-1])]
    for kind,start,end,width in p["lines"]:
        a,b = Vector(start),Vector(end)
        d = b-a
        normal = Vector((-d.y,d.x)).normalized()
        count = max(1,round(d.length/step))
        for j in range(count+1):
            t = j/count
            center = a.lerp(b,t)
            offset = normal*width*(1-t if kind=='Dart' else 1)
            if kind=='Line':
                if j:
                    folds.append((nearest(a.lerp(b,(j-1)/count)),nearest(center),.92))
            else:
                l,r = nearest(center-offset),nearest(center+offset)
                if l!=r:
                    folds.append((l,r,0.))
    return points,faces,uv,runs,folds,stiffness,np.asarray(coords,dtype=float)


def build(data, step, panel_ids=None, cache=None):
    points, faces, uv, runs, folds, stiffness = [], [], [], {}, [], []
    rows=(len(data["pieces"])+1)//2
    for slot,p in enumerate(data["pieces"]):
        # Local indices keep subsequent panels reusable when a cut changes size.
        if cache is None:
            geom=_panel(p,step,slot,rows)
        else:
            key=(step,rows,json.dumps(p,sort_keys=True))
            if slot not in cache or cache[slot][0]!=key:
                cache[slot]=(key,_panel(p,step,slot,rows))
            geom=cache[slot][1]
        verts,tris,tex,paths,creases,springs,_=geom
        base=len(points)
        if panel_ids is not None:panel_ids.extend([slot]*len(verts))
        points.extend(verts)
        uv.extend(tex)
        faces.extend((base+a,base+b,base+c) for a,b,c in tris)
        stiffness.extend((base+a,base+b,k) for a,b,k in springs)
        folds.extend((base+a,base+b,k) for a,b,k in creases)
        for i,path in paths.items():
            runs[slot,i]=[base+j for j in path]
    links = set()
    for left,right,flip in data["seams"]:
        a,b = runs[tuple(left)],runs[tuple(right)]
        if flip:
            b = b[::-1]
        n = max(len(a),len(b))-1
        for k in range(n+1):
            i,j = a[round(k*(len(a)-1)/n)],b[round(k*(len(b)-1)/n)]
            if i!=j:
                links.add(tuple(sorted((i,j))))
    return points,faces,uv,stiffness,folds,sorted(links)


class Cloth:
    def __init__(self, geom, collider, origin):
        points,_,_,fabric,folds,links = geom
        self.x = np.asarray(points,dtype=float)
        self.old = self.x.copy()
        self.origin = Vector(origin)
        self.collider = collider
        self.groups = []
        self.links = links
        self.weld = None
        self.faces = geom[1]
        self.exclude = [{i} for i in range(len(points))]
        for i,j in links+[(a,b) for a,b,_ in fabric+folds]:
            self.exclude[i].add(j)
            self.exclude[j].add(i)
        self.pin = np.zeros(len(points))
        self.clearance = np.zeros(len(points))
        self.relief = np.zeros(len(points))
        self.targets = self.x.copy()
        self.binding = None
        self.contact = True
        self._correction=np.empty_like(self.x)
        # Opposite vertices across interior edges limit hinge collapse.
        opposite = {}
        bend = []
        for face in self.faces:
            a,b,c = face
            for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
                edge = (min(i,j),max(i,j))
                if edge in opposite:
                    bend.append((opposite[edge],k,.18,1.))
                else:
                    opposite[edge] = k
        self.fabric_groups=int(bool(fabric))+int(bool(bend))
        self.sculpt_rest=None
        for rows in ([(i,j,k,1.) for i,j,k in fabric],bend,
                     [(i,j,.8,r) for i,j,r in folds]+[(i,j,.95,0.) for i,j in links]):
            if not rows:
                continue
            a,b,k,r = map(np.array,zip(*rows))
            rest = np.linalg.norm(self.x[a]-self.x[b],axis=1)*r
            degree = np.bincount(np.r_[a,b],minlength=len(points))
            self.groups.append((a,b,k,rest,np.maximum(2,degree)[:,None],np.r_[a,b]))

    def arrange(self,data,panel_ids):
        """Start each flat sheet outside the avatar along its own depth axis."""
        if not self.collider:
            return
        for i,v in enumerate(self.x):
            p = data["pieces"][panel_ids[i]]
            if 'basis' in p:
                continue  # Explicit world-space arrangement from selected planes.
            axis = 0 if p.get("side_plane") else 1
            direction = Vector((0.,0.,0.))
            direction[axis] = 1 if v[axis]>0 else -1
            start = Vector(v)+self.origin
            start[axis] = self.origin[axis]+direction[axis]*2
            hit,_,_,_ = self.collider.tree.ray_cast(start,-direction,4.)
            if hit is not None:
                v[axis] = direction[axis]*max(abs(v[axis]),direction[axis]*(hit[axis]-self.origin[axis])+.025)
        self.old = self.x.copy()
        self.targets = self.x.copy()

    def follow(self,body):
        # Keep a fast knee from crossing the hem in one animation tick.
        # Interpolate only the collider, with all contacts solved on each step.
        if (hasattr(self,'relax_faces') and self.collider.faces==body.faces
                and self.collider.xyz.shape==body.xyz.shape):
            from copy import copy
            start=self.collider.xyz
            travel=body.xyz-start
            z=(start[:,2]-self.origin.z)/self.scale
            near=(z>-.68)&(z<.15)
            if near.any():
                distance=np.linalg.norm(travel[near],axis=1).max()
                steps=min(8,int(np.ceil(distance/(.038*self.scale))))
                for i in range(1,steps):
                    midway=copy(body)
                    midway.xyz=start+travel*(i/steps)
                    midway._points=midway._tree=midway._tri_tree=None
                    self._transport(midway)
                    self.advance()
        self._transport(body)

    def _transport(self,body):
        if self.collider and self.collider.faces == body.faces and len(self.collider.xyz)==len(body.xyz):
            if self.binding is None:
                self.binding = self.collider.bind(self.x,self.origin)
            a,old = self.collider.frames(self.binding)
            b,new = body.frames(self.binding)
            rotation = old.transpose(0,2,1) @ new
            def carry(p):
                return np.einsum('ni,nij->nj',p+np.asarray(self.origin)-a,rotation)+b-np.asarray(self.origin)
            delta = carry(self.x)-self.x
            if hasattr(self,"wrap"):
                self.wrap.transport(self,body,delta)
            self.x += delta
            self.old += delta
            self.targets = carry(self.targets)
        else:
            self.binding = None
        self.collider = body
        if hasattr(self,"skirt"):
            self.skirt.guide(self,body)

    def advance(self, grab=None):
        x = self.x
        velocity = np.clip((x-self.old)*.92,-.012,.012)
        self.old = x.copy()
        x += velocity
        x[:,2] -= .00065
        if hasattr(self,"wrap"):self.wrap.friction(self)
        if self.sculpt_rest is not None:self.sculpt_rest.bend(self)
        self.accelerated=False
        if (getattr(self,'live_preview',False) and self.contact and self.collider and
                grab is None and not hasattr(self,'skirt') and not hasattr(self,'zip') and
                self.groups and self.faces and x.flags.c_contiguous and x.dtype==np.float64):
            from .preview import Preview,lib
            if lib:
                # Rebuild contact trees when switching from initial drape
                # to welded, whole-garment strain projection.
                if not hasattr(self,'preview') or self.preview.dynamic!=getattr(self,'dynamic_relax',False):
                    self.preview=Preview(self)
                self.preview.solve(self)
                self.accelerated=True
                return x
        for iteration in range(12):
            for a,b,k,rest,degree,indices in self.groups:
                d = x.take(b,axis=0)-x.take(a,axis=0)
                length = np.maximum(np.linalg.norm(d,axis=1),1e-9)
                delta = d*(k*np.clip(length-rest,-.012,.012)/length)[:,None]
                # Accumulate repeated endpoints in native code in the same order.
                both=np.concatenate((delta,-delta))
                for axis in range(3):
                    self._correction[:,axis]=np.bincount(indices,weights=both[:,axis],minlength=len(x))
                x += self._correction/degree
            if grab:
                i,target = grab
                x[i] += np.clip(np.asarray(target)-x[i],-.025,.025)
            if self.contact and iteration==11:
                separate(x,self.faces,self.exclude)
            x += (self.targets-x)*self.pin[:,None]
            if hasattr(self,"skirt"):
                self.skirt.apply(x)
            if hasattr(self,"zip"):
                self.zip.constrain(x)
            if self.weld:
                self.weld.project(x)
            if self.collider and iteration in (5,11):
                for i,v in enumerate(x):
                    q = Vector(v)+self.origin
                    hit,n,_,dist = self.collider.find_nearest(q,.045)
                    if hit is not None:
                        margin = .015+self.clearance[i]+self.relief[i]
                        if self.sculpt_rest is not None:margin+=self.sculpt_rest.margin[i]
                        if (q-hit).dot(n)<margin:
                            x[i] = hit+n*margin-self.origin
        if self.collider and hasattr(self.collider,"resolve_faces"):
            if self.weld:
                surface = self.weld.reduce(x)
                if hasattr(self,"relax_faces"):
                    from .relax import limit
                    limit(self,surface)
                self.collider.resolve_faces(surface,self.weld.faces,self.origin)
                self.weld.relax_contacts(surface,self.collider,self.origin)
                x[:] = surface[self.weld.index]
            else:
                self.collider.resolve_faces(x,self.faces,self.origin)
        return x

