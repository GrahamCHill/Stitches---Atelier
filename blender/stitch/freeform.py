# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable cutting outlines and independently positioned fabric pieces."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt


def outline(ctx):
    from . import create
    ob = create(ctx, "Cut line", [(-.2,0,-.25),(.2,0,-.25),(.2,0,.25),(-.2,0,.25)],
                [],ctx.scene.cursor.location)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    verts = list(bm.verts)
    for a,b in zip(verts,verts[1:]+verts[:1]):
        bm.edges.new((a,b))
    bm.to_mesh(ob.data)
    bm.free()
    ob.show_in_front = True
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='VERT')
    bpy.ops.mesh.select_all(action='DESELECT')


def ordered(ob):
    links = [[] for v in ob.data.vertices]
    for e in ob.data.edges:
        i,j = e.vertices
        links[i].append(j)
        links[j].append(i)
    if len(links)<3 or any(len(row)!=2 for row in links):
        raise ValueError("Use one closed edge outline with no internal edges")
    order = [0]
    while True:
        nxt = next(v for v in links[order[-1]] if len(order)<2 or v!=order[-2])
        if nxt == 0:
            break
        order.append(nxt)
    if len(order)!=len(links):
        raise ValueError("Use one outline per object")
    return order


def cross(a,b):
    return a.x*b.y-a.y*b.x


def inside(p, poly):
    odd = False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a.y>p.y)!=(b.y>p.y) and p.x < a.x+(b.x-a.x)*(p.y-a.y)/(b.y-a.y):
            odd = not odd
    return odd


def check(poly):
    edges = list(zip(poly,poly[1:]+poly[:1]))
    if abs(sum(cross(a,b) for a,b in edges))<1e-6:
        raise ValueError("Draw a closed panel in local X/Z (front view)")
    for i,(a,b) in enumerate(edges):
        if (a-b).length<1e-5:
            raise ValueError("Merge coincident outline points")
        for c,d in edges[i+1:]:
            if cross(b-a,c-a)*cross(b-a,d-a)<0 and cross(d-c,a-c)*cross(d-c,b-c)<0:
                raise ValueError("Outline crosses itself")


def cloth_grid(poly, step):
    check(poly)
    low = Vector((min(v.x for v in poly),min(v.y for v in poly)))
    high = Vector((max(v.x for v in poly),max(v.y for v in poly)))
    w,h = high-low
    if w*h/step**2>60000 or (w+h)/step>2500:
        raise ValueError("Increase particle spacing or check scene scale")
    pts = []
    for a,b in zip(poly,poly[1:]+poly[:1]):
        count = max(1,round((a-b).length/step))
        pts.extend(a.lerp(b,i/count) for i in range(count))
    edges = [(i,(i+1)%len(pts)) for i in range(len(pts))]
    from mathutils.kdtree import KDTree
    tree = KDTree(len(pts))
    for i,p in enumerate(pts):
        tree.insert((p.x,p.y,0),i)
    tree.balance()
    for j in range(1,math.ceil(h/(step*.866))):
        for i in range(math.ceil(w/step)):
            p = low+Vector(((i+.5*(j%2))*step,j*step*.866))
            if inside(p,poly) and tree.find((p.x,p.y,0))[2]>.74*step:
                pts.append(p)
    coords,_,tris,*_ = delaunay_2d_cdt(pts,edges,[],1,1e-6)
    if not tris:
        raise ValueError("Unable to fill panel")
    return coords,tris,low,max(w,h)


def panel(ctx, src, spacing):
    from . import create
    order = ordered(src)
    poly = [src.data.vertices[i].co.xz for i in order]
    coords,tris,low,span = cloth_grid(poly,spacing/1000)
    obj = create(ctx, "Panel • "+src.name,[(p.x,0,p.y) for p in coords],tris,src.location)
    obj.matrix_world = src.matrix_world
    obj["outline_source"] = src
    obj["order"] = order
    obj["original"] = [n for p in poly for n in p]
    uv = obj.data.uv_layers.new()
    for loop in obj.data.loops:
        p = coords[loop.vertex_index]
        uv.data[loop.index].uv = (p-low)*(.94/span)+Vector((.03,.03))
    obj.show_wire = True
    src.hide_render = True
    src.hide_set(True)


