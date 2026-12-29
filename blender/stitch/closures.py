# SPDX-License-Identifier: GPL-3.0-or-later
"""Native cloth sewing constraints and deformation-aware accessory bindings."""
import json
from math import ceil, pi, sin, cos
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy.props import FloatProperty, BoolProperty, EnumProperty, IntProperty
from .tools import activate
from .accessories import Builder, Route, rounded

TAG='stitch_fastener'
BUTTON=1
ZIP=2
OUT=Vector((0,-1,0))
X=Vector((1,0,0))
Z=Vector((0,0,1))


class ClosureSettings(bpy.types.PropertyGroup):
    amount: FloatProperty(name="Zipped",subtype='PERCENTAGE',min=0,max=100,default=75,options=set())
    pitch: FloatProperty(name="Tooth spacing (mm)",min=2,max=15,default=4)
    width: FloatProperty(name="Tape width (mm)",min=3,max=36,default=9)
    gauge: FloatProperty(name="Teeth and pull scale",min=.35,max=1.6,default=.62)
    sides: IntProperty(name="Round detail",min=6,max=20,default=10)
    metal: EnumProperty(name="Zip metal",items=[('GOLD','Brass',''),('SILVER','Nickel',''),('BLACK','Blackened steel','')])
    force: FloatProperty(name="Sewing force limit",min=.1,max=100,default=12)
    follow: BoolProperty(name="Follow cloth",default=True)
    fasten: BoolProperty(name="Fasten across opening",default=True)
    reverse: BoolProperty(name="Close from top",default=False)


def cloth(obj):
    return next((m for m in obj.modifiers if m.type=='CLOTH'),None) if obj else None


def editable(ctx,obj):
    if obj and obj.get('stitch_motion'):
        raise ValueError("Use the animated closure controls on the garment")
    mod=cloth(obj)
    if not mod:
        raise ValueError("Select the live cloth garment or return to its editable source")
    if mod.point_cache.is_baked:
        raise ValueError("Free the cloth bake before changing fasteners")
    if ctx.scene.frame_current!=mod.point_cache.frame_start:
        raise ValueError(f"Go to frame {mod.point_cache.frame_start} before changing fasteners")
    if obj.data.users>1:
        raise ValueError("Make the garment mesh single-user first")
    return mod


def selection_paths(obj):
    bm=bmesh.from_edit_mesh(obj.data)
    bm.verts.index_update()
    remaining={v for v in bm.verts if v.select}
    paths=[]
    def neighbors(v):
        return [e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in remaining]
    while remaining:
        start=next((v for v in remaining if len(neighbors(v))==1),None)
        if start is None:
            raise ValueError("Select two open boundary chains")
        path=[]
        while start:
            path.append(start.index)
            remaining.remove(start)
            following=neighbors(start)
            if len(following)>1:
                raise ValueError("Branching boundary. Select two separate edge chains")
            start=following[0] if following else None
        paths.append(path)
    if len(paths)!=2:
        raise ValueError("Select two open boundary chains")
    return paths


def pairs(obj):
    mesh=obj.data
    vs=mesh.vertices
    if obj.get('stitch_opening'):
        paths=json.loads(obj['stitch_opening'])
        if max(max(p) for p in paths)>=len(vs):
            raise ValueError("Geometry changed. Mark the opening again")
    elif obj.get('split',obj.get('cut')=='JACKET') and mesh.attributes.get('stitch_layout'):
        paths=[[],[]]
        # Side membership must survive sculpting, translating the pattern
        # away from the origin and closing the two plackets together.
        original=mesh.attributes.get('stitch_original')
        for i,d in enumerate(mesh.attributes['stitch_layout'].data):
            u,_,part=d.vector
            if abs(u)<1e-5 and part== -1:
                x=original.data[i].vector.x if original else vs[i].co.x
                paths[int(x>0)].append(i)
        for path in paths:
            path.sort(key=lambda i:vs[i].co.z)
    else:
        raise ValueError("Use an open-front garment or mark two boundary chains in Edit Mode")
    if min(map(len,paths))<2:
        raise ValueError("Opening needs two edges with at least two vertices each")
    a,b=paths
    if sum(vs[i].co.x for i in a)/len(a)>sum(vs[i].co.x for i in b)/len(b):
        a,b=b,a
    if vs[a[0]].co.z>vs[a[-1]].co.z:
        a=a[::-1]
    def cost(b):
        return sum((vs[a[k]].co-vs[b[k]].co).length for k in (0,-1))
    if cost(b[::-1])<cost(b):
        b=b[::-1]
    count=max(len(a),len(b))
    return [(a[round(k*(len(a)-1)/(count-1))],b[round(k*(len(b)-1)/(count-1))]) for k in range(count)]


