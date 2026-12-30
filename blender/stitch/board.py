# SPDX-License-Identifier: GPL-3.0-or-later
"""Edit flat cutting lines beside a sewn garment."""
import bpy
import bmesh
from mathutils import Vector, Matrix
from . import freeform, tools


def board(ctx, garment):
    records = garment.get("panels")
    if not records or any(not r["source"] for r in records):
        raise ValueError("Select an assembled custom garment with its outlines")
    sources = [r["source"] for r in records]
    if len(set(sources)) != len(sources):
        raise ValueError("Each panel needs its own cutting outline")
    bounds = [garment.matrix_world @ Vector(p) for p in garment.bound_box]
    x = max(p.x for p in bounds) + .25
    top = max(p.z for p in bounds)
    bpy.ops.object.select_all(action='DESELECT')
    for src in sources:
        pts = [v.co for v in src.data.vertices]
        src.matrix_world = Matrix.Translation(
            (x-min(p.x for p in pts), garment.location.y, top-max(p.z for p in pts)))
        x += max(p.x for p in pts)-min(p.x for p in pts)+.12
        src["board_target"] = garment
        src.hide_set(False)
        src.select_set(True)
        src.show_name = True
    ctx.view_layer.objects.active = sources[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='EDGE')
    bpy.ops.mesh.select_all(action='DESELECT')


def chains(src):
    bm = bmesh.from_edit_mesh(src.data)
    bm.verts.index_update()
    links = {}
    for e in bm.edges:
        if e.select:
            a,b = (v.index for v in e.verts)
            links.setdefault(a,[]).append(b)
            links.setdefault(b,[]).append(a)
    while links:
        start = next((k for k,v in links.items() if len(v)==1),None)
        if start is None or any(len(v)>2 for v in links.values()):
            raise ValueError("Select open runs of edges, not a whole panel")
        path = [start]
        while True:
            rest = [k for k in links.pop(path[-1]) if k in links]
            if not rest:
                break
            path.append(rest[0])
        yield path


def samples(obj, slot, path):
    rec = obj["panels"][slot]
    order = list(rec["order"])
    poly = [Vector(rec["original"][i:i+2]) for i in range(0,2*len(order),2)]
    mesh = obj.data
    ids = mesh.attributes["pattern_id"].data
    xy = mesh.attributes["pattern_xy"].data
    points = [(i,p.vector.xz) for i,p in enumerate(xy) if ids[i].value==slot]
    result = []
    length = 0.
    for a,b in zip(path,path[1:]):
        u,v = poly[order.index(a)],poly[order.index(b)]
        d = v-u
        run = []
        for i,p in points:
            t = (p-u).dot(d)/d.length_squared
            if -.00001 <= t <= 1.00001 and (p-u-t*d).length < 2e-6:
                run.append((t,i))
        run.sort()
        if len(run)<2 or (result and result[-1][1]!=run[0][1]):
            raise ValueError("Outline topology changed. Recut this panel")
        delta = (mesh.vertices[run[-1][1]].co-mesh.vertices[run[0][1]].co).length
        result.extend((length+t*delta,i) for t,i in run[bool(result):])
        length += delta
    return [(t/length,i) for t,i in result],length


def sew(obj, selection, flip, remove):
    (a,la),(b,lb) = [samples(obj,*entry) for entry in selection]
    verts = obj.data.vertices
    def cost(row):
        return sum((verts[a[k][1]].co-verts[row[k][1]].co).length for k in (0,-1))
    if (cost(b[::-1]) < cost(b)) != flip:
        b = [(1-t,i) for t,i in reversed(b)]
    # Match both ways so the longer side gathers without leaving holes.
    from bisect import bisect_left
    def match(left,right):
        ts = [t for t,i in right]
        for t,i in left:
            k = bisect_left(ts,t)
            j = min(right[max(0,k-1):k+1],key=lambda p:abs(p[0]-t))[1]
            yield tuple(sorted((i,j)))
    pairs = set(match(a,b)) | set(match(b,a))
    left_ids = {i for _,i in a}
    right_ids = {i for _,i in b}
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        previous = [e for e in bm.edges if e.is_wire and
                    any(v.index in left_ids and e.other_vert(v).index in right_ids for v in e.verts)]
        if remove and not previous:
            raise ValueError("No stitching connects these runs")
        for edge in previous:
            bm.edges.remove(edge)
        if not remove:
            for i,j in sorted(pairs):
                ends = bm.verts[i],bm.verts[j]
                if not bm.edges.get(ends):
                    bm.edges.new(ends)
        bm.to_mesh(obj.data)
        obj.data.update()
    finally:
        bm.free()
    return f"Seam lengths {la*100:.1f} / {lb*100:.1f} cm"


class STITCH_OT_board(bpy.types.Operator):
    bl_idname = "stitch.board"
    bl_label = "Pattern board"
    bl_options = {'REGISTER','UNDO'}
    action: bpy.props.EnumProperty(items=[(k,k.title(),"") for k in
        ("OPEN","SEW","REVERSE","REMOVE","UPDATE","DONE")])

    def execute(self,ctx):
        try:
            if self.action=='OPEN':
                board(ctx,ctx.object)
                return {'FINISHED'}
            obj = ctx.object.get("board_target")
            if not obj or ctx.mode!='EDIT_MESH':
                raise ValueError("Open the pattern board first")
            if any(m.type=='CLOTH' and m.point_cache.is_baked for m in obj.modifiers):
                raise ValueError("Free the cloth bake before editing")
            sources = [r["source"] for r in obj["panels"]]
            if set(ctx.objects_in_mode)!=set(sources):
                raise ValueError("Reopen the board with all outlines")
            for src in sources:
                src.update_from_editmode()
            stitching = self.action in {'SEW','REVERSE','REMOVE'}
            selection = ([(i,path) for i,src in enumerate(sources) for path in chains(src)]
                         if stitching else [])
            if stitching and len(selection)!=2:
                raise ValueError("Select two separate runs of outline edges")
            ctx.scene.frame_set(ctx.scene.frame_start)
            freeform.refresh(obj)
            if selection:
                msg = sew(obj,selection,self.action=='REVERSE',self.action=='REMOVE')
                for src in sources:
                    bm = bmesh.from_edit_mesh(src.data)
                    for edge in bm.edges:
                        if edge.select:
                            edge.seam = self.action!='REMOVE'
                    bmesh.update_edit_mesh(src.data)
                self.report({'INFO'},msg)
                bpy.ops.mesh.select_all(action='DESELECT')
            if self.action=='DONE':
                bpy.ops.object.mode_set(mode='OBJECT')
                for src in sources:
                    src.hide_set(True)
                tools.activate(ctx,obj)
            return {'FINISHED'}
        except ValueError as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}


def draw(ui):
    box = ui.box()
    box.label(text="Pattern board • select two edge runs")
    for keys in [[("SEW","Sew"),("REVERSE","Sew flipped")],
                 [("REMOVE","Unpick"),("UPDATE","Update 3D")],[("DONE","Return to garment")]]:
        row = box.row()
        for key,label in keys:
            row.operator("stitch.board",text=label).action = key
