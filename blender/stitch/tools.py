# SPDX-License-Identifier: GPL-3.0-or-later
import bpy
import bmesh
from . import freeform
import math
import json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def measure(ctx, s):
    body = s.body
    if not body:
        raise ValueError("Choose a mesh avatar and place cursor at waist center")
    ob = body.evaluated_get(ctx.evaluated_depsgraph_get())
    verts = [ob.matrix_world @ v.co - ctx.scene.cursor.location for v in ob.data.vertices]
    def circumference(z):
        hits = []
        for edge in ob.data.edges:
            a, b = (verts[i] for i in edge.vertices)
            if (a.z > z) != (b.z > z):
                p = a.lerp(b, (z-a.z)/(b.z-a.z))
                if abs(p.x) < .35:
                    hits.append(p)
        if len(hits)<3:
            raise ValueError("Check waist cursor, meter scale and upright T-pose")
        a, b = [(max(p[i] for p in hits)-min(p[i] for p in hits))/2 for i in (0,1)]
        size = 100*math.pi*(3*(a+b)-math.sqrt((3*a+b)*(a+3*b)))
        if min(a,b)<.025:
            raise ValueError("Avatar section is too narrow. Check meter scale and waist center")
        return size, b/a
    sizes = [circumference(z) for z in (s.height*.0057, 0, -.16)]
    s.chest,s.waist,s.hips = [size for size,_ in sizes]
    s.ratios = [ratio for _,ratio in sizes]


def activate(ctx, obj):
    for other in ctx.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    ctx.view_layer.objects.active = obj


def duplicate(ctx, src, name):
    obj = src.copy()
    obj.data = src.data.copy()
    obj.name = src.name + " | " + name
    ctx.collection.objects.link(obj)
    activate(ctx, obj)
    return obj


def display(ctx, src, folded):
    obj = duplicate(ctx, src, "Folded" if folded else "Hung")
    obj.modifiers.clear()
    obj.pop("stitched", None)
    obj["display_copy"] = True
    verts = obj.data.vertices
    top = max(v.co.z for v in verts)
    bottom = min(v.co.z for v in verts)
    width = max(abs(v.co.x) for v in verts)
    obj.location.x += 2*width+.18
    if folded:
        # Bend around rounded edges, retaining the original topology and UVs.
        def wrap(distance, thickness, radius):
            if distance <= 0:
                return distance, thickness
            angle = min(math.pi, distance/radius)
            return ((radius-thickness)*math.sin(angle)-max(0,distance-radius*math.pi),
                    radius-(radius-thickness)*math.cos(angle))
        for v in verts:
            x,y,z = v.co
            h = top-z
            sign = 1 if x >= 0 else -1
            y *= .018
            if abs(x) > .29:
                h += (abs(x)-.29)*.82
                x = sign*(.29+(abs(x)-.29)*.21)
            dx, y = wrap(abs(x)-.145,y,.009 if sign>0 else .017)
            length = (top-bottom)*.54
            dh, y = wrap(h-length,y,.047)
            v.co = (sign*(.145+dx), length+dh, y)
    else:
        for v in verts:
            x,y,z = v.co
            if src.get("cut") in {'TEE','GOWN','HOODIE','JACKET'} and z>top-.32 and abs(x)>.21:
                d = abs(x)-.21
                a = 1.27*min(1,d/.14)
                dz = z-top+.18
                x = math.copysign(.21+d*math.cos(a)+dz*math.sin(a),x)
                z = top-.18+dz*math.cos(a)-d*math.sin(a)
            v.co = (x, y*.40+.009*math.sin(34*x), z-.18*min(abs(x),.22))
        curve = bpy.data.curves.new("Hanger", 'CURVE')
        curve.dimensions = '3D'
        curve.bevel_depth = .005
        path = [(-.235,-.044),(0,.025),(.235,-.044),(-.235,-.044),
                (0,.025),(0,.067)]
        path += [(.029*math.cos(a),.096+.029*math.sin(a))
                 for a in [-math.pi/2+i*math.pi/14 for i in range(23)]]
        spline = curve.splines.new('POLY')
        spline.points.add(len(path)-1)
        for p,(x,z) in zip(spline.points,path):
            p.co = (x,0,top+z,1)
        hanger = bpy.data.objects.new("Wire hanger",curve)
        ctx.collection.objects.link(hanger)
        hanger.parent = obj
    obj.data.update()