def existing(obj,kind):
    if obj.data.is_editmode:
        bm=bmesh.from_edit_mesh(obj.data)
        layer=bm.edges.layers.int.get(TAG)
        return [tuple(v.index for v in e.verts) for e in bm.edges
                if layer and e.is_wire and e[layer]==kind]
    attr=obj.data.attributes.get(TAG)
    return [tuple(e.vertices) for e in obj.data.edges
            if attr and e.is_loose and attr.data[e.index].value==kind]


def protect_edges(obj):
    """Keep post-simulation smoothing from spreading closed panels apart."""
    for name in ('Atelier | Relax','Motion | Relax'):
        protect_modifier(obj,obj.modifiers.get(name))


def protect_modifier(obj,mod):
    if not mod:
        return
    name='Stitch | Closed edges' if obj.vertex_groups.get('Stitch | Closed edges') else 'Stitches — Atelier | Closed edges'
    if mod.vertex_group and mod.vertex_group!=name:
        return
    group=obj.vertex_groups.get(name)
    ids={i for kind in (BUTTON,ZIP) for pair in existing(obj,kind) for i in pair}
    if obj.get('stitch_motion'):
        ids.update(i for p in pairs(obj) for i in p)
    if group:
        group.remove(list(range(len(obj.data.vertices))))
    if ids:
        group=group or obj.vertex_groups.new(name=name)
        group.add(list(ids),1,'REPLACE')
        mod.vertex_group=group.name
        mod.invert_vertex_group=True
    else:
        mod.vertex_group=''
        mod.invert_vertex_group=False


def springs(ctx,obj,kind,links):
    mod=editable(ctx,obj)
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        layer=bm.edges.layers.int.get(TAG) or bm.edges.layers.int.new(TAG)
        for edge in list(bm.edges):
            if edge.is_wire and edge[layer]==kind:
                bm.edges.remove(edge)
        for i,j in links:
            edge=bm.edges.get((bm.verts[i],bm.verts[j]))
            if edge:
                if edge[layer]==kind:
                    continue
                raise ValueError("Another seam or closure occupies this edge. Remove it first")
            edge=bm.edges.new((bm.verts[i],bm.verts[j]))
            edge[layer]=kind
        use=any(e.is_wire and e[layer] in (BUTTON,ZIP) for e in bm.edges)
        bm.to_mesh(obj.data)
    finally:
        bm.free()
    obj.data.update()
    protect_edges(obj)
    if use:
        if 'stitch_original_force' not in obj:
            obj['stitch_original_force']=mod.settings.sewing_force_max
            obj['stitch_original_sewing']=mod.settings.use_sewing_springs
        mod.settings.use_sewing_springs=True
        mod.settings.sewing_force_max=ctx.scene.stitch_closures.force
    elif 'stitch_original_force' in obj:
        mod.settings.sewing_force_max=obj.pop('stitch_original_force')
        mod.settings.use_sewing_springs=bool(obj.pop('stitch_original_sewing'))
    obj.update_tag()
    ctx.view_layer.update()
    # Changing loose edges can reorder the evaluated subdivision vertices.
    # Rebuild our binds at the rest frame while the detail meshes are intact.
    for detail in obj.children:
        if detail.get('stitch_zip') or detail.get('stitch_follow')!='FLEX':
            continue
        follow=detail.modifiers.get('Stitches — Atelier | Follow cloth') or detail.modifiers.get('Stitch | Follow cloth')
        if not follow or follow.target!=obj or not follow.is_bound:
            continue
        with ctx.temp_override(object=detail,active_object=detail):
            bpy.ops.object.surfacedeform_bind(modifier=follow.name)
            ctx.view_layer.update()
            bpy.ops.object.surfacedeform_bind(modifier=follow.name)
            if not follow.is_bound:
                raise ValueError('Rebind the surface detail '+detail.name)


def button_links(obj,positions,side=None):
    rows=pairs(obj)
    vs=obj.data.vertices
    if side is not None:
        return [min(rows,key=lambda ij:abs(vs[ij[side]].co.z-p.z)) for p in positions]
    return [min(rows,key=lambda ij:min((vs[i].co-p).length_squared for i in ij)) for p in positions]


