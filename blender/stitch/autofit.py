# SPDX-License-Identifier: GPL-3.0-or-later
"""Section-based rest fit for upright complete human meshes, in world metres."""
from math import sin,cos,pi,sqrt
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import tools


def clamp(x):
    return min(1.,max(0.,x))


def interp(table,x):
    for a,b in zip(table,table[1:]):
        if x<=b[0]:
            t=clamp((x-a[0])/(b[0]-a[0]))
            return [p+t*(q-p) for p,q in zip(a[1:],b[1:])]
    return table[-1][1:]


class Avatar:
    def __init__(self,ctx,body):
        ev=body.evaluated_get(ctx.evaluated_depsgraph_get())
        vs=[ev.matrix_world@v.co for v in ev.data.vertices]
        if not ev.data.polygons:
            raise ValueError('Choose the complete avatar mesh')
        floor=min(p.z for p in vs)
        h=max(p.z for p in vs)-floor
        if not .7<h<2.8:
            raise ValueError('Expected an upright human in metres (0.7 to 2.8 m)')
        self.h=h
        self.scale=h/1.65
        self.ps=vs
        self.bands={k:[] for k in range(4,85)}
        for tri in ev.data.loop_triangles:
            ids=tuple(tri.vertices)
            levels=[int(100*(vs[i].z-floor)/h) for i in ids]
            for k in range(max(4,min(levels)),min(85,max(levels)+1)):
                self.bands[k].append(ids)
        head=[p.x for p in vs if p.z>floor+.9*h]
        self.mid=(min(head)+max(head))/2
        # Connected sections exclude hands even when they pass waist height.
        sections=[]
        for k in range(49,85):
            z=floor+h*k/100
            loops=self.slice(z,k)
            if not loops: continue
            center=[l for l in loops if min(v.x for v in l)<self.mid<max(v.x for v in l)]
            if not center: continue
            loop=max(center,key=lambda l:max(p.x for p in l)-min(p.x for p in l))
            xs=[p.x for p in loop]
            ys=[p.y for p in loop]
            sections.append((z,(max(xs)-min(xs))/2,min(ys),max(ys)))
        if len(sections)<22:
            raise ValueError('Cannot trace torso. Use a full body with continuous horizontal sections')
        candidates=[r for r in sections if .56<(r[0]-floor)/h<.64]
        if not candidates:raise ValueError('Cannot locate waist. Use a continuous body mesh')
        waist=min(candidates,key=lambda r:r[1]+.25*(r[3]-r[2]))
        self.origin=Vector((self.mid,(waist[2]+waist[3])/2,waist[0]))
        self.shoulder=floor+.842*h-waist[0]
        self.sections=[(z-waist[0],w,self.origin.y-y0,y1-self.origin.y) for z,w,y0,y1 in sections]
        self.vs=[p-self.origin for p in vs]
        cap=[p for p in self.vs if .068*h<abs(p.x)<.115*h and p.z>self.shoulder-.065*h]
        if not cap:raise ValueError('Unable to locate shoulder landmarks')
        top=max(p.z for p in cap)
        self.shoulder=max(self.shoulder,top+.012*h)
        band=[p.y for p in cap if p.z>top-.028*h]
        self.shoulder_y=sum(band)/len(band)
        self.tree=BVHTree.FromPolygons(self.vs,[tuple(f.vertices) for f in ev.data.polygons])
        self.reach=.755 if ctx.scene.stitch.soft_cut else .60
        self.arms={side:self.arm(side) for side in (-1,1)}
        self.floor=floor

    def slice(self,z,k):
        # Join intersections by shared triangle edges, independent of tessellation.
        adj={}
        pts={}
        for tri in self.bands[k]:
            hits=[]
            for a,b in zip(tri,tri[1:]+tri[:1]):
                p,q=self.ps[a],self.ps[b]
                if (p.z>z)==(q.z>z):continue
                edge=(min(a,b),max(a,b))
                pts[edge]=p.lerp(q,(z-p.z)/(q.z-p.z))
                hits.append(edge)
            if len(hits)==2:
                a,b=hits
                adj.setdefault(a,[]).append(b)
                adj.setdefault(b,[]).append(a)
        result=[]
        while adj:
            stack=[next(iter(adj))]
            loop=[]
            while stack:
                i=stack.pop()
                if i not in adj:continue
                loop.append(pts[i])
                for j in adj.pop(i,[]):
                    if j in adj:
                        stack.append(j)
            if len(loop)>3: result.append(loop)
        return result

    def legs(self):
        paths={-1:[],1:[]}
        for k in range(6,52,2):
            z=self.floor+self.h*k/100
            for loop in self.slice(z,k):
                xs=[p.x-self.origin.x for p in loop]
                if min(xs)<0<max(xs):continue
                ys=[p.y-self.origin.y for p in loop]
                width=(max(xs)-min(xs))*.5
                if width<.012*self.h:continue
                paths[1 if xs[0]>0 else -1].append((z-self.origin.z,
                    (max(xs)+min(xs))*.5,(max(ys)+min(ys))*.5,width,(max(ys)-min(ys))*.5))
        if min(map(len,paths.values()))<8:
            raise ValueError('Trousers need two separated legs')
        return paths

    def arm(self,side):
        h=self.h
        shoulder=self.shoulder
        start=Vector((.104*h,self.shoulder_y,shoulder-.055*h))
        pts=[Vector((side*p.x,p.y,p.z)) for p in self.vs if side*p.x>.115*h and p.z>shoulder-.34*h]
        if not pts: return []
        # Radial shells intersect the limb regardless of elbow bend or sleeve drop.
        end=max((p-start).length for p in pts)
        if end<.13*h: return []
        path=[(0,*start,.048*h)]
        for k in range(1,14):
            d=end*k*getattr(self,"reach",.60)/13
            ring=[p for p in pts if abs((p-start).length-d)<.012*h and p.x>start.x+d*.24]
            if len(ring)<4: continue
            low=Vector(tuple(min(p[i] for p in ring) for i in range(3)))
            high=Vector(tuple(max(p[i] for p in ring) for i in range(3)))
            center=(high+low)*.5
            r=min(.044*h,max(.016*h,sorted((p-center).length for p in ring)[int(.87*len(ring))]))
            path.append((d,*center,r))
        if len(path)<6:return []
        # The inner shells also cut through the shoulder cap. Ease out to the
        # first reliable biceps section and smooth sparse wrist measurements.
        path=[path[0]]+[p for p in path[1:] if p[0]>.056*h]
        return [path[0]]+[(p[0],*((a+2*b+c)/4 for a,b,c in zip(path[i-1][1:],p[1:],path[i+1][1:]))) for i,p in enumerate(path[1:-1],1)]+[path[-1]]


