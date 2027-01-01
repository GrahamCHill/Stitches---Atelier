# SPDX-License-Identifier: GPL-3.0-or-later
"""Split drafting canvas and native 3D viewport."""
import json
import math
import time
import bpy
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector, Quaternion
from .contact import Body
from . import strain
from bpy_extras import view3d_utils as view
from .draft_solver import build, curve, Cloth

TOOLS = ("Draw","Move","Curve","Sew","Line","Dart","Pleat","Grab")
COLORS = [(0.23,.86,.78,1),(.99,.69,.31,1),(.84,.53,.99,1),(.53,.73,1,1)]
WHITE = (.89,.94,.97,1)
MUTED = (.55,.68,.75,1)


class STITCH_OT_studio(bpy.types.Operator):
    bl_idname = "stitch.studio"
    bl_label = "Open live pattern studio"
    bl_options = {'UNDO','BLOCKING'}
    block: bpy.props.EnumProperty(name="Live block",default="FREE",items=[
        ("FREE","Freeform","Open or draw a pattern"),
        ("PLANES","Stitch selected planes","Copy flat meshes into the custom pattern view"),
        ("KIMONO","Kimono","Diagonal collar and adjustable obi"),
        ("HOODIE","Hoodie","Hood and sleeves"),
        ("JACKET","Jacket","Closed jacket with printed trim"),
        ("CARGO","Cargo trousers","Tapered trousers with load-bearing pouches"),
        ("DRESS","Dress","Short sleeves and a flared hem")])

    def invoke(self,ctx,event):
        from . import create
        if ctx.object and ctx.object.get("atelier_sculpt_edit"):
            self.report({'ERROR'},"Save or discard the live sculpt before opening the pattern")
            return {'CANCELLED'}
        self.area = ctx.area
        self.region = next(r for r in ctx.area.regions if r.type=='WINDOW')
        sp = ctx.space_data
        self.rv = sp.region_3d
        self.saved = (sp.show_region_ui,sp.show_region_toolbar,sp.overlay.show_overlays,
                      self.rv.view_location.copy(),self.rv.view_rotation.copy(),
                      self.rv.view_distance,self.rv.view_perspective,sp.shading.color_type)
        body = ctx.scene.stitch.body
        self.panel_cache={}
        self.show_strain=False
        self.strain_limit=.10
        self.overlay_cache=None
        imported=None
        if self.block=="PLANES":
            from .plane_import import design
            sources=[o for o in ctx.selected_objects if o.type=='MESH' and o!=body]
            try:
                center,imported=design(sources,ctx.scene.stitch.spacing/1000)
            except ValueError as error:
                self.report({'ERROR'},str(error))
                return {'CANCELLED'}
        if self.block not in {"FREE","PLANES"} and (not body or body.type!="MESH"):
            self.report({'ERROR'},"Set an avatar mesh before fitting a live block")
            return {'CANCELLED'}
        self.control=None
        self.body = body
        self.tree = Body(ctx,body) if body else None
        self.frame = ctx.scene.frame_current
        self.animate = self.painting = False
        self.zoom = 1.
        self.radius = .055
        self.erase = False
        self.obj = ctx.object
        if self.block!="FREE" or not self.obj or not self.obj.get("atelier_design"):
            origin = ctx.scene.cursor.location.copy()
            if body:
                bounds = [body.matrix_world @ Vector(p) for p in body.bound_box]
                low,high = min(v.z for v in bounds),max(v.z for v in bounds)
                origin = Vector(((min(v.x for v in bounds)+max(v.x for v in bounds))/2,
                                 sum(v.y for v in bounds)/8,low+.715*(high-low)))
                torso = [v.y for v in self.tree.points if abs(v.z-origin.z)<.06*(high-low)
                         and abs(v.x-origin.x)<.08*(high-low)]
                if torso:
                    origin.y = (min(torso)+max(torso))/2
            if imported:origin=center
            self.obj = create(ctx,"Atelier | Live pattern",[],[],origin)
            mat = bpy.data.materials.new("Atelier | Ocean twill")
            mat.diffuse_color = (.035,.34,.32,1)
            self.obj.data.materials.append(mat)
            self.obj["atelier_design"] = json.dumps(dict(pieces=[],seams=[]))
        if self.obj.rotation_euler.to_matrix()!=Quaternion().to_matrix() or tuple(self.obj.scale)!=(1.,1.,1.) or self.obj.parent:
            self.report({'ERROR'},"Live pieces need their original orientation and scale")
            return {'CANCELLED'}
        self.data = json.loads(self.obj["atelier_design"])
        if imported:
            self.data=imported
        elif self.block!="FREE":
            from .live_blocks import draft
            from .block_finish import PALETTE
            if self.block=="KIMONO":
                from .kimono import draft as wrap_draft
                self.data=wrap_draft(round(high-low,5))
            else:
                self.data=draft(self.block,round(high-low,5))
            self.data["atlas_size"]=int(ctx.scene.stitch.atlas_size)
            if self.block=="JACKET":
                self.data["front"]=ctx.scene.stitch.jacket_front
            self.obj.name="Atelier | "+self.block.title()
            self.obj.active_material.diffuse_color=(*PALETTE.get(self.block,(.045,.112,.214)),1.)
        self.step = self.data.setdefault("spacing",ctx.scene.stitch.spacing/1000)
        if self.data.get("cut"):
            self.zoom=.60 if self.data["cut"]=="CARGO" else .42
        self.slot = 0
        self.tool = "Draw" if not self.data["pieces"] else "Move"
        self.pending = []
        self.first = self.drag = self.grab = self.sim = None
        self.mirror = self.play = self.flip = False
        self.width = .035
        self.mouse = Vector((0,0))
        self.note = "Click corners   /   Enter closes a piece"
        self.history = []
        sp.show_region_ui = sp.show_region_toolbar = sp.overlay.show_overlays = False
        sp.shading.color_type = 'MATERIAL'
        self.rv.view_perspective = 'ORTHO'
        self.rv.view_rotation = Quaternion((1,0,0),math.pi/2)
        self.rv.view_distance = 1.68
        if 'plane_extent' in self.data:
            from mathutils import Matrix
            self.zoom=min(1.,.26/self.data['plane_span'])
            self.rv.view_distance=max(.1,3.4*self.data['plane_extent'])
            _,x,y=map(Vector,self.data['pieces'][0]['basis'])
            self.rv.view_rotation=Matrix((x,y,x.cross(y))).transposed().to_quaternion()
            self.tool='Sew'
            self.note="Pick two edges   /   F flips pairing   /   X unpicks"
        self.center()
        if self.data["pieces"]:
            try:
                self.rebuild()
                if self.data.get("cut") and self.tree:
                    from .block_finish import finish
                    self.fit_block()
                    if self.block=="KIMONO":
                        self.relax_pattern(automatic=True)
                    if self.block!="FREE" and self.data["cut"]!="KIMONO":
                        finish(self.obj,self.data)
                    sp.shading.color_type='MATERIAL' if self.data['cut']=='KIMONO' else 'TEXTURE'
                    self.zoom=.42 if self.block!='CARGO' else .60
                    self.rv.view_distance=2.9
                    self.center()
                    self.rv.view_location.z=self.obj.location.z-.205*1.81*self.step/.027
                    self.note="A animates   /   R opens the cut   /   L refits"
            except ValueError as exc:
                if imported:
                    bpy.data.objects.remove(self.obj,do_unlink=True)
                    for o in sources:o.select_set(True)
                    ctx.view_layer.objects.active=sources[0]
                self.restore()
                self.report({'ERROR'},str(exc))
                return {'CANCELLED'}
        if imported:
            for o in sources:o.hide_set(True)
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.paint,(),'WINDOW','POST_PIXEL')
        self.strain_handle=bpy.types.SpaceView3D.draw_handler_add(self.draw_strain,(),'WINDOW','POST_VIEW')
        self.next_tick=0.
        self.timer = ctx.window_manager.event_timer_add(1/120,window=ctx.window)
        ctx.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def fit_block(self):
        from .live_blocks import settle
        if not self.tree:
            raise ValueError("Set an avatar before fitting")
        if self.sim.weld:
            self.rebuild()
        if self.data['cut']=='KIMONO':
            from .kimono import fit
            if "Obi tension" not in self.obj:
                self.obj["Obi tension"]=1.
                self.obj.id_properties_ui("Obi tension").update(min=0.,max=1.)
            self.sim=fit(self.data,self.tree,self.obj.location,float(self.obj["Obi tension"]))
        else:
            self.sim,_ = settle(self.data,self.tree,self.obj.location)
        if hasattr(self.sim,"trim"):
            self.control="Zip closed" if self.sim.cut=="JACKET" else "Pocket opening"
            if hasattr(getattr(self.sim,"zip",None),"fastened"):
                self.control="Button 1"
                for j in range(1,7):
                    name=f"Button {j}"
                    if name not in self.obj:
                        self.obj[name]=1.
                        self.obj.id_properties_ui(name).update(min=0.,max=1.)
            if self.control not in self.obj:
                self.obj[self.control]=1. if self.sim.cut=="JACKET" else .25
                self.obj.id_properties_ui(self.control).update(min=0.,max=1.,soft_min=0.,soft_max=1.)
            self.read_control()
        self.write_joined(self.sim.weld)
        self.update_surface()
        self.note="1-6 toggle buttons   /   K keys selection" if self.control and self.control.startswith("Button ") else "Block fitted   /   A animates"

    def relax_pattern(self,automatic=False):
        from .relax import propose
        if self.obj.get("atelier_live_sculpt"):
            raise ValueError("Relax before sculpting to keep the original topology")
        try:
            revised=propose(self.data,self.sim)
        except ValueError:
            if automatic:return
            raise
        original=self.data
        self.save()
        try:
            self.data=revised
            self.first=self.drag=self.grab=None
            self.rebuild()
            if revised.get("cut") and self.tree:
                self.fit_block()
            elif self.sim.links:
                self.play=True
        except ValueError:
            self.data=original
            self.history.pop()
            self.rebuild()
            if original.get("cut") and self.tree:self.fit_block()
            raise
        if not automatic:
            self.show_strain=True
            self.note="Relaxed pattern   /   U undo   /   H stretch map"

    def read_control(self):
        if self.control:
            value=min(1.,max(0.,float(self.obj[self.control])))
            if self.control.startswith("Button "):
                self.sim.zip.fastened[:]=[float(self.obj[f"Button {j}"]) for j in range(1,7)]
            elif self.control=="Zip closed":
                self.sim.zip.closed=value
            else:
                self.sim.pocket_open=value

    def center(self):
        self.rv.view_location = self.obj.location-self.rv.view_rotation @ Vector((self.rv.view_distance*.365,0,.0))

    def rebuild(self):
        for child in list(self.obj.children):
            if child.get("atelier_load"):
                bpy.data.objects.remove(child,do_unlink=True)
        self.play = self.animate = self.stepping = False
        self.sculpt=None
        self.overlay_cache=None
        self.control=None
        panel_ids = []
        geom = build(self.data,self.step,panel_ids,cache=self.panel_cache)
        self.panel_ids=panel_ids
        self.flat=None
        mesh = self.obj.data
        mesh.clear_geometry()
        mesh.from_pydata(geom[0],geom[-1],geom[1])
        mesh.update()
        uv = mesh.uv_layers.new()
        if mesh.loops:
            import numpy as np
            indices=np.empty(len(mesh.loops),dtype=np.int32)
            mesh.loops.foreach_get('vertex_index',indices)
            uv.data.foreach_set('uv',np.asarray(geom[2],dtype='f')[indices].ravel())
            mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        self.sim = Cloth(geom,self.tree,self.obj.location) if geom[0] else None
        self.grab = None
        if self.sim:
            import hashlib
            signature = hashlib.sha256(self.sim.x.tobytes()).hexdigest()
            self.sim.live_preview=not self.data.get("cut")
            self.sim.arrange(self.data,panel_ids)
            self.obj.data.vertices.foreach_set("co",self.sim.x.astype("f").ravel())
            mesh.update()
            if self.data.get("layout")!=signature:
                if self.data.pop("brushes",None):
                    self.note = "Panel layout changed. Repaint fabric controls"
                self.data.pop("anchors",None)
            self.data["layout"] = signature
            for k,target in self.data.get("anchors",{}).items():
                self.sim.targets[int(k)] = target
            for name,values in self.data.get("brushes",{}).items():
                field = getattr(self.sim,name)
                for index,value in values.items():
                    if int(index)<len(field):
                        field[int(index)] = value
        self.obj["atelier_design"] = json.dumps(self.data)
        if self.sim and self.obj.get("atelier_live_sculpt") and not self.data.get("cut"):
            self.update_surface()

    def join_seams(self):
        from .seam_join import Weld
        sim = self.sim
        if not sim.links:
            raise ValueError("Choose Sew and pair two edges before joining")
        if sim.weld:
            raise ValueError("Already joined. Reset to edit the flat pieces")
        if any((Vector(sim.x[i])-Vector(sim.x[j])).length>.08 for i,j in sim.links):
            raise ValueError("Let the seams close before joining")
        weld = Weld(len(sim.x),sim.links,sim.faces)
        STITCH_OT_studio.write_joined(self,weld)
        if self.obj.get("atelier_live_sculpt"):self.update_surface()

    def write_joined(self,weld):
        self.sculpt=None
        sim=self.sim
        mesh = self.obj.data
        import numpy as np
        vertex=np.empty(len(mesh.loops),dtype=np.int32)
        coords=np.empty((len(mesh.loops),2),dtype='f')
        mesh.loops.foreach_get('vertex_index',vertex)
        mesh.uv_layers.active.data.foreach_get('uv',coords.ravel())
        uv=np.zeros((len(sim.x),2),dtype='f')
        uv[vertex]=coords
        sim.weld = weld
        weld.project(sim.x)
        weld.project(sim.old)
        mesh.clear_geometry()
        x=weld.reduce(sim.x)
        if hasattr(sim,"wrap"):
            sim.wrap.write(self.obj,x,uv)
            self.note="Obi fitted   /   A animates"
            return
        if hasattr(sim,"trim"):
            mesh.from_pydata(sim.trim.positions(x).tolist(),[],sim.trim.faces)
        else:
            mesh.from_pydata(x.tolist(),[],weld.faces)
        mesh.update()
        layer = mesh.uv_layers.new()
        coords=np.zeros((len(mesh.loops),2),dtype='f')
        coords[:len(weld.corners)]=uv[weld.corners]
        layer.data.foreach_set('uv',coords.ravel())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        if hasattr(sim,"trim"):
            from .attachments import assign_trim
            assign_trim(mesh,len(weld.faces),sim.cut)
        self.note = "Joined seams   /   R returns to separate pieces"

    def update_surface(self, dt=0.):
        x = self.sim.x
        if self.sim.weld:
            x = self.sim.weld.reduce(x)
            if self.tree and not getattr(self.sim,"accelerated",False):
                from .surface_check import correct
                if hasattr(self.sim,"crown"):
                    from .hood_shape import round_crown
                    x=round_crown(x+self.sim.origin,self.sim.weld.faces,self.sim.crown,
                                  self.tree.tri_tree,self.sim.scale)-self.sim.origin
                x = correct(x,self.sim.weld,self.tree.tri_tree,self.obj.location)
            if self.tree and getattr(self.sim,"cut",None)=="DRESS":
                from .waist import Waist
                origin = self.sim.origin
                if not hasattr(self.sim,"belt"):
                    self.sim.belt = Waist(x+origin,self.tree.points,origin,self.sim.scale)
                x = self.sim.belt.apply(x+origin,self.tree.points)-origin
                x = correct(x,self.sim.weld,self.tree.tri_tree,self.obj.location)
            if hasattr(self.sim,"wrap"):
                x=self.sim.wrap.positions(x)
            if hasattr(self.sim,"trim"):
                if self.sim.cut=="CARGO" and self.tree:
                    from .surface_check import clearance_pass
                    x=clearance_pass(x+self.sim.origin,self.sim.weld.faces,self.tree.tri_tree)-self.sim.origin
                x=self.sim.trim.positions(x)
                if self.sim.cut=="CARGO":
                    from .pouch import Load
                    s = bpy.context.scene.stitch
                    if not hasattr(self.sim,"loads"):
                        self.sim.loads = [Load(),Load()]
                        self.sim.loaded = [True,True]
                    for j,side in enumerate(("left","right")):
                        source = getattr(s,"cargo_"+side) if self.sim.loaded[j] else None
                        self.sim.loads[j].display(self.obj,source,x,len(x)-676+j*338,
                            self.sim.scale,getattr(s,"mass_"+side),dt)
        if self.obj.get("atelier_live_sculpt"):
            from .live_sculpt import Layer,base_attribute
            if self.sculpt is None:self.sculpt=Layer(self.obj)
            if not self.sculpt.compatible:
                self.note="Sculpt suspended   /   Restore the original panel topology"
            elif self.sim.sculpt_rest is None:
                from .sculpt_physics import SculptRest
                base_attribute(self.obj.data,x)
                self.sim.sculpt_rest=SculptRest(self.sim)
                self.sim.sculpt_rest.set_shape(self.sim,x,self.sculpt.deform(x)-x)
                self.update_surface(dt)
                return
            elif self.sim.sculpt_rest.stepped:
                # Only the editing reference is transported. The displayed
                # coordinates are the collision-resolved solver output.
                base_attribute(self.obj.data,x-(self.sculpt.deform(x)-x))
        self.obj.data.vertices.foreach_set("co",x.astype('f').ravel())
        self.obj.data.update()

    def save(self):
        self.history = self.history[-29:]+[json.dumps(self.data)]

    def project(self,v,slot):
        offset = .33*self.step/.027 if self.data.get("cut")=="CARGO" else 0.
        return Vector((self.w*(.26+.48*(slot%2)),self.h-105-(slot//2+.5)*self.row_h))+(Vector(v)+Vector((0,offset)))*self.scale

    def advance(self,ctx):
        self.stepping = True
        if self.animate:
            if ctx.scene.frame_current>=ctx.scene.frame_end:
                self.animate = self.play = False
                self.note="End of timeline"
                return
            else:
                ctx.scene.frame_set(ctx.scene.frame_current+1)
        self.read_control()
        if self.body and self.frame!=ctx.scene.frame_current:
            self.tree = Body(ctx,self.body,self.tree)
            self.sim.follow(self.tree)
            self.frame = ctx.scene.frame_current
            # One 60 Hz step per high-rate animation frame. Low-rate
            # timelines retain the second settling step.
            if not getattr(self.sim,"live_preview",False) or ctx.scene.render.fps/ctx.scene.render.fps_base<59:
                self.sim.advance(self.grab)
        self.sim.advance(self.grab)
        rate = ctx.scene.render
        self.update_surface(min(.05,rate.fps_base/rate.fps) if self.animate else .033)

    def brush(self):
        from mathutils.bvhtree import BVHTree
        ray = view.region_2d_to_vector_3d(self.region,self.rv,self.mouse)
        start = view.region_2d_to_origin_3d(self.region,self.rv,self.mouse)-self.obj.location
        if self.tool=="Sculpt":
            from .live_sculpt import Layer
            if self.sculpt is None:self.sculpt=Layer(self.obj)
            x=self.sculpt.stroke(self.obj,start,ray,self.radius,self.invert,self.erase)
            if x is None:return
            from .sculpt_physics import SculptRest
            from .live_sculpt import original
            ref=original(self.obj.data)
            if self.sim.sculpt_rest is None:self.sim.sculpt_rest=SculptRest(self.sim)
            self.sim.sculpt_rest.set_shape(self.sim,ref,x-ref)
            self.update_surface()
            return
        tree = BVHTree.FromPolygons(self.sim.x.tolist(),self.sim.faces,all_triangles=True)
        hit,n,_,_ = tree.ray_cast(start,ray)
        if hit is None:
            return
        name = {"Pin":"pin","Ease":"clearance","Raise":"relief"}[self.tool]
        values = self.data.setdefault("brushes",{}).setdefault(name,{})
        field = getattr(self.sim,name)
        for i,v in enumerate(self.sim.x):
            strength = max(0,1-(Vector(v)-hit).length/self.radius)
            if not strength:
                continue
            limit = {"pin":1.,"clearance":.024,"relief":.018}[name]
            before = field[i]
            field[i] = 0 if self.erase else max(before,limit*min(1,2*strength))
            if name=="pin":
                self.sim.targets[i] = v
                self.data.setdefault("anchors",{})[str(i)] = v.tolist()
            else:
                offset = n*(field[i]-before)
                self.sim.x[i] += offset
                self.sim.old[i] += offset
            values[str(i)] = float(field[i])
        self.obj["atelier_design"] = json.dumps(self.data)
        self.update_surface()


    def local(self):
        p = (self.mouse-self.project((0,0),self.slot))/self.scale
        return [round(c,3) for c in p]

    def strain_ready(self):
        return (self.show_strain and self.sim and self.sim.faces and self.sim.groups
                and len(self.sim.x)==len(self.panel_ids))

    def draw_strain(self):
        if bpy.context.area==self.area and self.strain_ready():
            strain.surface(self)

    def paint(self):
        if bpy.context.area!=self.area:
            return
        self.w,self.h = int(self.region.width*.48),self.region.height-55
        w,h = self.w,self.h
        count = max(2,len(self.data["pieces"])+int(self.tool=="Draw"))
        rows = (count+1)//2
        self.row_h = (h-230)/rows
        self.scale = min(w*.78,self.row_h/.85)*self.zoom
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        # Playback changes the mesh every tick, but not the pattern board.
        # Keep GPU batches local to the modal view and drop them on edits.
        cacheable=(not self.show_strain and self.play and self.tool in TOOLS and not self.pending and
                   self.first is None and not self.control)
        key=(w,h,self.tool,self.slot,self.zoom,self.note,self.mirror)
        def submit(batch,color):
            shader.bind()
            shader.uniform_float('color',color)
            batch.draw(shader)
        def draw_text(x,y,message,c,size):
            blf.size(0,size)
            blf.color(0,*c)
            blf.position(0,x,y,0)
            blf.draw(0,message)
        if cacheable and self.overlay_cache and self.overlay_cache[0]==key:
            for command in self.overlay_cache[1]:
                if len(command)==2:submit(*command)
                else:draw_text(*command)
            return
        commands=[]
        def batch(primitive,vertices,c):
            item=batch_for_shader(shader,primitive,{'pos':vertices})
            if cacheable:commands.append((item,c))
            submit(item,c)
        def draw(pts,c,fill=False):
            if len(pts)<2:
                return
            batch('TRI_FAN' if fill else 'LINE_STRIP',[(*v,0) for v in pts],c)
        def box(x,y,a,b,c):
            draw([(x,y),(x+a,y),(x+a,y+b),(x,y+b)],c,True)
        def label(x,y,text,c=WHITE,size=13):
            if cacheable:commands.append((x,y,text,c,size))
            draw_text(x,y,text,c,size)
        bg = (.014,.027,.041,1)
        box(0,0,w,h,bg)
        # Batch the drafting grid by colour instead of submitting one draw
        # call per line, especially important with several rows of panels.
        lines={}
        def grid_line(a,b,color):
            lines.setdefault(color,[]).extend([(*a,0),(*b,0)])
        for s in range(count):
            cx,cy = self.project((0,0),s)
            for i in range(-40,41):
                y = cy+i*.05*self.scale
                if abs(y-cy)<self.row_h*.46:
                    grid_line((cx-w*.225,y),(cx+w*.225,y),(.04,.065,.085,1))
                if abs(i*.05*self.scale)<w*.225:
                    x=cx+i*.05*self.scale
                    grid_line((x,cy-self.row_h*.46),(x,cy+self.row_h*.46),(.07,.1,.12,1) if not i else (.04,.065,.085,1))
        for color,vertices in lines.items():
            batch('LINES',vertices,color)
        if self.strain_ready():
            if self.flat is None:
                import numpy as np
                self.flat=np.concatenate([self.panel_cache[i][1][-1] for i in range(len(self.data['pieces']))])
            strain.pattern(self,box,label)
        for s in range(count):
            cx,cy=self.project((0,0),s)
            title = "NEW" if s>=len(self.data["pieces"]) else ("SIDE" if self.data["pieces"][s].get("side_plane") else "FLAT")
            label(cx-32,cy+self.row_h*.43,f"{s+1:02}   {title}",COLORS[0] if self.slot==s else MUTED)
        label(14,105,"N Plane   P Pin   C Ease   S Sculpt   B Raise   T Stamp   A Play   V Side   +/- Zoom",MUTED,12)
        box(0,h-78,w,78,bg)
        label(16,h-29,"ATELIER    /    PATTERN",WHITE,16)
        label(w-171,h-28,"M   Mirror "+("ON" if self.mirror else "off")+"    •    5 cm",COLORS[0])
        for i,t in enumerate(TOOLS):
            if t==self.tool:
                box(i*w/8,h-72,w/8,30,(.025,.28,.25,1))
            label(i*w/8+5,h-62,t,size=12)
        if self.sim and self.tool in {"Pin","Ease","Raise","Sculpt"}:
            field = {"Pin":self.sim.pin,"Ease":self.sim.clearance,"Raise":self.sim.relief,"Sculpt":()}[self.tool]
            for i,value in enumerate(field):
                if value>0:
                    q = view.location_3d_to_region_2d(self.region,self.rv,self.obj.location+Vector(self.sim.x[i]))
                    if q and q.x>w:
                        box(q.x-2,q.y-2,4,4,COLORS[1])
            if self.mouse.x>w:
                radius = self.radius*self.region.width/self.rv.view_distance/2
                draw([self.mouse+Vector((math.cos(t*math.pi/20),math.sin(t*math.pi/20)))*radius for t in range(41)],WHITE)
        strokes={}
        def stroke(key):
            s,i = key
            if (s,i) not in strokes:
                strokes[s,i]=[self.project(v,s) for v in curve(self.data["pieces"][s],i)]
            return strokes[s,i]
        for s,p in enumerate(self.data["pieces"]):
            for i in range(len(p["points"])):
                path = stroke((s,i))
                draw(path,WHITE)
                x,y = path[0]
                box(x-3,y-3,6,6,WHITE)
                if self.tool=="Curve" and str(i) in p["handles"]:
                    c = self.project(p["handles"][str(i)],s)
                    draw([path[0],c,path[-1]],MUTED)
                    box(c.x-4,c.y-4,8,8,COLORS[1])
            for kind,a,b,width in p["lines"]:
                a,b = self.project(a,s),self.project(b,s)
                n = Vector((a.y-b.y,b.x-a.x)).normalized()*width*self.scale
                draw([a,b],COLORS[1])
                if kind!="Line":
                    for sign in (-1,1):
                        draw([a+n*sign,b+(n*sign if kind=="Pleat" else Vector((0,0)))],COLORS[1])
            axis = Vector((math.sin(math.radians(p["angle"])),math.cos(math.radians(p["angle"]))))
            c = self.project((0,0),s)
            tip = c+axis*42
            draw([c-axis*42,tip],MUTED)
            draw([tip-axis*9+Vector((axis.y,-axis.x))*4,tip,tip-axis*9-Vector((axis.y,-axis.x))*4],MUTED)
        def pair(a,b,flip,color):
            left,right = stroke(a),stroke(b)
            if flip:
                right=right[::-1]
            draw(left,color)
            draw(right,color)
            for j in range(5):
                draw([line[round(j*(len(line)-1)/4)] if len(line)>2 else line[0].lerp(line[-1],j/4)
                      for line in (left,right)],color)
        for i,(a,b,f) in enumerate(self.data["seams"]):
            if self.tool=="Sew":
                pair(a,b,f,COLORS[i%4])
            else:
                draw(stroke(a),COLORS[i%4])
                draw(stroke(b),COLORS[i%4])
        if self.first is not None:
            if self.tool=="Sew":
                key = self.nearest()
                draw(stroke(self.first),COLORS[1])
                if key and key!=self.first:
                    pair(self.first,key,self.direction(key),COLORS[1])
            else:
                draw([self.project(self.first,self.slot),self.mouse],COLORS[1])
        if self.pending:
            path = [self.project(q,self.slot) for q in self.pending]
            draw(path+[self.mouse],COLORS[0])
            if self.mirror:
                draw([self.project((-x,y),self.slot) for x,y in self.pending],MUTED)
        box(0,0,w,97,bg)
        if len(self.data["pieces"])>self.slot:
            p = self.data["pieces"][self.slot]
            label(14,76,f"G  Grain {p['angle']}°     W  Warp {p['warp']:.2f}     E  Weft {p['weft']:.2f}     D  Depth {p['depth']*100:.0f} cm",MUTED)
        label(14,51,self.note[:70],COLORS[1],12)
        label(14,19,"Space   "+("Pause" if self.play else "Simulate")+"      J   Join     R   Reset     U   Undo      Esc   Finish")
        box(w+14,h-48,334,33,bg)
        if self.control:
            box(w+14,h-94,310,38,bg)
            label(w+23,h-81,f"{self.control}   {self.obj[self.control]:.0%}    ← / →     K key",WHITE)
        label(w+25,h-37,"3D    /    "+("LIVE CLOTH" if self.play or self.animate or getattr(self,"stepping",False) else "ARRANGEMENT")+"    H  Stretch   Q  Relax",COLORS[0])

        self.overlay_cache=(key,commands) if cacheable else None

    def nearest(self):
        best,key = float("inf"),None
        for s,p in enumerate(self.data["pieces"]):
            for i in range(len(p["points"])):
                path = [self.project(v,s) for v in curve(p,i)]
                for a,b in zip(path,path[1:]):
                    t = (self.mouse-a).dot(b-a)/max((b-a).length_squared,.0001)
                    distance = (self.mouse-a.lerp(b,max(0,min(1,t)))).length
                    if distance<best:
                        best,key = distance,[s,i]
        return key

    def direction(self,key):
        def ends(k):
            path = curve(self.data["pieces"][k[0]],k[1])
            return path[0],path[-1]
        a,b = ends(self.first)
        c,d = ends(key)
        def direction(pair,vector):
            basis=self.data['pieces'][pair[0]].get('basis')
            if basis:
                return Vector(basis[1])*vector.x+Vector(basis[2])*vector.y
            return Vector((vector.x,0,vector.y))
        return (direction(self.first,a-b).dot(direction(key,c-d))<0)!=self.flip

    def finish_piece(self,plane=False):
        pts = self.pending[:]
        if self.mirror:
            pts += [[-x,y] for x,y in reversed(pts) if abs(x)>.002]
        if len(pts)<3:
            raise ValueError("Draw at least three corners")
        self.save()
        piece=dict(points=pts,handles={},lines=[],depth=.19,angle=0,warp=.96,weft=.72)
        if plane and not self.data['pieces']:
            piece.update(basis=[[0,0,0],[1,0,0],[0,0,1]],depth=0.)
        elif self.data['pieces'] and (plane or 'basis' in self.data['pieces'][-1]):
            previous=self.data['pieces'][-1]
            side=1 if len(self.data['pieces'])%2==0 else -1
            if 'basis' in previous:
                origin,x,y=map(Vector,previous['basis'])
                depth=previous['depth']
            else:
                origin=Vector()
                x=Vector((0,1,0)) if previous.get('side_plane') else Vector((1,0,0))
                y=Vector((0,0,1))
                depth=side*previous['depth']*(1 if previous.get('side_plane') else -1)
            dx,dz=previous.get('offset',(0,0))
            shift=max(v[0] for v in previous['points'])-min(v[0] for v in pts)+.025
            origin+=x*(dx+shift)+y*dz
            piece.update(basis=[list(origin),list(x),list(y)],depth=depth)
        self.data["pieces"].append(piece)
        self.rebuild()
        self.pending = []
        self.slot = len(self.data["pieces"])-1
        if len(self.data["pieces"])>=2:
            self.tool = "Move"
        else:
            self.slot += 1
        self.note = "Drag corners or choose Curve to bend an edge"

    def change(self,p):
        kind,i,mirror = self.drag
        dest = self.local()
        target = p["points"] if kind=="Move" else p["handles"]
        if mirror==i:
            dest[0] = 0.
        target[i] = dest
        if mirror is not None and mirror!=i:
            target[mirror] = [-dest[0],dest[1]]
        self.rebuild()

    def click(self):
        x,y = self.mouse
        if self.h-78<y<self.h-38:
            self.tool = TOOLS[int(8*x/self.w)]
            if self.tool=="Draw":
                self.slot = len(self.data["pieces"])
            self.first = None
            self.pending = []
            self.note = {"Sew":"Pick two edges   /   F flips pairing   /   X unpicks",
                         "Grab":"Drag the fabric directly in the 3D view",
                         "Move":"Drag a corner   /   M mirrors matching corners",
                         "Curve":"Drag an edge to set its Bézier handle",
                         "Draw":"Click corners   /   Enter closes the piece"}.get(
                             self.tool,"Click start and end   /   [ ] adjust fold intake")
            return
        pieces = self.data["pieces"]
        if self.tool=="Draw":
            self.slot = len(pieces)
            self.pending.append(self.local())
            return
        if not pieces:
            return
        if self.tool=="Sew":
            key = self.nearest()
            if self.first is None:
                self.first = key
            elif key!=self.first:
                if any(self.first in seam[:2] or key in seam[:2] for seam in self.data["seams"]):
                    self.note="Edge already sewn   /   Hover and press X to unpick"
                    self.first=None
                    return
                self.save()
                self.data["seams"].append([self.first,key,self.direction(key)])
                self.first = None
                self.flip = False
                self.rebuild()
            return
        if self.first is None:
            self.slot = self.nearest()[0] if self.tool=="Curve" else min(max(0,2*int((self.h-105-y)/self.row_h)+int(x>self.w/2)),len(pieces)-1)
        p = pieces[self.slot]
        if self.tool in ("Move","Curve"):
            def anchor(i):
                a = Vector(p["points"][i])
                if self.tool=="Move":
                    return a
                return a.lerp(Vector(p["points"][(i+1)%len(p["points"])]),.5)
            indices = range(len(p["points"]))
            i = min(indices,key=lambda j:(self.project(anchor(j),self.slot)-self.mouse).length) if self.tool=="Move" else self.nearest()[1]
            if i>=len(p["points"]):
                return
            a = anchor(i)
            opposite = Vector((-a.x,a.y))
            j = next((k for k in indices if (anchor(k)-opposite).length<.005),None) if self.mirror else None
            if self.tool=="Curve":
                i,j = str(i),str(j) if j is not None else None
            self.save()
            self.drag = self.tool,i,j
        elif self.tool in ("Line","Dart","Pleat"):
            if self.first is None:
                self.first = self.local()
            else:
                self.save()
                a,b = self.first,self.local()
                p["lines"].append([self.tool,a,b,self.width])
                if self.mirror and (a[0] or b[0]):
                    p["lines"].append([self.tool,[-a[0],a[1]],[-b[0],b[1]],self.width])
                self.first = None
                self.rebuild()

    def modal(self,ctx,event):
        try:
            return self.run(ctx,event)
        except ValueError as error:
            self.note = str(error)
            self.data = json.loads(self.obj["atelier_design"])
            self.drag = self.first = None
            self.slot = min(self.slot,max(0,len(self.data["pieces"])-1))
            return {'RUNNING_MODAL'}
        except Exception:
            self.cancel(ctx)
            raise

    def run(self,ctx,event):
        key = event.type
        if key=='TIMER':
            if self.play and self.sim:
                now=time.perf_counter()
                if now<self.next_tick:
                    return {'RUNNING_MODAL'}
                rate=ctx.scene.render
                dt=max(1/60,rate.fps_base/rate.fps) if self.animate else 1/60
                self.next_tick=max(self.next_tick+dt,now+dt*.5)
                self.advance(ctx)
                self.area.tag_redraw()
            return {'RUNNING_MODAL'}
        self.area.tag_redraw()
        if not hasattr(self,'w'):
            return {'RUNNING_MODAL'}
        self.mouse = Vector((event.mouse_x-self.region.x,event.mouse_y-self.region.y))
        if key=='LEFTMOUSE' and event.value=='RELEASE':
            self.drag = self.grab = None
            self.painting = False
        if key=='MOUSEMOVE':
            if self.painting:
                self.brush()
            if self.drag:
                self.change(self.data["pieces"][self.slot])
            elif self.grab:
                i,old = self.grab
                self.grab = i,view.region_2d_to_location_3d(self.region,self.rv,self.mouse,
                                  self.obj.location+old)-self.obj.location
        if key in {'MIDDLEMOUSE','WHEELUPMOUSE','WHEELDOWNMOUSE'}:
            return {'PASS_THROUGH'}
        if event.value!='PRESS':
            return {'RUNNING_MODAL'}
        pieces = self.data["pieces"]
        if key=='ESC':
            self.cancel(ctx)
            return {'FINISHED'}
        if key=='Q' and self.sim:
            self.relax_pattern()
            return {'RUNNING_MODAL'}
        if key=='H':
            if event.shift:
                self.strain_limit={.05:.10,.10:.20,.20:.50,.50:1.,1.:.05}[self.strain_limit]
            self.show_strain=event.shift or not self.show_strain
            self.overlay_cache=None
            return {'RUNNING_MODAL'}
        numbers=("ONE","TWO","THREE","FOUR","FIVE","SIX")
        if self.control and self.control.startswith("Button ") and key in numbers:
            self.control="Button "+str(numbers.index(key)+1)
            self.obj[self.control]=float(self.obj[self.control]<.5)
            self.read_control()
            for _ in range(4): self.sim.advance()
            self.update_surface()
            self.note="1-6 toggle from hem to neck. K keys selected button"
            return {'RUNNING_MODAL'}
        if key in {"ONE","TWO"} and hasattr(self.sim,"loads"):
            j = int(key=="TWO")
            self.sim.loaded[j] = not self.sim.loaded[j]
            self.update_surface(.033)
            return {'RUNNING_MODAL'}
        if self.control and key in {"LEFT_ARROW","RIGHT_ARROW","K"}:
            if key=="K":
                self.obj.keyframe_insert(data_path='["'+self.control+'"]',frame=ctx.scene.frame_current)
                self.note=f"{self.control} keyed at frame {ctx.scene.frame_current}"
            else:
                amount=(.01 if event.shift else .1)*(1 if key=="RIGHT_ARROW" else -1)
                self.obj[self.control]=min(1.,max(0.,self.obj[self.control]+amount))
                self.read_control()
                self.sim.advance()
                self.update_surface()
            return {'RUNNING_MODAL'}
        if key=='LEFTMOUSE':
            if 0<=self.mouse.x<self.w:
                self.click()
            elif self.sim and self.tool in {"Pin","Ease","Raise","Sculpt"}:
                if self.tool!="Sculpt":self.save()
                self.invert=event.ctrl
                self.painting = True
                self.erase = event.shift
                self.brush()
            elif self.sim and self.tool=="Stamp":
                from .printing import print_at
                start = view.region_2d_to_origin_3d(self.region,self.rv,self.mouse)
                ray = view.region_2d_to_vector_3d(self.region,self.rv,self.mouse)
                print_at(self.obj,start-self.obj.location,ray,ctx.scene.stitch,
                         (len(pieces)+1)//2)
                ctx.space_data.shading.color_type = 'TEXTURE'
                self.note = "Printed to UV atlas   /   T to print again"
                self.tool = "Grab"
            elif self.sim and self.tool=="Grab":
                def distance(v):
                    pt = view.location_3d_to_region_2d(self.region,self.rv,self.obj.location+v.co)
                    return (pt-self.mouse).length if pt else 1e6
                v = min(self.obj.data.vertices,key=distance)
                src = self.sim.trim.sources[v.index] if hasattr(self.sim,"trim") else v.index
                idx = int((self.sim.weld.index==src).argmax()) if self.sim.weld else src
                self.grab = idx,v.co.copy()
                self.play = True
        elif key=='N' and not self.data.get('cut'):
            self.pending=[[-.18,-.22],[.18,-.22],[.18,.22],[-.18,.22]]
            self.mirror=False
            self.first=self.drag=None
            self.finish_piece(plane=True)
            self.slot=len(pieces)-1
            if len(pieces)>1 and 'plane_extent' not in self.data:
                self.rv.view_distance=max(self.rv.view_distance,1.5*len(pieces))
                self.center()
            self.tool='Move'
            self.note="New plane   /   Choose Sew and pick two edges"
        elif key=="S" and self.sim:
            self.tool="Sculpt"
            self.first=None
            self.note="Sculpt   /   Ctrl indent   Shift erase   [ ] radius"
        elif key in {"P","C","B"} and self.sim:
            self.tool = {"P":"Pin","C":"Ease","B":"Raise"}[key]
            self.first = None
            self.note = self.tool+" brush   /   Shift erases   /   [ ] radius"
        elif key in {"MINUS","EQUAL","NUMPAD_PLUS","NUMPAD_MINUS"}:
            self.zoom = min(4,max(.025,self.zoom*(.8 if "MINUS" in key else 1.25)))
        elif key=="L" and self.sim and self.data.get("cut"):
            self.fit_block()
        elif key=="T" and self.sim:
            self.tool = "Stamp"
            self.first = None
            self.note = "Click the garment to stamp   /   select another tool to cancel"
        elif key=="J" and self.sim:
            self.join_seams()
        elif key=="PERIOD" and self.sim:
            self.play = False
            self.advance(ctx)
        elif key=="A" and self.sim:
            if not self.animate and self.sim.links and not self.sim.weld:
                self.join_seams()
            self.animate = not self.animate
            self.play = True
            self.note = "Timeline running" if self.animate else "Timeline paused"
        elif key in {"V","UP_ARROW","DOWN_ARROW","LEFT_ARROW","RIGHT_ARROW"} and self.slot<len(pieces):
            self.save()
            p = pieces[self.slot]
            if key=="V":
                if 'basis' in p:
                    origin,x,y=map(Vector,p['basis'])
                    p['basis']=[list(origin),list(x.cross(y)),list(y)]
                else:
                    p["side_plane"] = not p.get("side_plane",False)
            else:
                off = p.setdefault("offset",[0.,0.])
                off[int(key in {"UP_ARROW","DOWN_ARROW"})] += (.1 if event.shift else .01)*(1 if key in {"RIGHT_ARROW","UP_ARROW"} else -1)
            self.rebuild()
        elif key=='M':
            self.mirror = not self.mirror
        elif key=='F':
            self.flip = not self.flip
        elif key=='X' and self.tool=="Sew" and pieces:
            self.save()
            edge = self.nearest()
            self.data["seams"] = [s for s in self.data["seams"] if edge not in s[:2]]
            self.first = None
            self.rebuild()
        elif key=='BACK_SPACE' and self.pending:
            self.pending.pop()
        elif key in {'RET','NUMPAD_ENTER'} and self.pending:
            self.finish_piece()
        elif (key=='U' or (key=='Z' and event.ctrl)) and self.history:
            self.data = json.loads(self.history.pop())
            self.first = self.drag = self.grab = None
            self.pending = []
            self.slot = max(0,len(self.data["pieces"])-1)
            self.rebuild()
        elif key=='SPACE' and self.sim:
            self.play = not self.play
            self.stepping = False
        elif key=='R':
            self.rebuild()
        elif key in {'LEFT_BRACKET','RIGHT_BRACKET'}:
            if self.tool in {"Pin","Ease","Raise","Sculpt"}:
                self.radius = max(.01,self.radius+(.01 if key=="RIGHT_BRACKET" else -.01))
                self.note = f"{self.tool} radius {self.radius*100:.1f} cm"
                return {'RUNNING_MODAL'}
            self.width = max(.005,self.width+(.005 if key=='RIGHT_BRACKET' else -.005))
            self.note = f"Intake {self.width*200:.1f} cm"
        elif key in {'G','W','E','D'} and self.slot<len(pieces):
            self.save()
            p = pieces[self.slot]
            field,step,low,high = dict(G=('angle',5,-180,180),W=('warp',.05,.05,1),
                                       E=('weft',.05,.05,1),D=('depth',.01,.01,1))[key]
            if field=='depth' and 'basis' in p:low=-1.
            p[field] = min(high,max(low,p[field]+(-step if event.shift else step)))
            self.rebuild()
        return {'RUNNING_MODAL'}

    def cancel(self,ctx):
        if self.handle is None:
            return
        bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW')
        bpy.types.SpaceView3D.draw_handler_remove(self.strain_handle,'WINDOW')
        self.handle = None
        self.overlay_cache=None
        ctx.window_manager.event_timer_remove(self.timer)
        self.restore()

    def restore(self):
        sp = self.area.spaces.active
        (sp.show_region_ui,sp.show_region_toolbar,sp.overlay.show_overlays,
         self.rv.view_location,self.rv.view_rotation,self.rv.view_distance,
         self.rv.view_perspective,sp.shading.color_type) = self.saved
        self.area.tag_redraw()




class STITCH_OT_sculpt_copy(bpy.types.Operator):
    bl_idname="stitch.sculpt_copy"
    bl_label="Sculpt garment copy"
    bl_description="Freeze the evaluated mesh in Sculpt Mode and hide the editable source in this view layer"
    bl_options={'REGISTER','UNDO'}

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT' and ctx.object is not None and ctx.object.type=='MESH'

    def execute(self,ctx):
        source=ctx.object
        evaluated=source.evaluated_get(ctx.evaluated_depsgraph_get())
        mesh=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,
                                             depsgraph=ctx.evaluated_depsgraph_get())
        if not mesh.polygons:
            bpy.data.meshes.remove(mesh)
            self.report({'ERROR'},"Select a garment with faces")
            return {'CANCELLED'}
        # Preserve authored face sets. Otherwise isolate the collar, braid,
        # sash and cloth by their material slots for Blender's mask tools.
        if len(mesh.materials)>1 and ".sculpt_face_set" not in mesh.attributes:
            import numpy as np
            groups=np.empty(len(mesh.polygons),dtype=np.int32)
            mesh.polygons.foreach_get("material_index",groups)
            mesh.attributes.new(".sculpt_face_set","INT","FACE").data.foreach_set("value",groups+1)
        obj=bpy.data.objects.new(source.name+" | Sculpt",mesh)
        ctx.collection.objects.link(obj)
        obj.matrix_world=evaluated.matrix_world
        obj["atelier_sculpt_source"]=source.name
        for o in ctx.selected_objects:o.select_set(False)
        source.hide_set(True)
        obj.select_set(True)
        ctx.view_layer.objects.active=obj
        bpy.ops.object.mode_set(mode='SCULPT')
        return {'FINISHED'}