def rigid(ctx,ob,target,anchor=None):
    """Use Blender's three-vertex parent so the local cloth tangent rotates the part."""
    ctx.view_layer.update()
    world=ob.matrix_world.copy()
    local=target.matrix_world.inverted_safe()@world.translation if anchor is None else anchor
    mesh=target.data
    evaluated=target.evaluated_get(ctx.evaluated_depsgraph_get()).data
    if len(evaluated.vertices)==len(mesh.vertices) and len(evaluated.polygons)==len(mesh.polygons):
        mesh=evaluated
    mesh.calc_loop_triangles()
    tris=[tuple(t.vertices) for t in mesh.loop_triangles]
    if not tris:
        raise ValueError("Target has no fabric triangles")
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],tris,all_triangles=True)
    _,_,index,_=tree.find_nearest(local)
    if index is None:
        raise ValueError("Could not find an attachment triangle")
    ob.parent=target
    ob.parent_type='VERTEX_3'
    ob.parent_vertices=tris[index]
    ob.matrix_parent_inverse=Matrix.Identity(4)
    ob.matrix_basis=Matrix.Identity(4)
    ctx.view_layer.update()
    ob.matrix_parent_inverse=ob.matrix_world.inverted_safe()@world
    ob['stitch_follow']='RIGID'
    ctx.view_layer.update()


def bind(ctx,ob,target,flex=False,anchor=None):
    if flex and ob.type=='MESH':
        ctx.view_layer.update()
        world=ob.matrix_world.copy()
        ob.parent=target
        ob.parent_type='OBJECT'
        ob.matrix_world=world
        mod=ob.modifiers.new('Stitches — Atelier | Follow cloth','SURFACE_DEFORM')
        mod.target=target
        activate(ctx,ob)
        ctx.view_layer.update()
        try:
            bpy.ops.object.surfacedeform_bind(modifier=mod.name)
            if mod.is_bound:
                ob['stitch_follow']='FLEX'
                return 'FLEX'
        except RuntimeError:
            pass
        ob.modifiers.remove(mod)
    rigid(ctx,ob,target,anchor)
    return 'RIGID'


def detach(ctx,ob):
    if ob.get('stitch_zip'):
        raise ValueError("Use Remove zip on the garment to detach zipper hardware")
    if ob.get('fastened'):
        toggle(ctx,ob.parent,[ob],False)
    ob.pop('stitch_pair',None)
    ctx.view_layer.update()
    world=ob.matrix_world.copy()
    for m in list(ob.modifiers):
        if m.type=='SURFACE_DEFORM' and m.name.startswith(("Stitch | Follow","Stitches — Atelier | Follow")):
            ob.modifiers.remove(m)
    ob.parent=None
    ob.parent_type='OBJECT'
    ob.matrix_parent_inverse=Matrix.Identity(4)
    ob.matrix_world=world
    ob.pop('stitch_follow',None)


def row_items(obj):
    return [c for c in obj.children if c.get('accessory') in {'BUTTON','SNAP'}]


def toggle(ctx,obj,items,close):
    editable(ctx,obj)
    if not items:
        raise ValueError("No buttons or snaps on this garment")
    ctx.view_layer.update()
    links=button_links(obj,[obj.matrix_world.inverted_safe()@o.matrix_world.translation for o in items])
    current={tuple(sorted(p)) for p in existing(obj,BUTTON)}
    for ob,pair in zip(items,links):
        key=tuple(sorted(ob.get("stitch_pair",pair)))
        if close:
            current.add(key)
        else:
            current.discard(key)
    springs(ctx,obj,BUTTON,sorted(current))
    for ob,pair in zip(items,links):
        if 'stitch_pair' not in ob:
            ob['stitch_pair']=list(pair)
        ob['fastened']=close
        if not ob.get('stitch_follow'):
            rigid(ctx,ob,obj)
    activate(ctx,obj)


def hardware(ctx,b,name,obj,origin):
    s=ctx.scene.stitch_closures
    alloy={'GOLD':(.83,.47,.16),'SILVER':(.68,.74,.83),'BLACK':(.07,.084,.10)}[s.metal]
    materials=[('Zip tape',(.025,.032,.043),0,.84),('Zip teeth',alloy,.91,.24),
               ('Edge cord',(.058,.066,.081),0,.68)]
    ob=b.build(ctx,name=name,materials=materials)
    ob.parent=obj
    ob.location=origin
    ob['stitch_zip']=True
    return ob