def tailor(obj,form,s):
    mesh=obj.data
    scale=form.scale
    height=form.shoulder
    # Let Ease control the extra room in hoodies and boxy tees too.
    relaxed=s.style=='HOODIE' or (s.style=='TEE' and not s.soft_cut)
    loose=s.ease/630+((.015 if s.relaxed_cut else .0015*min(s.ease,10)) if relaxed else 0)
    allowance=.005*scale+loose
    split=obj.get('split')
    skirt=s.style in {'SKIRT','BIAS','FLUTE'}
    dress=s.style in {'GOWN','DRESS','HIGHLOW','PEPLUM'}
    bottom=min(v.co.z for v in mesh.vertices)
    legs=form.legs() if s.style=='CARGO' else None
    shoulder_width=sum(path[0][1] for path in form.arms.values() if path)/max(1,sum(bool(p) for p in form.arms.values()))
    shoulder_width=max(.104*form.h,shoulder_width)
    for v,l in zip(mesh.vertices,mesh.attributes['stitch_layout'].data):
        u,t,part=l.vector
        if part in (3,4):
            side=1 if part==4 else -1
            path=form.arms[side]
            if not path:
                raise ValueError('Separate both arms from the torso in an A or T pose')
            length=min(s.sleeve_length/100,path[-1][0]) if s.sleeve_length else path[-1][0]*{'TEE':.42,'GOWN':.61}.get(s.style,1)
            obj['sleeve_length']=length
            d=length*u
            x,y,z,r=interp(path,d)
            around=2*pi*t
            ahead=Vector(interp(path,u*length+.05)[:3])
            behind=Vector(interp(path,u*length-.05)[:3])
            axis=(ahead-behind).normalized()
            across=Vector((0,-1,0)).cross(axis).normalized()
            if across.z<0:across=-across
            across=Vector((0,0,1)).lerp(across,clamp(u*length/.09)).normalized()
            depth=axis.cross(across).normalized()
            r=(min(r,(.043-.023*d/path[-1][0])*form.h)+allowance)*(1-(1-s.cuff)*clamp((u-.79)*7)*.85)
            if s.soft_cut:
                # Reduce excess ease progressively, preserving room at the biceps.
                finish=clamp((u-.56)/.35)
                finish=finish*finish*(3-2*finish)
                r*=1-s.taper*finish*(.20 if s.style in {'HOODIE','JACKET'} else .13)
            p=Vector((x,y,z))+r*(depth*sin(around)-across*cos(around))
            v.co=side*p.x,p.y,p.z
        elif part==5:
            v.co*=scale
            v.co.z+=height-s.height/100*scale
        elif part in (6,7):
            side=1 if part==7 else -1
            path=legs[side]
            z=path[-1][0]*(1-u)+path[0][0]*u
            cx,cy,rx,ry=interp(path,z)
            angle=2*pi*(t-1/3)
            extra=allowance+.01*scale
            p=Vector((cx+side*(rx+extra)*cos(angle),cy+(ry+extra)*sin(angle),z))
            v.co=(v.co*scale).lerp(p,clamp(u*6))
        elif part==8:
            v.co*=scale
        else:
            z=v.co.z
            if z<0 and s.style in {'JACKET','HOODIE','TEE','TOP'}:
                z*=s.fit_hem*.01/abs(bottom)
            w,front,back=interp(form.sections,min(z,height*.45))
            if z>0:w=min(w,.096*form.h)
            a=abs(u)
            if legs:
                v.co.z*=scale
                continue
            if dress or skirt:
                fullness=clamp(-z/max(.01,-bottom))
                w+=fullness*s.flare/310
                front+=fullness*s.flare/470
                back+=fullness*s.flare/470
                ripple=.006*s.gathers*fullness*cos(s.pleats*pi*u)
                w+=ripple
                front+=ripple
                back+=ripple
            lift=clamp((z/height-.51)/.43)
            w=(w+allowance)*(1-lift)+(shoulder_width+.25*allowance)*lift
            sign=1 if v.co.x>0 else -1
            x=w*sin(pi*a/2)
            if part==-1 and split:
                x+=s.opening*.005*(1-a)**2
            y=(back+allowance if part>0 else -front-allowance)*max(0,cos(pi*a/2))**.85
            if part==0:
                y=form.shoulder_y*clamp(z/height*1.65)
                if t>.99 and not skirt:z=height-scale*(.024*a+.009*a*a)
            else:
                y+=part*.069*scale*a**5*sin(pi*t)
                y*=1-t**5*(.17+.69*a)
                y+=form.shoulder_y*lift*(.5+.5*a)
            v.co=sign*x,y,z
            mesh.attributes['stitch_grain'].data[v.index].vector.z=z
    # Correct local clearance without remeshing or losing sewing indices.
    edges=[tuple(e.vertices) for e in mesh.edges]
    blend=[]
    for l in mesh.attributes['stitch_layout'].data:
        u,t,part=l.vector
        blend.append(.76*clamp((.68-u)*3) if part in (3,4) else .74*clamp((abs(u)-.55)*4)*clamp(t*5+.55) if abs(part)<=1 else 0.)
    for _ in range(9):
        coords=[v.co.copy() for v in mesh.vertices]
        sums=[Vector() for v in coords]
        counts=[0]*len(coords)
        for a,b in edges:
            sums[a]+=coords[b]
            sums[b]+=coords[a]
            counts[a]+=1
            counts[b]+=1
        for v in mesh.vertices:
            j=v.index
            if blend[j] and counts[j]:
                v.co=coords[j].lerp(sums[j]/counts[j],blend[j])
    # Resolve back/front ambiguity at the armhole before nearest-face projection.
    for v,l in zip(mesh.vertices,mesh.attributes['stitch_layout'].data):
        u,t,part=l.vector
        if part in (-1,1) and t>.04:
            side=part
        elif part in (3,4) and u<.46 and abs(sin(2*pi*t))>.25:
            side=-1 if t<.5 else 1
        else:continue
        p=v.co
        hit=form.tree.ray_cast(Vector((p.x,side*form.h,p.z)),Vector((0,-side,0)))[0]
        if hit and abs(hit.y-p.y)<.115*scale and (p.y-hit.y)*side<allowance:
            p.y=hit.y+side*allowance
    for _ in range(5):
        offsets=[]
        for v in mesh.vertices:
            pt,n,_,d=form.tree.find_nearest(v.co)
            offsets.append(n*max(0,allowance*.78-(v.co-pt).dot(n)))
        smooth=[p*4 for p in offsets]
        weights=[4]*len(offsets)
        for a,b in edges:
            smooth[a]+=offsets[b]
            smooth[b]+=offsets[a]
            weights[a]+=1
            weights[b]+=1
        for v in mesh.vertices:
            v.co+=smooth[v.index]/weights[v.index]
    # Bridge small abdominal hollows rather than copying the navel into the
    # front panel. Only move fabric outwards, preserving the cut at the sides.
    if s.style in {'TOP','TEE','JACKET','HOODIE'}:
        span=.034*scale
        for v,l in zip(mesh.vertices,mesh.attributes['stitch_layout'].data):
            if l.vector.z!=-1:continue
            x,y,z=v.co
            fade=clamp((.11*scale-abs(x))/span)*clamp((.14*scale-abs(z))/span)
            if not fade:continue
            for dx,dz in ((span,0),(0,span)):
                samples=[form.tree.ray_cast(Vector((x+k*dx,-form.h,z+k*dz)),Vector((0,1,0)))[0]
                         for k in (-1,1)]
                if all(p is not None for p in samples):
                    depth=(samples[0].y+samples[1].y)*.5-allowance
                    v.co.y=min(v.co.y,y-fade*clamp((y-depth)/(.01*scale))*.01*scale)
    for v,d in zip(mesh.vertices,mesh.attributes['stitch_original'].data):
        d.vector=v.co
    if s.body.find_armature():
        anchors=obj.vertex_groups['Anchors']
        for i,l in enumerate(mesh.attributes['stitch_layout'].data):
            u,t,part=l.vector
            if part in (3,4):
                anchors.add([i],.28+.56*clamp((u-.68)*4),'REPLACE')
            elif abs(part)<=1 and t>.15 and abs(u)>.48:
                anchors.add([i],max(.45,min(1,t)),'REPLACE')
    mesh.update()
    obj['stitch_fitted']=True
    obj['shoulder_height']=height


