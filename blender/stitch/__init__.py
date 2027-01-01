# SPDX-License-Identifier: GPL-3.0-or-later
import math
import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty
from mathutils import Vector


from .patterns import extend, SLEEVES
from . import panel_cut
from . import tools, accessories, atelier, trim, closures, motion, game_export, anchors, cascadeur, autofit, live, details, drape_finish, shell

CUTS = [
    ("TOP", "Tank top", ""), ("CROP", "V-neck crop", ""),
    ("PEPLUM", "Peplum top", ""), ("DRESS", "Dress", ""),
    ("HIGHLOW", "High-low dress", ""), ("SKIRT", "Skirt", ""),
    ("FLUTE", "Fluted skirt", ""), ("BIAS", "Asymmetric skirt", ""),
    ("HOODIE", "Hoodie", ""), ("TEE", "T-shirt", ""),
    ("CARGO", "Cargo trousers", ""), ("JACKET", "Open jacket", ""),
    ("GOWN", "Sleeved dress", "")]
SKIRTS = {'SKIRT', 'FLUTE', 'BIAS'}


class StitchSettings(bpy.types.PropertyGroup):
    atlas_size: EnumProperty(name="Fabric texture", items=[("2048","2K","Standard"),("4096","4K","Detailed stitching and printing")],default="2048")
    print_image: PointerProperty(name="Stamp image",type=bpy.types.Image)
    print_width: FloatProperty(name="Print width",subtype='DISTANCE',default=.14,min=.005,max=2.)
    print_angle: FloatProperty(name="Rotation",subtype='ANGLE',default=0.)
    print_opacity: FloatProperty(name="Opacity",default=1.,min=0.,max=1.)
    print_color: bpy.props.FloatVectorProperty(name="Emblem ink",subtype='COLOR',size=3,min=0,max=1,default=(1.,.77,.36))
    taper: FloatProperty(name="Cuff taper",default=1,min=0,max=1.5)
    layer_hem: FloatProperty(name="Tee layer allowance (mm)",default=0,min=0,max=50)
    layer_check: PointerProperty(name="Check against",type=bpy.types.Object)
    soft_cut: bpy.props.BoolProperty(name="Soft drape and shaping",default=False)
    wrinkle: FloatProperty(name="Compression folds",default=1,min=0,max=2)
    hood_down: bpy.props.BoolProperty(name="Hood down",default=True)
    fit_collar: FloatProperty(name="Collar height (mm)",default=20,min=0,max=65)
    fit_welts: bpy.props.BoolProperty(name="Slanted pocket welts",default=True)
    fit_trim: bpy.props.FloatVectorProperty(name="Binding",subtype='COLOR',size=3,min=0,max=1,default=(.018,.036,.046))
    fit_hem: FloatProperty(name="Fitted hem below waist (cm)",default=15,min=4,max=40)
    fit_passes: IntProperty(name="Clearance refinements",default=1,min=0,max=2,
        description="Split each simulated face into four and correct penetration on each pass. Choose before attaching trim")
    engine_format: EnumProperty(name="Format",items=[('GLB','glTF binary (.glb)',''),('FBX','FBX',''),('OBJ','Wavefront OBJ',''),('UNITY','Unity • FBX',''),('UNREAL','Unreal Engine • FBX','')])
    engine_skin: bpy.props.BoolProperty(name='Keep armature',description='Export the original weighted mesh and rig with optional joint animation',default=False)
    rigid_target: PointerProperty(name="Rigid target", type=bpy.types.Object)
    engine_physics: bpy.props.BoolProperty(name="Include runtime cloth (.stc)", default=False)
    engine_clip: bpy.props.BoolProperty(name="Bake morph animation",default=False)
    engine_step: IntProperty(name="Sample every N frames",default=1,min=1,max=120)
    engine_separate: bpy.props.BoolProperty(name="Separate file per garment",default=True)
    fabric: bpy.props.FloatVectorProperty(name="Fabric",subtype='COLOR',size=3,min=0,max=1,default=(.07,.13,.17))
    hem: FloatProperty(name="Binding (mm)",default=18,min=3,max=45)
    spacing: FloatProperty(name="Spacing (mm)", default=20, min=3, max=100)
    depth: FloatProperty(name="Pocket depth (mm)", default=14, min=5, max=50)
    style: EnumProperty(name="Cut", items=CUTS)
    chest: FloatProperty(name="Chest (cm)", default=96, min=30, max=220)
    waist: FloatProperty(name="Waist (cm)", default=78, min=25, max=220)
    hips: FloatProperty(name="Hips (cm)", default=102, min=30, max=240)
    ease: FloatProperty(name="Ease (cm)", default=4, min=0, max=50)
    relaxed_cut: bpy.props.BoolProperty(name="Relaxed cut", default=False,
        description="Use the original boxy torso and full sleeves when drafting a new garment")
    flare: FloatProperty(name="Hem flare (cm)", default=40, min=0, max=200)
    length: FloatProperty(name="Below waist (cm)", default=62, min=24, max=140)
    density: IntProperty(name="Panel columns", default=32, min=8, max=64, step=2)
    folds: FloatProperty(name="Fabric fullness", default=.6, min=0, max=1)
    angle: FloatProperty(name="Sleeve drop", subtype='ANGLE', default=0, min=0, max=1.23)
    sleeve_length: FloatProperty(name="Sleeve length (cm, 0 = auto)",default=0,min=0,max=90)
    cuff: FloatProperty(name="Cuff width factor",default=.79,min=.55,max=1.3)
    opening: FloatProperty(name="Front gap (cm)",default=5,min=.6,max=20)
    split: bpy.props.BoolProperty(name="Open front", default=False)
    gathers: FloatProperty(name="Gather depth (cm)",default=2.6,min=0,max=6)
    pleats: IntProperty(name="Folds per panel",default=6,min=2,max=14)
    inseam: FloatProperty(name="Inseam (cm)", default=74, min=30, max=120)
    height: FloatProperty(name="Waist to shoulder (cm)", default=44, min=25, max=75)
    ratios: bpy.props.FloatVectorProperty(name="Depth / width",size=3,
                                          default=(.74,.74,.74),min=.4,max=1.5)
    folder: bpy.props.StringProperty(name="Output folder", subtype='DIR_PATH', default="//physics")
    resolution: EnumProperty(name="Bake size", items=[(str(i),str(i),"") for i in (256,512,1024,2048)], default="1024")
    jacket_front: EnumProperty(name="Jacket front",items=[
        ('BUTTONS','Button placket','Overlapping fronts with six fasteners'),
        ('ZIP','Zip','Continuous slider')],default='BUTTONS')
    cargo_left: PointerProperty(name="Left item", type=bpy.types.Object, poll=lambda self, obj: obj.type == 'MESH')
    cargo_right: PointerProperty(name="Right item", type=bpy.types.Object, poll=lambda self, obj: obj.type == 'MESH')
    mass_left: FloatProperty(name="Left kg", min=.001, max=1., default=.2)
    mass_right: FloatProperty(name="Right kg", min=.001, max=1., default=.75)
    body: PointerProperty(name="Avatar", type=bpy.types.Object,
                          poll=lambda self, obj: obj.type == 'MESH')