def rig(ctx, obj, body):
    if obj.find_armature():
        raise ValueError("Already rigged")
    arm = body.find_armature() if body else None
    if arm:
        # Interpolate the nearest avatar triangle's deform weights in world space.
        from mathutils.geometry import barycentric_transform
        mesh = body.data
        mesh.calc_loop_triangles()
        coords = [body.matrix_world @ v.co for v in mesh.vertices]
        tris = [tuple(f.vertices) for f in mesh.loop_triangles]
        tree = BVHTree.FromPolygons(coords, tris, all_triangles=True)
        names = {g.index:g.name for g in body.vertex_groups
                 if g.name in arm.data.bones and arm.data.bones[g.name].use_deform}
        weights = []
        for v in obj.data.vertices:
            p,_,index,_ = tree.find_nearest(obj.matrix_world @ v.co)
            tri = tris[index]
            factors = barycentric_transform(p, *(coords[i] for i in tri),
                                            Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
            w = {}
            for i,f in zip(tri,factors):
                for g in mesh.vertices[i].groups:
                    if g.group in names and f*g.weight > .00001:
                        name = names[g.group]
                        w[name] = w.get(name,0)+f*g.weight
            if not w:
                raise ValueError("Avatar needs deform weights across the fitted area")
            weights.append(sorted(w.items(), key=lambda item:-item[1])[:4])
    else:
        bones = [('Pelvis',(0,0,-.18),(0,0,0),None),
                 ('Spine',(0,0,0),(0,0,.39),'Pelvis')]
        for side, sign in [('L',1),('R',-1)]:
            bones.extend([('Arm.'+side,(sign*.17,0,.36),(sign*.47,0,.32),'Spine'),
                          ('Forearm.'+side,(sign*.47,0,.32),(sign*.76,0,.29),'Arm.'+side),
                          ('Thigh.'+side,(sign*.1,0,-.14),(sign*.1,0,-.56),'Pelvis'),
                          ('Shin.'+side,(sign*.1,0,-.56),(sign*.1,0,-1),'Thigh.'+side)])
        data = bpy.data.armatures.new("Stitches — Atelier skeleton")
        arm = bpy.data.objects.new("Stitches — Atelier skeleton",data)
        ctx.collection.objects.link(arm)
        arm.matrix_world = obj.matrix_world
        activate(ctx,arm)
        bpy.ops.object.mode_set(mode='EDIT')
        for name,a,b,parent in bones:
            bone = data.edit_bones.new(name)
            bone.head, bone.tail = a,b
            if parent:
                bone.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        activate(ctx,obj)
        weights = []
        for v in obj.data.vertices:
            x,y,z = v.co
            side = 'L' if x>0 else 'R'
            if z>.13 and abs(x)>.19 and obj.get("cut") in {'TEE','JACKET','HOODIE','GOWN'}:
                t = min(1,(abs(x)-.19)/.10)
                u = min(1,max(0,(abs(x)-.42)/.10))
                w = [('Spine',1-t),('Arm.'+side,t*(1-u)),('Forearm.'+side,t*u)]
            elif z<-.12 and obj.get("cut")=='CARGO':
                t = min(1,(-z-.12)/.17)
                u = min(1,max(0,(-z-.49)/.14))
                w = [('Pelvis',1-t),('Thigh.'+side,t*(1-u)),('Shin.'+side,t*u)]
            else:
                t = min(1,max(0,(z+.08)/.22))
                w = [('Pelvis',1-t),('Spine',t)]
            weights.append(w)
    for i,w in enumerate(weights):
        total = sum(value for _,value in w)
        for name,value in w:
            if value>0:
                group = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                group.add([i],value/total,'REPLACE')
    mod = obj.modifiers.new("Automatic skin", 'ARMATURE')
    mod.object = arm
    obj.modifiers.move(len(obj.modifiers)-1,0)


def springs(obj, reverse):
    bm = bmesh.from_edit_mesh(obj.data)
    selected = {v for v in bm.verts if v.select}
    paths = []
    while selected:
        def neighbors(v):
            return [e.other_vert(v) for e in v.link_edges
                    if e.is_boundary and e.other_vert(v) in selected]
        start = next((v for v in selected if len(neighbors(v))<=1),None)
        if start is None:
            raise ValueError("Select two open boundary chains or two isolated vertices")
        path = []
        while start:
            path.append(start)
            selected.remove(start)
            adjacent = neighbors(start)
            if len(adjacent)>1:
                raise ValueError("Choose unbranched boundaries")
            start = adjacent[0] if adjacent else None
        paths.append(path)
    if len(paths)!=2:
        raise ValueError("Select two separate chains")
    a,b = sorted(paths,key=len)
    if len(a)==1 and len(b)>1:
        raise ValueError("Select two chains or a single pair of vertices")
    if any(e.other_vert(p) in b for p in a for e in p.link_edges):
        raise ValueError("Selected boundaries are already connected")
    while len(a)<len(b):
        i = max(range(len(a)-1),key=lambda k:(a[k].co-a[k+1].co).length_squared)
        edge = bm.edges.get((a[i],a[i+1]))
        _, vertex = bmesh.utils.edge_split(edge,a[i],.5)
        a.insert(i+1,vertex)
    def cost(chain):
        return sum((p.co-q.co).length_squared for p,q in zip(a,chain))
    if (cost(b[::-1]) < cost(b)) != reverse:
        b.reverse()
    if any(bm.edges.get((p,q)) for p,q in zip(a,b)):
        raise ValueError("Some selected vertices are already connected")
    for p,q in zip(a,b):
        bm.edges.new((p,q))
    bmesh.update_edit_mesh(obj.data)
    cloth = next((m for m in obj.modifiers if m.type=='CLOTH'),None)
    if not cloth:
        cloth = obj.modifiers.new("Custom sewing",'CLOTH')
    cloth.settings.use_sewing_springs = True
    cloth.settings.sewing_force_max = 5
    obj["stitched"] = True


def bake(ctx, src, resolution):
    if not src.data.uv_layers.active or not src.data.materials:
        raise ValueError("Bake requires UVs and a material")
    scene = ctx.scene
    previous = scene.render.engine
    target = duplicate(ctx, src, "Baked")
    image = bpy.data.images.new(src.name+" Base Color",resolution,resolution)
    try:
        scene.render.engine = 'CYCLES'
        for slot in target.material_slots:
            mat = slot.material.copy() if slot.material else bpy.data.materials.new("Fabric")
            slot.material = mat
            if not mat.use_nodes:
                mat.use_nodes = True
                mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mat.diffuse_color
            nodes = mat.node_tree.nodes
            node = nodes.new('ShaderNodeTexImage')
            node.image = image
            nodes.active = node
        status = bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'},
                                     use_selected_to_active=False, target='IMAGE_TEXTURES',
                                     margin=max(2,resolution//256), use_clear=True)
        if 'FINISHED' not in status:
            raise ValueError("Cycles bake cancelled")
        image.pack()
        for mat in target.data.materials:
            tree = mat.node_tree
            tex = tree.nodes.active
            shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
            out = tree.nodes.new("ShaderNodeOutputMaterial")
            out.is_active_output = True
            tree.links.new(tex.outputs["Color"],shader.inputs["Base Color"])
            tree.links.new(shader.outputs[0],out.inputs[0])
    except Exception:
        bpy.data.objects.remove(target,do_unlink=True)
        activate(ctx,src)
        raise
    finally:
        scene.render.engine = previous
    src.hide_set(True)
    src.hide_render = True


def export(ctx, directory):
    if not directory or (directory.startswith("//") and not bpy.data.filepath):
        raise ValueError("Choose an absolute output folder or save your scene first")
    folder = Path(bpy.path.abspath(directory))
    folder.mkdir(exist_ok=True,parents=True)
    items = [o for o in ctx.selected_objects if o.type=='MESH'
             and any(m.type=='CLOTH' for m in o.modifiers)]
    if not items:
        raise ValueError("Select garments with a live Cloth modifier")
    for obj in items:
        base = bpy.path.clean_name(obj.name)
        name = base
        i = 1
        while any((folder/(name+ext)).exists() for ext in ('.blend','.obj','.json')):
            name = f"{base}_{i:03d}"
            i += 1
        # Isolate rest geometry and pin groups from the avatar and scene.
        scene = bpy.data.scenes.new("Physics")
        clone = obj.copy()
        world = obj.matrix_world.copy()
        clone.parent = None
        clone.matrix_world = world
        clone.animation_data_clear()
        clone.pop("panels",None)
        clone.constraints.clear()
        scene.collection.objects.link(clone)
        try:
            for mod in list(clone.modifiers):
                if mod.type != 'CLOTH':
                    clone.modifiers.remove(mod)
            cloth = clone.modifiers[0]
            cloth.collision_settings.collection = None
            cloth.settings.effector_weights.collection = None
            group = clone.vertex_groups.get(cloth.settings.vertex_group_mass)
            pins = {str(v.index):g.weight for v in clone.data.vertices for g in v.groups
                    if group and g.group==group.index}
            mesh = clone.data
            mesh.calc_loop_triangles()
            loose = [[*e.vertices] for e in mesh.edges if e.is_loose]
            metadata = dict(pins=pins, sewing_edges=loose, index_base=0, up="Z",
                            mass=cloth.settings.mass, quality=cloth.settings.quality)
            bpy.data.libraries.write(str(folder/(name+'.blend')),{scene},compress=True)
            with (folder/(name+'.obj')).open('x',encoding='utf8') as out:
                for v in mesh.vertices:
                    p = world @ v.co
                    out.write(f"v {p.x} {p.y} {p.z}\n")
                for face in mesh.loop_triangles:
                    out.write("f "+" ".join(str(i+1) for i in face.vertices)+"\n")
            (folder/(name+'.json')).write_text(json.dumps(metadata,indent=2),encoding='utf8')
        finally:
            bpy.data.objects.remove(clone,do_unlink=True)
            bpy.data.scenes.remove(scene)
    return len(items)


OPTIONS = [('FINISH','Basic knit copy'),('OUTLINE','New outline'),('PANEL','Fill outline'),('ASSEMBLE','Assemble selected panels'),
           ('REFRESH','Update from outlines'),('PIN','Pin'),('UNPIN','Unpin'),('POCKET','Sew pocket on selected faces'),
           ('MEASURE','Measure avatar'), ('RIG','Auto rig'), ('BAKE','Bake base color'),
           ('HANG','Quick hang'), ('FOLD','Folded copy'), ('EXPORT','Export physics per garment'),
           ('JOIN','Sew edges'), ('REVERSE','Sew reversed')]


class STITCH_OT_tool(bpy.types.Operator):
    bl_idname = "stitch.tool"
    bl_label = "Stitches — Atelier tools"
    bl_options = {'REGISTER','UNDO'}
    action: bpy.props.EnumProperty(items=[(key,title,"") for key,title in OPTIONS])

    def execute(self,ctx):
        s = ctx.scene.stitch
        obj = ctx.active_object
        try:
            if self.action=='OUTLINE':
                freeform.outline(ctx)
            elif self.action=='ASSEMBLE':
                freeform.assemble(ctx)
            elif self.action=='MEASURE':
                measure(ctx,s)
            elif self.action=='EXPORT':
                count = export(ctx,s.folder)
                self.report({'INFO'},f"Exported {count} physics garments")
            elif not obj or obj.type!='MESH':
                raise ValueError("Select a garment mesh")
            elif self.action=='FINISH':
                from .finishing import finish
                finish(ctx,obj)
            elif self.action=='PANEL':
                freeform.panel(ctx,obj,s.spacing)
            elif self.action=='REFRESH':
                freeform.refresh(obj)
            elif self.action=='POCKET':
                freeform.pocket(obj,s.depth)
            elif self.action in {'PIN','UNPIN'}:
                freeform.pin(obj,self.action=='UNPIN')
            elif self.action in {'JOIN','REVERSE'}:
                if ctx.mode!='EDIT_MESH':
                    raise ValueError("Use Edit Mode on a single mesh")
                springs(obj,self.action=='REVERSE')
            elif self.action=='RIG':
                rig(ctx,obj,s.body)
            elif self.action=='BAKE':
                bake(ctx,obj,int(s.resolution))
            else:
                display(ctx,obj,self.action=='FOLD')
        except (RuntimeError,ValueError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def pattern_ui(ui,s):
    box = ui.box()
    box.label(text="Freeform patterns")
    row = box.row()
    row.operator("stitch.trace",text="Draw outline")
    row.operator("stitch.tool",text="Rectangle").action = 'OUTLINE'
    box.prop(s,'spacing')
    for key in ('PANEL','ASSEMBLE','REFRESH'):
        box.operator("stitch.tool",text=dict(OPTIONS)[key]).action = key


def draw(ui,s,edit=False):
    def button(layout,key):
        layout.operator("stitch.tool",text=dict(OPTIONS)[key]).action = key
    if edit:
        ui.label(text="Select two open boundary chains")
        ui.label(text="Shorter chain is subdivided")
        button(ui,'JOIN')
        button(ui,'REVERSE')
        row = ui.row()
        button(row,'PIN')
        button(row,'UNPIN')
        ui.prop(s,'depth')
        button(ui,'POCKET')
        return
    ui.label(text="Custom sewing in Edit Mode")
    head,finish=ui.panel("stitch_basic_finish",default_closed=True)
    head.label(text="Basic knit")
    if finish:
        finish.prop(s,'fabric')
        finish.prop(s,'hem')
        button(finish,'FINISH')
    box = ui.box()
    button(box,'RIG')
    box.prop(s,'resolution')
    button(box,'BAKE')
    row = ui.row(align=True)
    button(row,'HANG')
    button(row,'FOLD')
    ui.prop(s,'folder')
    button(ui,'EXPORT')