class STITCH_OT_fit(bpy.types.Operator):
    bl_idname='stitch.fit_avatar'
    bl_label='Auto fit to avatar'
    bl_options={'REGISTER','UNDO'}

    draft_only:bpy.props.BoolProperty(options={'SKIP_SAVE','HIDDEN'})
    use_draft:bpy.props.BoolProperty(options={'SKIP_SAVE','HIDDEN'})

    def execute(self,ctx):
        from . import draft,sew
        s=ctx.scene.stitch
        body=s.body or ctx.object
        if not body or body.type!='MESH' or ctx.mode!='OBJECT':
            self.report({'ERROR'},'Choose the full body in Object Mode')
            return {'CANCELLED'}
        src=ctx.object if self.use_draft else None
        if self.use_draft and (not src or 'pattern_count' not in src or src==body):
            self.report({'ERROR'},'Choose an avatar and select a flat preset draft')
            return {'CANCELLED'}
        created=[]
        saved=ctx.scene.cursor.location.copy()
        try:
            ctx.view_layer.update()
            avatar=Avatar(ctx,body)
            ctx.scene.cursor.location=avatar.origin
            s.body=body
            s.height=avatar.shoulder*100
            for key,z in [('chest',avatar.shoulder*.48),('waist',0),('hips',-.145*avatar.scale)]:
                r,a,b=interp(avatar.sections,z)
                t=(a+b)/2
                setattr(s,key,100*pi*(3*(r+t)-sqrt((3*r+t)*(r+3*t))))
            if src is None:
                draft(ctx,s)
                if self.draft_only:
                    ctx.view_layer.update()
                    ctx.object.location.x-=ctx.object.dimensions.x*.5+avatar.h*.5
                    return {'FINISHED'}
                src=ctx.object
                created.append(src)
            else:
                s.style=src['cut']
            sew(ctx,src)
            obj=ctx.object
            created.append(obj)
            obj.location=avatar.origin
            if self.use_draft:
                # Fit the base once, then carry edits into the fitted frame.
                rest=sew(ctx,src,reference=True)
                edits=[v.co-p for v,p in zip(obj.data.vertices,rest)]
                for v,p in zip(obj.data.vertices,rest):v.co=p
            tailor(obj,avatar,s)
            if s.soft_cut:
                from . import drape_finish
                drape_finish.shape(obj,s)
            if self.use_draft:
                mesh=obj.data
                for v,l,d,original in zip(mesh.vertices,mesh.attributes['stitch_layout'].data,
                                          edits,mesh.attributes['stitch_original'].data):
                    u,t,part=l.vector
                    if part in (3,4):
                        side=1 if part==4 else -1
                        path=avatar.arms[side]
                        dist=obj['sleeve_length']*u
                        axis=Vector(interp(path,dist+.04)[:3])-Vector(interp(path,dist-.04)[:3])
                        axis.x*=side
                        if axis.length:
                            d=Vector((side*cos(src['angle']),0,-sin(src['angle']))).rotation_difference(axis.normalized()) @ d
                    elif part==5 and s.soft_cut and s.hood_down:
                        d=Vector((d.x,-d.y,-d.z))
                    v.co+=d
                    original.vector=v.co
                mesh.update()
            ctx.view_layer.update()
            if body.find_armature():
                tools.rig(ctx,obj,body)
            elif not body.parent:
                obj.parent=body
                obj.matrix_parent_inverse=body.matrix_world.inverted_safe()
            guard=obj.modifiers.new('Fit | Clearance','SHRINKWRAP')
            guard.target=body
            guard.wrap_method='NEAREST_SURFACEPOINT'
            guard.wrap_mode='OUTSIDE'
            guard.offset=.009*avatar.scale
            for k in range(s.fit_passes):
                surface=obj.modifiers.new('Fit | Refine','SUBSURF')
                surface.subdivision_type='CATMULL_CLARK' if k==0 else 'SIMPLE'
                surface.levels=surface.render_levels=1
                if k:
                    relax=obj.modifiers.new('Fit | Soften','SMOOTH')
                    relax.factor=.47
                    relax.iterations=2
                correction=obj.modifiers.new('Fit | Clearance','SHRINKWRAP')
                correction.target=body
                correction.wrap_method='NEAREST_SURFACEPOINT'
                correction.wrap_mode='OUTSIDE'
                correction.offset=.008*avatar.scale
            if s.fit_passes:
                margin=obj.vertex_groups.new(name='Fit | Shoulder allowance')
                for v,d in zip(obj.data.vertices,obj.data.attributes['stitch_layout'].data):
                    u,t,part=d.vector
                    factor=1 if part in (3,4) else clamp(abs(u)*5)*clamp(v.co.z/avatar.shoulder*3)
                    if factor>0:margin.add([v.index],factor,'REPLACE')
                ease=obj.modifiers.new('Fit | Shoulder allowance','DISPLACE')
                ease.vertex_group=margin.name
                ease.mid_level=0
                ease.strength=.0028*avatar.scale
            if s.soft_cut:
                drape_finish.simulate(obj,s)
            ctx.view_layer.update()
        except (ValueError,RuntimeError) as exc:
            for o in reversed(created):bpy.data.objects.remove(o,do_unlink=True)
            if self.use_draft:
                src.hide_set(False)
                src.hide_render=False
            tools.activate(ctx,src if self.use_draft else body)
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        finally:
            ctx.scene.cursor.location=saved
        return {'FINISHED'}