def zipper_half(ctx,obj,ids,sign,stop):
    s=ctx.scene.stitch_closures
    b=Builder(s)
    points=[obj.data.vertices[i].co.copy() for i in dict.fromkeys(ids)]
    path=Route(points,False)
    width=s.width/1000
    gauge=s.gauge
    steps=max(6,ceil(path.length/.008))
    def sample(d):
        t=(path.at(d+.002)-path.at(d-.002)).normalized()
        across=t.cross(OUT).normalized()*sign
        return path.at(d),t,across
    rings=[]
    cord=[]
    for i in range(steps+1):
        p,t,x=sample(path.length*i/steps)
        rings.append([p+x*(width*(a+1)/2)+OUT*(.0023+.00055*z)
                      for a,z in rounded(1,1,.09,2)])
        cord.append(p+x*.0026*gauge+OUT*.0034)
    b.surface(rings,0,False,True)
    b.tube(cord,.001*gauge,OUT,2,False,6)
    count=max(2,round(path.length*1000/s.pitch))
    boundary=path.dist[list(dict.fromkeys(ids)).index(stop)] if stop is not None else None
    def tooth_at(j,side,locked):
        p,t,x=sample(path.length*(j+(.25 if side==1 else .75))/count)
        if locked:
            # Both staggered rows use the same tangent and deformation surface.
            # Independent panel normals otherwise push the tips apart at folds.
            x*=side
        tooth=[]
        for u,k in [(-.0019,.76),(-.0012,1.08),(.0001,.81),(.0019,1.09),(.005,1.09),(.0056,.84)]:
            tooth.append([p+x*u*gauge+t*a*k*path.length/count*.227+OUT*(.0035+gauge*(.0012+.0012*z))
                          for a,z in rounded(1,1,.42,2)])
        b.surface(tooth,1,False,True)
    for j in range(count):
        d=path.length*(j+.5)/count
        locked=boundary is not None and (d>=boundary if s.reverse else d<=boundary)
        if not locked:
            tooth_at(j,sign,False)
        elif sign==1:
            tooth_at(j,1,True)
            tooth_at(j,-1,True)
    ob=hardware(ctx,b,"Zip • "+("left" if sign<0 else "right"),obj,Vector())
    if bind(ctx,ob,obj,True)!='FLEX':
        raise ValueError("Zip tape needs a valid surface bind. Use the original sewn mesh before subdivision")
    return ob


def slider(ctx,obj,point):
    s=ctx.scene.stitch_closures
    b=Builder(s)
    rings=[]
    for z,w in [(-.010,.0045),(-.009,.005),(.006,.008),(.010,.007)]:
        rings.append([Vector((a*w,-.006-.0021*k,z)) for a,k in rounded(1,1,.36,3)])
    b.surface(rings,1,False,True)
    b.tube([Vector((0,-.007,-.003)),Vector((0,-.012,-.003)),Vector((0,-.012,.006)),
            Vector((0,-.007,.006))],.0016,X,1,False)
    b.tube([Vector((x,-.010+.15*z,z-.012)) for x,z in rounded(.005,.013,.0038,5)],.00165,OUT,1)
    for p in b.pts:
        p*=s.gauge
        p.y-=.004*(1-s.gauge)
    ob=hardware(ctx,b,'Zip • pull',obj,point)
    rigid(ctx,ob,obj,point+Z*(.012 if s.reverse else -.012))
    return ob


def zip_set(ctx,obj,remove=False):
    editable(ctx,obj)
    s=ctx.scene.stitch_closures
    old=[o for o in obj.children if o.get('stitch_zip')]
    old_links=existing(obj,ZIP)
    if remove:
        springs(ctx,obj,ZIP,[])
        obj.pop('stitch_zipped',None)
    else:
        rows=pairs(obj)
        closing=rows[::-1] if s.reverse else rows
        n=round(s.amount*len(rows)/100)
        if existing(obj,BUTTON):
            raise ValueError("Unfasten the buttons before fitting a zip on the same opening")
        springs(ctx,obj,ZIP,closing[:n])
        try:
            pair=closing[max(n-1,0)]
            for side in (0,1):
                zipper_half(ctx,obj,[p[side] for p in rows],2*side-1,pair[side] if n else None)
            slider(ctx,obj,obj.data.vertices[pair[1]].co.copy())
        except Exception:
            for ob in list(obj.children):
                if ob.get('stitch_zip') and ob not in old:
                    bpy.data.objects.remove(ob,do_unlink=True)
            springs(ctx,obj,ZIP,old_links)
            activate(ctx,obj)
            raise
        obj['stitch_zipped']=100*n/len(rows)
        obj['stitch_reverse']=s.reverse
    for ob in old:
        bpy.data.objects.remove(ob,do_unlink=True)
    activate(ctx,obj)