def create(ctx, name, points, faces, origin):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    ctx.collection.objects.link(obj)
    obj.location = origin
    for other in ctx.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    ctx.view_layer.objects.active = obj
    return obj


def draft(ctx, s):
    n = s.density + s.density % 2
    skirt = s.style in SKIRTS or s.style == 'CARGO'
    bottom = {'TOP': 18, 'CROP': -5, 'PEPLUM': 19, 'CARGO': 26, 'TEE': 27, 'JACKET': 23, 'HOODIE': 25}.get(s.style, s.length)
    top = 0 if skirt else 44
    rows = round((top + bottom) * n / 52)
    profile = [(-bottom, s.hips + (0 if s.style == 'TOP' else s.flare)),
               (max(-18, -bottom + 1), s.hips), (0, s.waist),
               (25, s.chest), (44, s.chest * .92)]
    if s.style == 'CROP':
        profile = profile[2:]
    elif s.style == 'PEPLUM':
        profile = [(-19, s.hips + s.flare + 32)] + profile[2:]
    if s.style in {'HOODIE','TEE','JACKET'}:
        chest = max(s.chest, s.waist) + (24 if s.style == 'TEE' else 16)
        hem = max(s.hips + 8, chest)
        profile = [(-bottom, hem - (10 if s.style == 'HOODIE' else 0)),
                   (-bottom+5, hem), (25, chest), (44, chest*.96)]
        if not s.relaxed_cut:
            chest = max(s.chest, s.waist) + (6 if s.style == 'HOODIE' else 4)
            waist = max(s.waist + 4, chest * .88)
            hem = max(s.hips + 2, waist)
            profile = [(-bottom, hem), (0, waist), (25, chest), (44, chest*.96)]
    elif s.style == 'CARGO':
        profile = [(-26, s.hips+12), (-16, s.hips+10), (-4, s.waist+4), (0, s.waist)]
    points, faces = [], []
    offset = (max(v for _, v in profile) + s.ease) / 400 + .06
    for side in (-1, 1):
        for j in range(rows + 1):
            z = -bottom + (top + bottom) * j / rows
            for (a, lo), (b, hi) in zip(profile, profile[1:]):
                if z <= b + .0001:
                    t = (z-a)/(b-a)
                    if a >= -18 or s.style == 'CARGO':
                        t = t*t*(3-2*t)
                    half = (lo + (hi-lo)*t + s.ease) / 400
                    break
            for i in range(n + 1):
                u = 2*i/n - 1
                span = .30 if s.style in SLEEVES else .40
                dip = (8 if side == -1 else 2.5)*math.sqrt(max(0,1-(u/span)**2))
                if s.style in {'CROP', 'HIGHLOW'} and side == -1:
                    dip = 15 * max(0, 1-abs(u)/.44)
                slope = 4.2 if s.style in SLEEVES else 2.7
                h = z - (dip + slope*abs(u)**2)*max(0, (z-25)/19)
                if s.style == 'HIGHLOW':
                    h += side * 0.32 * min(0, z) * math.cos(u*math.pi/2)
                elif s.style == 'BIAS':
                    h += .36 * z * u
                if h > 0:
                    h *= s.height/44
                k = len(points)
                points.append((side*offset + u*half, 0, h/100))
                if i and j:
                    faces.append((k-n-2, k-n-1, k, k-1))
    arm=round(19*rows/(top+bottom))
    length=max(.1,s.sleeve_length/100) if s.sleeve_length else {'TEE':.235,'GOWN':.31}.get(s.style,.54)
    split=s.style=='JACKET' or (s.split and not skirt)
    groups,info=panel_cut.extras(points,faces,s,n,rows,arm,length,split)
    obj = create(ctx, "Stitches — Atelier | Flat " + s.style, points, faces, ctx.scene.cursor.location)
    for key,value in info.items():
        obj[key]=value
    for name,ids in groups.items():
        obj.vertex_groups.new(name=name).add(list(ids),1.,'REPLACE')
    obj["inseam"] = s.inseam/100
    obj["split"]=split
    obj["opening"]=s.opening/100
    obj["sleeve_length"]=length
    obj["pattern_count"]=len(points)
    basis=obj.data.attributes.new("panel_rest","FLOAT_VECTOR","POINT")
    basis.data.foreach_set("vector",[x for p in points for x in p])
    obj["cuff"]=s.cuff
    obj["relaxed_cut"]=s.relaxed_cut
    obj["gathers"]=s.gathers/100
    obj["pleats"]=min(s.pleats,max(2,n//4))
    obj["fullness"] = s.folds
    obj["angle"] = s.angle
    obj["height"] = s.height/100
    obj["ratios"] = list(s.ratios)
    obj["cut"] = s.style
    obj["draft"] = [n, rows, offset, int(skirt), round(19*rows/(top+bottom))]
    obj.show_wire = True


def sew(ctx, src, reference=False):
    n, rows, offset, skirt, arm = src["draft"]
    n, rows, arm = int(n), int(rows), int(arm)
    flat=([v.vector.copy() for v in src.data.attributes['panel_rest'].data]
          if reference else [v.co.copy() for v in src.data.vertices])
    flat,panels,placket=panel_cut.unpack(src,flat,n,rows,arm)
    points, faces, uv, pins = [], [], [], []
    layout,grain = [],[]
    front, grid = {}, {}
    neck = max(2, round(n*.2))
    if src.get("cut") in SLEEVES:
        neck = max(2, round(n*.15))
    jacket = src.get("split",src.get("cut") == "JACKET")
    chest, waist, hips = src.get("ratios",(.74,.74,.74))
    height = src.get("height",.44)
    xs, zs = zip(*[(p.x, p.z) for p in flat])
    min_x, min_z = min(xs), min(zs)
    scale = max(max(xs)-min(xs), max(zs)-min(zs), .001)
    for side in (-1, 1):
        ids = []
        for j in range(rows+1):
            start = len(ids) + (0 if side == -1 else len(flat)//2)
            left, right = flat[start].x, flat[start+n].x
            if right-left < .01:
                raise ValueError("Pattern rows must run left to right")
            for i in range(n+1):
                p = flat[start+i]
                angle = math.pi*((p.x-left)/(right-left)-.5)
                radius = (right-left)/math.pi
                lift = 0 if skirt else max(0, 1-(rows-j)/max(1, arm))
                shoulder = j == rows and not skirt and abs(i-n//2) >= neck
                seam = i in (0, n) and lift == 0
                if src.get("cut") in {'PEPLUM', 'FLUTE', 'HIGHLOW'}:
                    folds = min(6, n // 3)
                    depth = min(1, max(0, -p.z / (.19 if not skirt else .48)))
                    radius *= 1 + .105 * depth * math.cos(2*folds*angle)
                x = (left+right)/2-side*offset + radius*1.14*math.sin(angle)
                y = side*radius*.84*(math.cos(angle) + .38*math.sin(math.pi*lift))
                if not skirt:
                    # Continuous depth falloff instead of a final-row collapse.
                    t = min(1,max(0,(p.z/height-.57)/.43))
                    outer = abs(math.sin(angle))**4
                    y = side*radius*.84*(math.cos(angle)*(1-t**3)
                                        + .52*math.sin(math.pi*lift)*outer)
                    x *= 1 + .08*t
                ratio = waist + ((chest-waist)*min(1,p.z/(height*.57)) if p.z>0
                                 else (hips-waist)*min(1,-p.z/.16))
                # Preserve panel circumference when matching torso depth.
                factor = 2/(3*(1+ratio)-math.sqrt((3+ratio)*(1+3*ratio)))
                x *= factor/1.14
                y *= factor*ratio/.84
                if jacket and side == -1:
                    spread=src.get("opening",.028)/2
                    x += (-1 if i<=n//2 else 1)*spread*(1-abs(2*i/n-1))**2
                if shoulder:
                    y = 0
                point = Vector((x, y, p.z))
                if side == 1 and (seam or shoulder):
                    index = front[i, j]
                    points[index] = (points[index]+point)/2
                else:
                    index = len(points)
                    points.append(point)
                    layout.append((2*i/n-1,lift,0 if shoulder or seam else side))
                    grain.append((p.x-side*offset,0,p.z))
                    if side == -1:
                        front[i, j] = index
                    if shoulder or (skirt and j == rows):
                        pins.append(index)
                grid[side,j,i] = index
                if jacket and side == -1 and i == n//2:
                    grid[0,j,i] = len(points)
                    delta=placket[j] if placket else Vector()
                    points.append(Vector((x+spread*2, y, p.z))+delta)
                    layout.append(layout[index])
                    grain.append(grain[index])
                ids.append(index)
                if i and j:
                    corners = [-n-3, -n-2, -1, -2][:: -side]
                    faces.append([ids[c] for c in corners])
                    if jacket and side == -1 and i == n//2+1:
                        faces[-1][0] = grid[0,j-1,n//2]
                        faces[-1][-1] = grid[0,j,n//2]
                    for c in corners:
                        q = flat[start+i+1+c]
                        uv.append((.02+.96*(q.x-min_x)/scale, .02+.96*(q.z-min_z)/scale))
    from .patterns import shape
    shape(src, points, grid, rows, n)
    strips={} if src.get('atelier_binding') else None
    extend(src, points, faces, uv, grid, n, rows, arm, neck, layout, grain, panels,strips)
    if reference:return points
    obj = create(ctx, "Stitches — Atelier | " + src["cut"], points, faces, src.location)
    obj["cut"] = src["cut"]
    for field in ("sleeve_length","opening","split","cuff","gathers","pleats"):
        if field in src:
            obj[field]=src[field]
    obj["stitched"] = True
    if strips is not None:
        live_cut.correspondence(src,grid,strips,n,rows)
    mesh = obj.data
    obj["shoulder_height"] = height
    for name,values in [('stitch_layout',layout),('stitch_grain',grain),('stitch_original',points)]:
        layer=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
        layer.data.foreach_set('vector',[x for value in values for x in value])
    layer = mesh.uv_layers.new()
    for loop, coord in zip(layer.data, uv):
        loop.uv = coord
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    group = obj.vertex_groups.new(name="Anchors")
    group.add(pins, 1.0, 'REPLACE')
    mat = bpy.data.materials.get("Stitches — Atelier Indigo") or bpy.data.materials.new("Stitches — Atelier Indigo")
    mat.diffuse_color = (.07, .16, .32, 1)
    mesh.materials.append(mat)
    cloth = obj.modifiers.new("Drape", 'CLOTH')
    cloth.settings.vertex_group_mass = group.name
    cloth.settings.quality = 5
    cloth.collision_settings.distance_min = .004
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = .004
    body = ctx.scene.stitch.body
    if body and body != src and not any(m.type == 'COLLISION' for m in body.modifiers):
        body.modifiers.new("Stitches — Atelier collision", 'COLLISION')
    src.hide_set(True)
    src.hide_render = True


def freeze(ctx, src):
    import bmesh
    evaluated = src.evaluated_get(ctx.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if e.is_wire], context='EDGES')
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Stitches — Atelier | Game", mesh)
    obj.matrix_world = src.matrix_world
    obj["cut"] = src.get("cut","Custom")
    for group in src.vertex_groups:
        obj.vertex_groups.new(name=group.name)
    for mod in src.modifiers:
        if mod.type == 'ARMATURE':
            obj.modifiers.new("Rig", 'ARMATURE').object = mod.object
    ctx.collection.objects.link(obj)
    for other in ctx.selected_objects:
        other.select_set(False)
    src.hide_set(True)
    src.hide_render = True
    obj.select_set(True)
    ctx.view_layer.objects.active = obj
    return len(mesh.polygons)


class STITCH_OT_build(bpy.types.Operator):
    bl_idname = "stitch.build"
    bl_label = "Stitches — Atelier"
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[("DRAFT", "Draft", ""), ("SEW", "Sew", ""),
                                ("GAME", "Game copy", "")])

    def execute(self, context):
        src = context.active_object
        if self.action == 'DRAFT':
            draft(context, context.scene.stitch)
        elif self.action=='SEW' and src and src.get('atelier_preview'):
            return bpy.ops.stitch.live_cut(action='SEW')
        elif self.action == 'SEW' and src and "draft" in src:
            try:
                sew(context, src)
            except ValueError as error:
                self.report({'ERROR'}, str(error))
                return {'CANCELLED'}
        elif self.action == 'GAME' and src and src.get("stitched"):
            count = freeze(context, src)
            self.report({'INFO'}, f"Game copy created with {count:,} triangles")
        else:
            self.report({'ERROR'}, "Select the matching garment")
            return {'CANCELLED'}
        return {'FINISHED'}


class STITCH_OT_pick_panel(bpy.types.Operator):
    bl_idname='stitch.pick_panel'
    bl_label='Select pattern piece'
    bl_options={'UNDO'}
    piece:bpy.props.StringProperty()

    def execute(self,ctx):
        obj=ctx.object
        if ctx.mode!='EDIT_MESH' or self.piece not in obj.vertex_groups:
            return {'CANCELLED'}
        bpy.ops.mesh.select_all(action='DESELECT')
        obj.vertex_groups.active_index=obj.vertex_groups[self.piece].index
        bpy.ops.object.vertex_group_select()
        return {'FINISHED'}


class STITCH_PT_sidebar(bpy.types.Panel):
    bl_order = 1
    bl_label = "Stitches — Atelier"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Stitches — Atelier"

    def draw(self, context):
        ui = self.layout
        obj=context.active_object
        if obj and obj.get("atelier_sculpt_edit") and context.mode in {'SCULPT','OBJECT'}:
            ui.label(text="Live sculpt • Keep topology fixed")
            ui.operator('stitch.live_sculpt',text="Save live sculpt",icon='CHECKMARK').action='SAVE'
            ui.operator('stitch.live_sculpt',text="Discard sculpt changes").action='CANCEL'
            return
        if context.mode == 'EDIT_MESH':
            if 'pattern_count' in context.object:
                ui.label(text='Edit panels in X and Z')
                if context.object.get('atelier_preview'):
                    row=ui.row(align=True)
                    row.operator('stitch.cut_seam',text='Pair edges')
                    row.operator('stitch.cut_seam',text='Unpick').release=True
                    ui.operator('stitch.place_panel')
                for group in context.object.vertex_groups:
                    ui.operator('stitch.pick_panel',text=group.name).piece=group.name
                return
            if context.object.get('board_target'):
                board.draw(ui)
            tools.draw(ui, context.scene.stitch, True)
            return
        ui.enabled = context.mode == 'OBJECT'
        s = context.scene.stitch
        obj = context.active_object
        if obj and 'pattern_count' in obj:
            box=ui.box()
            box.label(text=f"{len(obj.vertex_groups)} pieces • Tab to edit")
            if obj.get('atelier_preview'):
                box.operator('stitch.live_cut',text='Sew and simulate').action='SEW'
                return
            box.prop(s,'body')
            if s.body:
                box.operator('stitch.fit_avatar',text='Sew and fit selected draft').use_draft=True
            box.operator('stitch.build',text='Sew and add cloth').action='SEW'
        if obj and obj.get('stitch_render_surface'):
            ui.label(text="Render surface • varying topology")
            ui.prop(s,'layer_check')
            ui.operator('stitch.check_surface')
            ui.operator('stitch.restore_source')
            return
        if obj and obj.get('atelier_source'):
            ui.operator('stitch.live_cut',text='Edit flat pieces').action='EDIT'
        row=ui.row(align=True)
        row.operator('stitch.interior',text='Curtain').kind='CURTAIN'
        row.operator('stitch.interior',text='Cushion').kind='CUSHION'
        row.operator('stitch.interior',text='Throw').kind='THROW'
        ui.operator('stitch.studio',icon='MOD_CLOTH').block='FREE'
        ui.operator('stitch.studio',text='Stitch selected planes',icon='MESH_PLANE').block='PLANES'
        box=ui.box()
        if obj and obj.type=='MESH':
            if obj.get("atelier_design"):
                ui.operator('stitch.live_sculpt',icon='SCULPTMODE_HLT').action='START'
                if obj.get("atelier_live_sculpt"):
                    ui.operator('stitch.live_sculpt',text="Clear live sculpt").action='CLEAR'
            ui.operator('stitch.sculpt_copy',icon='SCULPTMODE_HLT')
            if "Obi tension" in obj:ui.prop(obj,'["Obi tension"]',text="Obi tension (refit)")
        box.label(text="Fit a live block")
        box.prop(s,"jacket_front")
        box.prop(s,"atlas_size")
        box.prop(s,'body',text="Avatar")
        grid=box.grid_flow(columns=2,align=True)
        for style,label in [('HOODIE','Hoodie'),('JACKET','Jacket'),('CARGO','Cargo trousers'),('DRESS','Dress'),('KIMONO','Kimono + obi')]:
            grid.operator('stitch.studio',text=label).block=style
        header,loads = ui.panel("atelier_loads",default_closed=True)
        header.label(text="Cargo pocket contents")
        if loads:
            for side in ("left","right"):
                loads.prop(s,"cargo_"+side)
                loads.prop(s,"mass_"+side)
            loads.label(text="Linked miniatures   /   1 and 2 to unload")
        header,printing = ui.panel("atelier_print",default_closed=True)
        header.label(text="Design stamp   /   T in studio")
        if printing:
            printing.operator("stitch.stamp_file",text="Load PNG, SVG or image")
            printing.template_ID(s,"print_image")
            if not s.print_image:
                printing.prop(s,"print_color")
            for prop in ("print_width","print_angle","print_opacity"):
                printing.prop(s,prop)
        tools.pattern_ui(ui,s)
        if obj and obj.get('panels'):
            ui.operator('stitch.board', text='Open flat pattern board').action = 'OPEN'
        ui.label(text="Preset blocks")
        ui.label(text="Place cursor at waist center")
        ui.prop(s, "style")
        ui.prop(s, "body")
        if s.style in {'JACKET','TEE','TOP','HOODIE'}:
            ui.prop(s,'fit_hem')
        ui.prop(s,'fit_passes')
        ui.prop(s,'soft_cut')
        if s.soft_cut:
            ui.prop(s,'wrinkle')
            if s.style in SLEEVES:ui.prop(s,'taper')
            if s.style=='HOODIE':ui.prop(s,'hood_down')
        ui.operator('stitch.fit_avatar',icon='MOD_CLOTH')
        if s.body:
            ui.operator('stitch.live_cut',text='Draft for avatar').action='FIT'
        if obj and obj.get('stitch_fitted'):
            for k in ('fit_collar','fit_welts','fit_trim'):ui.prop(s,k)
            ui.operator('stitch.bound_details')
            if obj.get('cut')=='TEE':ui.prop(s,'layer_hem')
            ui.operator('stitch.render_surface')
            if obj.get('cut') in {'JACKET','CARGO','HOODIE'}:
                ui.operator('stitch.add_pockets')
        ui.operator("stitch.tool", text="Measure avatar").action = 'MEASURE'
        ui.prop(s, "ratios", text="Chest depth", index=0)
        ui.prop(s, "ratios", text="Waist depth", index=1)
        ui.prop(s, "ratios", text="Hip depth", index=2)
        if s.style == 'CARGO':
            ui.prop(s, "inseam")
        elif s.style not in SKIRTS:
            ui.prop(s, "height")
            ui.prop(s, "chest")
        for field in ("waist", "hips", "ease"):
            if field != "hips" or s.style != "CROP":
                ui.prop(s, field)
        if s.style in SKIRTS | {'DRESS','HIGHLOW','GOWN'}:
            ui.prop(s, "length")
        if s.style in SKIRTS | {'DRESS','HIGHLOW','GOWN','PEPLUM'}:
            ui.prop(s, "flare")
        if s.style in SLEEVES:
            ui.prop(s, "angle")
            ui.prop(s,"sleeve_length")
            ui.prop(s,"cuff")
            if s.style in {'TEE','JACKET','HOODIE'}:
                ui.prop(s,"relaxed_cut")
        if s.style not in SKIRTS|{'CARGO'}:
            if s.style!='JACKET':
                ui.prop(s,'split')
            if s.split or s.style=='JACKET':
                ui.prop(s,'opening')
        if s.style in SKIRTS|{'GOWN','DRESS','HIGHLOW'}:
            ui.prop(s,'gathers')
            ui.prop(s,'pleats')
        ui.prop(s, "folds")
        ui.prop(s, "density")
        ui.operator("stitch.live_cut", text="1   Draft panels").action = 'FLAT'
        ui.label(text="Edit in front view • X and Z")
        row = ui.row()
        row.enabled = bool(obj and "draft" in obj)
        row.operator("stitch.build", text="2   Sew and add cloth").action = 'SEW'
        ui.label(text="Play from frame 1, then pause")
        row = ui.row()
        row.enabled = bool(obj and obj.get("stitched"))
        row.operator("stitch.build", text="3   Make game copy").action = 'GAME'


        tools.draw(ui, s)


from . import live_sculpt, interiors, live_cut, wraps, regions, wardrobe, footwear, board, studio, stamps
classes = live_cut.classes + (live_sculpt.STITCH_OT_live_sculpt, interiors.STITCH_OT_interiors, stamps.STITCH_OT_stamp_file, studio.STITCH_OT_studio, studio.STITCH_OT_sculpt_copy, board.STITCH_OT_board,) + wraps.classes + regions.classes + footwear.classes + wardrobe.classes + shell.classes + anchors.classes + cascadeur.classes + game_export.classes + (drape_finish.STITCH_OT_patch,details.STITCH_OT_details,live.STITCH_OT_live,autofit.STITCH_OT_fit,motion.STITCH_OT_motion,) + closures.classes + atelier.classes + trim.classes + (accessories.AccessorySettings, accessories.STITCH_OT_accessory,
           accessories.STITCH_PT_accessories, StitchSettings, STITCH_OT_build, tools.STITCH_OT_tool,
           tools.freeform.STITCH_OT_trace, STITCH_OT_pick_panel, STITCH_PT_sidebar)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.stitch = PointerProperty(type=StitchSettings)
    bpy.types.Scene.atelier = PointerProperty(type=atelier.AtelierSettings)
    bpy.types.Scene.stitch_trim = PointerProperty(type=trim.TrimSettings)
    bpy.types.Scene.stitch_closures = PointerProperty(type=closures.ClosureSettings)
    bpy.types.Scene.stitch_accessory = PointerProperty(type=accessories.AccessorySettings)


def unregister():
    del bpy.types.Scene.stitch_closures
    del bpy.types.Scene.stitch_trim
    del bpy.types.Scene.atelier
    del bpy.types.Scene.stitch_accessory
    del bpy.types.Scene.stitch
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