def assemble(ctx):
    from .tools import activate
    from . import create
    panels = [o for o in ctx.selected_objects if o.get("outline_source")]
    if not panels:
        raise ValueError("Select one or more generated panels")
    points,faces,uvs,ids,flat,records = [],[],[],[],[],[]
    cols = math.ceil(math.sqrt(len(panels)))
    origin = ctx.scene.cursor.location.copy()
    for slot,ob in enumerate(panels):
        mat = Matrix.Translation(-origin) @ ob.matrix_world
        start = len(points)
        for v in ob.data.vertices:
            points.append(mat @ v.co)
            flat.append(v.co.copy())
            ids.append(slot)
        for f in ob.data.polygons:
            faces.append([start+i for i in f.vertices])
        offset = Vector((slot%cols,slot//cols))
        for loop in ob.data.uv_layers.active.data:
            uvs.append((loop.uv+offset)/cols)
        records.append(dict(source=ob["outline_source"], order=list(ob["order"]),
                            original=list(ob["original"]), matrix=[x for row in mat for x in row]))
    obj = create(ctx,"Stitches — Atelier | Custom",points,faces,origin)
    obj["panels"] = records
    obj["stitched"] = True
    mesh = obj.data
    uv = mesh.uv_layers.new()
    for data,p in zip(uv.data,uvs):
        data.uv = p
    attr = mesh.attributes.new("pattern_xy",'FLOAT_VECTOR','POINT')
    for item,p in zip(attr.data,flat):
        item.vector = p
    attr = mesh.attributes.new("pattern_id",'INT','POINT')
    for item,slot in zip(attr.data,ids):
        item.value = slot
    mesh.materials.append(bpy.data.materials.get("Stitches — Atelier Indigo") or bpy.data.materials.new("Stitches — Atelier Indigo"))
    for f in mesh.polygons:
        f.use_smooth = True
    cloth = obj.modifiers.new("Custom sewing",'CLOTH')
    cloth.settings.use_sewing_springs = True
    cloth.settings.sewing_force_max = 5
    cloth.collision_settings.distance_min = .004
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = .004
    body = ctx.scene.stitch.body
    if body and not any(m.type=='COLLISION' for m in body.modifiers):
        body.modifiers.new("Stitches — Atelier collision",'COLLISION')
    for ob in panels:
        ob.hide_render = True
        ob.hide_set(True)
    activate(ctx,obj)


def deform(p, old, new):
    # Mean value interpolation keeps existing sewing edge indices intact.
    dirs = [q-p for q in old]
    tangents = []
    for i,a in enumerate(dirs):
        b = dirs[(i+1)%len(dirs)]
        if a.length<1e-6:
            return new[i]
        if abs(cross(a,b)) < 1e-7*(a-b).length and a.dot(b)<=0:
            return new[i].lerp(new[(i+1)%len(new)],a.length/(a-b).length)
        tangents.append(math.tan(.5*math.atan2(cross(a,b),a.dot(b))))
    weights = [(tangents[i-1]+tangents[i])/v.length for i,v in enumerate(dirs)]
    return sum((q*w for q,w in zip(new,weights)),Vector((0,0)))/sum(weights)


def refresh(obj):
    if not obj.get("panels"):
        raise ValueError("Select the assembled custom garment")
    mapping = []
    for rec in obj["panels"]:
        src = rec["source"]
        if not src or len(src.data.vertices)!=len(rec["order"]):
            raise ValueError("Keep each original outline and its vertex count")
        new = [src.data.vertices[i].co.xz for i in rec["order"]]
        check(new)
        old = [Vector(rec["original"][i:i+2]) for i in range(0,len(new)*2,2)]
        mat = Matrix([rec["matrix"][i:i+4] for i in range(0,16,4)])
        mapping.append((old,new,mat))
    mesh = obj.data
    for v in mesh.vertices:
        slot = mesh.attributes["pattern_id"].data[v.index].value
        old,new,mat = mapping[slot]
        p = mesh.attributes["pattern_xy"].data[v.index].vector
        q = deform(p.xz,old,new)
        v.co = mat @ Vector((q.x,p.y,q.y))
    mesh.update()


def pin(obj,remove):
    bm = bmesh.from_edit_mesh(obj.data)
    grp = obj.vertex_groups.get("Anchors") or obj.vertex_groups.new(name="Anchors")
    weights = bm.verts.layers.deform.verify()
    for v in bm.verts:
        if v.select:
            if remove:
                if grp.index in v[weights]:
                    del v[weights][grp.index]
            else:
                v[weights][grp.index] = 1
    cloth = next((m for m in obj.modifiers if m.type=='CLOTH'),None)
    if cloth:
        cloth.settings.vertex_group_mass = grp.name
    bmesh.update_edit_mesh(obj.data)


def pocket(obj,depth):
    bm = bmesh.from_edit_mesh(obj.data)
    faces = [f for f in bm.faces if f.select]
    if not faces or len(faces)==len(bm.faces):
        raise ValueError("Select a patch of faces on one panel")
    verts = {v for f in faces for v in f.verts}
    edges = {e for f in faces for e in f.edges if sum(g.select for g in e.link_faces)==1}
    boundary = {v for e in edges for v in e.verts}
    top = max(v.co.z for v in verts)
    h = top-min(v.co.z for v in verts)
    if h<.005:
        raise ValueError("Choose an upright patch")
    layer = bm.loops.layers.uv.active
    if layer:
        # Reserve an atlas strip for this patch, keeping previous islands separate.
        for f in bm.faces:
            for loop in f.loops:
                loop[layer].uv.y *= .79
        values = [loop[layer].uv.copy() for f in faces for loop in f.loops]
        low = Vector((min(p.x for p in values),min(p.y for p in values)))
        scale = .18/max(.001,max((p-low).length for p in values))
    original = bm.verts.layers.float_vector.get("pattern_xy")
    dup = {}
    for v in verts:
        q = bm.verts.new(v.co, v)
        d = .003 if v in boundary and top-v.co.z>.12*h else depth*.001
        q.co = v.co + v.normal*d
        if original:
            q[original] = v[original]+Vector((0,-d,0))
        dup[v] = q
    for f in faces:
        g = bm.faces.new([dup[v] for v in f.verts])
        g.material_index = f.material_index
        g.smooth = True
        if layer:
            for l,m in zip(g.loops,f.loops):
                l[layer].uv = Vector((.02,.805))+(m[layer].uv-low)*scale
        f.select_set(False)
    for v in boundary:
        if top-v.co.z>.12*h:
            bm.edges.new((v,dup[v]))
    bm.normal_update()
    bmesh.update_edit_mesh(obj.data)
    cloth = next((m for m in obj.modifiers if m.type=='CLOTH'),None)
    if not cloth:
        cloth = obj.modifiers.new("Pocket sewing",'CLOTH')
    cloth.settings.use_sewing_springs = True
    cloth.settings.sewing_force_max = 5
    obj["stitched"] = True


class STITCH_OT_trace(bpy.types.Operator):
    """Click corners in front view. Shift snaps to centimeters. Enter closes the outline"""
    bl_idname = 'stitch.trace'
    bl_label = 'Draw pattern'
    bl_options = {'REGISTER','UNDO'}

    def invoke(self,ctx,event):
        if ctx.area.type!='VIEW_3D':
            return {'CANCELLED'}
        self.region = next(r for r in ctx.area.regions if r.type=='WINDOW')
        self.area = ctx.area
        self.space = ctx.space_data
        self.origin = ctx.scene.cursor.location.copy()
        self.points = []
        self.hover = None
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.paint,(), 'WINDOW','POST_PIXEL')
        ctx.window_manager.modal_handler_add(self)
        self.area.header_text_set("Click corners   •   Shift snaps to 1 cm   •   Backspace removes   •   Enter closes   •   Esc cancels")
        return {'RUNNING_MODAL'}

    def paint(self):
        if bpy.context.area!=self.area or not self.points:
            return
        import gpu
        import blf
        from gpu_extras.batch import batch_for_shader
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        path = self.points + ([self.hover] if self.hover is not None else [])
        coords = [location_3d_to_region_2d(self.region,self.space.region_3d,p) for p in path]
        if any(p is None for p in coords) or len(coords)<2:
            return
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        batch = batch_for_shader(shader,'LINE_STRIP',{"pos":[(*p,0) for p in coords+[coords[0]]]})
        shader.bind()
        shader.uniform_float("color",(.12,.94,.68,1))
        batch.draw(shader)
        for a,b,p,q in zip(path,path[1:]+path[:1],coords,coords[1:]+coords[:1]):
            blf.position(0,(p.x+q.x)/2+4,(p.y+q.y)/2+4,0)
            blf.size(0,13)
            blf.color(0,1,1,1,1)
            blf.draw(0,f"{100*(a-b).length:.1f} cm")

    def cancel(self,ctx):
        if self.handle:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW')
            self.handle=None
        self.area.header_text_set(None)
        self.area.tag_redraw()

    def modal(self,ctx,event):
        from bpy_extras import view3d_utils
        from . import create
        self.area.tag_redraw()
        if event.type in {'ESC','RIGHTMOUSE'}:
            self.cancel(ctx)
            return {'CANCELLED'}
        if event.type=='BACK_SPACE' and event.value=='PRESS' and self.points:
            self.points.pop()
        if event.type in {'RET','NUMPAD_ENTER','SPACE'} and event.value=='PRESS':
            if len(self.points)<3:
                self.report({'WARNING'},"Draw at least three corners")
                return {'RUNNING_MODAL'}
            try:
                check([p.xz for p in self.points])
            except ValueError as exc:
                self.report({'WARNING'},str(exc))
                return {'RUNNING_MODAL'}
            self.cancel(ctx)
            ob = create(ctx,"Cut line",[p-self.origin for p in self.points],[],self.origin)
            mesh = ob.data
            mesh.edges.add(len(self.points))
            for i,e in enumerate(mesh.edges):
                e.vertices = (i,(i+1)%len(self.points))
            mesh.update()
            ob.show_in_front=True
            return {'FINISHED'}
        if event.type in {'MOUSEMOVE','LEFTMOUSE'}:
            r=self.region
            xy = (event.mouse_x-r.x,event.mouse_y-r.y)
            rv=self.space.region_3d
            ray=view3d_utils.region_2d_to_vector_3d(r,rv,xy)
            start=view3d_utils.region_2d_to_origin_3d(r,rv,xy)
            if abs(ray.y)<.05:
                self.area.header_text_set("Use front view (Numpad 1) to draw on the X/Z plane")
                return {'PASS_THROUGH'}
            self.hover=start+ray*((self.origin.y-start.y)/ray.y)
            if event.shift:
                self.hover.x=round(self.hover.x,2)
                self.hover.z=round(self.hover.z,2)
            if event.type=='LEFTMOUSE' and event.value=='PRESS' and 0<=xy[0]<r.width and 0<=xy[1]<r.height:
                self.points.append(self.hover.copy())
            return {'RUNNING_MODAL'}
        if event.type in {'MIDDLEMOUSE','WHEELUPMOUSE','WHEELDOWNMOUSE','NUMPAD_1'}:
            return {'PASS_THROUGH'}
        return {'RUNNING_MODAL'}