class STITCH_OT_closure(bpy.types.Operator):
    bl_idname='stitch.closure'
    bl_label='Cloth closures'
    bl_options={'REGISTER','UNDO'}
    action:EnumProperty(items=[(key,label,'') for key,label in (
        ('MARK','Mark opening'),('ZIP','Fit or update zip'),('REMOVE','Remove zip'),
        ('FASTEN','Fasten'),('RELEASE','Unfasten'),('RIGID','Attach rigid'),
        ('FLEX','Attach flexible'),('DETACH','Detach'))])

    def execute(self,ctx):
        action=self.action
        obj=ctx.active_object
        try:
            if obj is None:
                raise ValueError("Select the live garment")
            if action=='MARK':
                if ctx.mode!='EDIT_MESH' or len(ctx.objects_in_mode)!=1:
                    raise ValueError("Select two edge chains on a single cloth mesh")
                if existing(obj,BUTTON) or existing(obj,ZIP):
                    raise ValueError("Remove closures before marking another opening")
                obj['stitch_opening']=json.dumps(selection_paths(obj))
            elif action in {'RIGID','FLEX'}:
                others=[o for o in ctx.selected_objects if o!=obj and o.type in {'MESH','CURVE','FONT'}]
                if not others or not cloth(obj):
                    raise ValueError("Select accessories first and the live garment last")
                if any(obj in ob.children_recursive for ob in others):
                    raise ValueError("An accessory cannot be its garment's parent")
                for ob in others:
                    if ob.get('stitch_follow'):
                        detach(ctx,ob)
                    mode=bind(ctx,ob,obj,action=='FLEX')
                    if mode=='RIGID' and action=='FLEX':
                        self.report({'WARNING'},"Could not bind surface. Used a rigid attachment")
                activate(ctx,obj)
            elif action=='DETACH':
                for ob in list(ctx.selected_objects):
                    if ob.get('stitch_follow'):
                        detach(ctx,ob)
            elif action in {'ZIP','REMOVE'}:
                zip_set(ctx,obj,action=='REMOVE')
            else:
                single=obj.get('accessory') in {'BUTTON','SNAP'}
                target=obj.parent if single else obj
                if target is None:
                    raise ValueError("Attach the button to a garment first")
                toggle(ctx,target,[obj] if single else row_items(target),action=='FASTEN')
        except (RuntimeError,ValueError,IndexError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_PT_closure(bpy.types.Panel):
    bl_label="Cloth closures"
    bl_category = "Stitches — Atelier"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_order=2

    def draw(self,ctx):
        ui=self.layout
        s=ctx.scene.stitch_closures
        def button(row,key,label):
            row.operator('stitch.closure',text=label).action=key
        if ctx.mode=='EDIT_MESH':
            ui.label(text="Select two open boundary chains")
            button(ui,'MARK','Mark button or zip opening')
            return
        ui.enabled=ctx.mode=='OBJECT'
        from .motion import draw
        draw(ui,ctx.object)
        if ctx.object and ctx.object.get('stitch_motion'):
            row=ui.row(align=True)
            button(row,'RIGID','Attach rigid')
            button(row,'FLEX','Attach flexible')
            return
        ui.label(text="Change closures at cache start")
        ui.prop(s,'force')
        ui.label(text="Select garment or one button")
        row=ui.row(align=True)
        button(row,'FASTEN','Fasten')
        button(row,'RELEASE','Unfasten')
        box=ui.box()
        for key in ('amount','reverse','metal','width','pitch','gauge'):
            box.prop(s,key)
        if ctx.object and 'stitch_zipped' in ctx.object:
            box.label(text=f"Closed rows: {ctx.object['stitch_zipped']:.1f}%")
        button(box,'ZIP','Fit / update zip')
        button(box,'REMOVE','Remove zip')
        ui.label(text="Select accessories, then garment")
        row=ui.row(align=True)
        button(row,'RIGID','Attach rigid')
        button(row,'FLEX','Attach flexible')
        button(ui,'DETACH','Detach selected accessories')


classes=(ClosureSettings,STITCH_OT_closure,STITCH_PT_closure)
