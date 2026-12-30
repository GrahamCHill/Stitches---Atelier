# SPDX-License-Identifier: GPL-3.0-or-later
"""Split drafting canvas and native 3D viewport."""
import json
import math
import bpy
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Vector, Quaternion
from .contact import Body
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
        ("HOODIE","Hoodie","Hood and sleeves"),
        ("JACKET","Jacket","Closed jacket with printed trim"),
        ("CARGO","Cargo trousers","Tapered trousers with load-bearing pouches"),
        ("DRESS","Dress","Short sleeves and a flared hem")])

    def invoke(self,ctx,event):
        from . import create
        self.area = ctx.area
        self.region = next(r for r in ctx.area.regions if r.type=='WINDOW')
        sp = ctx.space_data
        self.rv = sp.region_3d
        self.saved = (sp.show_region_ui,sp.show_region_toolbar,sp.overlay.show_overlays,
                      self.rv.view_location.copy(),self.rv.view_rotation.copy(),
                      self.rv.view_distance,self.rv.view_perspective,sp.shading.color_type)
        body = ctx.scene.stitch.body
        if self.block!="FREE" and (not body or body.type!="MESH"):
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
            self.obj = create(ctx,"Atelier | Live pattern",[],[],origin)
            mat = bpy.data.materials.new("Atelier | Ocean twill")
            mat.diffuse_color = (.035,.34,.32,1)
            self.obj.data.materials.append(mat)
            self.obj["atelier_design"] = json.dumps(dict(pieces=[],seams=[]))
        if self.obj.rotation_euler.to_matrix()!=Quaternion().to_matrix() or tuple(self.obj.scale)!=(1.,1.,1.) or self.obj.parent:
            self.report({'ERROR'},"Live pieces need their original orientation and scale")
            return {'CANCELLED'}
        self.data = json.loads(self.obj["atelier_design"])
        if self.block!="FREE":
            from .live_blocks import draft
            from .block_finish import PALETTE
            self.data=draft(self.block,round(high-low,5))
            self.data["atlas_size"]=int(ctx.scene.stitch.atlas_size)
            if self.block=="JACKET":
                self.data["front"]=ctx.scene.stitch.jacket_front
            self.obj.name="Atelier | "+self.block.title()
            self.obj.active_material.diffuse_color=(*PALETTE[self.block],1.)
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
        self.center()
        if self.data["pieces"]:
            try:
                self.rebuild()
                if self.data.get("cut") and self.tree:
                    from .block_finish import finish
                    self.fit_block()
                    if self.block!="FREE":
                        finish(self.obj,self.data)
                    sp.shading.color_type='TEXTURE'
                    self.zoom=.42 if self.block!='CARGO' else .60
                    self.rv.view_distance=2.9
                    self.center()
                    self.rv.view_location.z=self.obj.location.z-.205*1.81*self.step/.027
                    self.note="A animates   /   R opens the cut   /   L refits"
            except ValueError as exc:
                self.restore()
                self.report({'ERROR'},str(exc))
                return {'CANCELLED'}
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.paint,(),'WINDOW','POST_PIXEL')
        self.timer = ctx.window_manager.event_timer_add(.033,window=ctx.window)
        ctx.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def fit_block(self):
        from .live_blocks import settle
        if not self.tree:
            raise ValueError("Set an avatar before fitting")
        if self.sim.weld:
            self.rebuild()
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
        self.control=None
        panel_ids = []
        geom = build(self.data,self.step,panel_ids)
        mesh = self.obj.data
        mesh.clear_geometry()
        mesh.from_pydata(geom[0],geom[-1],geom[1])
        mesh.update()
        uv = mesh.uv_layers.new()
        for loop in mesh.loops:
            uv.data[loop.index].uv = geom[2][loop.vertex_index]
        for f in mesh.polygons:
            f.use_smooth = True
        self.sim = Cloth(geom,self.tree,self.obj.location) if geom[0] else None
        self.grab = None
        if self.sim:
            import hashlib
            signature = hashlib.sha256(self.sim.x.tobytes()).hexdigest()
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

    def join_seams(self):
        from .seam_join import Weld
        sim = self.sim
        if sim.weld:
            raise ValueError("Already joined. Reset to edit the flat pieces")
        if any((Vector(sim.x[i])-Vector(sim.x[j])).length>.08 for i,j in sim.links):
            raise ValueError("Let the seams close before joining")
        weld = Weld(len(sim.x),sim.links,sim.faces)
        STITCH_OT_studio.write_joined(self,weld)

    def write_joined(self,weld):
        sim=self.sim
        mesh = self.obj.data
        uv = [None]*len(sim.x)
        for loop in mesh.loops:
            uv[loop.vertex_index] = mesh.uv_layers.active.data[loop.index].uv.copy()
        sim.weld = weld
        weld.project(sim.x)
        weld.project(sim.old)
        mesh.clear_geometry()
        x=weld.reduce(sim.x)
        if hasattr(sim,"trim"):
            mesh.from_pydata(sim.trim.positions(x).tolist(),[],sim.trim.faces)
        else:
            mesh.from_pydata(x.tolist(),[],weld.faces)
        mesh.update()
        layer = mesh.uv_layers.new()
        for i,k in enumerate(weld.corners):
            layer.data[i].uv = uv[k]
        for f in mesh.polygons:
            f.use_smooth = True
        if hasattr(sim,"trim"):
            from .attachments import assign_trim
            assign_trim(mesh,len(weld.faces),sim.cut)
        self.note = "Joined seams   /   R returns to separate pieces"

    def update_surface(self, dt=0.):
        x = self.sim.x
        if self.sim.weld:
            x = self.sim.weld.reduce(x)
            if self.tree:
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
                self.animate = False
            else:
                ctx.scene.frame_set(ctx.scene.frame_current+1)
        self.read_control()
        if self.body and self.frame!=ctx.scene.frame_current:
            self.tree = Body(ctx,self.body)
            self.sim.follow(self.tree)
            self.frame = ctx.scene.frame_current
            self.sim.advance(self.grab)
        self.sim.advance(self.grab)
        rate = ctx.scene.render
        self.update_surface(min(.05,rate.fps_base/rate.fps) if self.animate else .033)

    def brush(self):
        from mathutils.bvhtree import BVHTree
        ray = view.region_2d_to_vector_3d(self.region,self.rv,self.mouse)
        start = view.region_2d_to_origin_3d(self.region,self.rv,self.mouse)-self.obj.location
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
        def draw(pts,c,fill=False):
            if len(pts)<2:
                return
            shader.bind()
            shader.uniform_float('color',c)
            batch_for_shader(shader,'TRI_FAN' if fill else 'LINE_STRIP',
                             {"pos":[(*v,0) for v in pts]}).draw(shader)
        def box(x,y,a,b,c):
            draw([(x,y),(x+a,y),(x+a,y+b),(x,y+b)],c,True)
        def label(x,y,text,c=WHITE,size=13):
            blf.size(0,size)
            blf.color(0,*c)
            blf.position(0,x,y,0)
            blf.draw(0,text)
        bg = (.014,.027,.041,1)
        box(0,0,w,h,bg)
        for s in range(count):
            cx,cy = self.project((0,0),s)
            for i in range(-40,41):
                y = cy+i*.05*self.scale
                if abs(y-cy)<self.row_h*.46:
                    box(cx-w*.225,y,w*.45,1,(.04,.065,.085,1))
                if abs(i*.05*self.scale)<w*.225:
                    box(cx+i*.05*self.scale,cy-self.row_h*.46,1,self.row_h*.92,(.07,.1,.12,1) if not i else (.04,.065,.085,1))
            title = "NEW" if s>=len(self.data["pieces"]) else ("SIDE" if self.data["pieces"][s].get("side_plane") else "FLAT")
            label(cx-32,cy+self.row_h*.43,f"{s+1:02}   {title}",COLORS[0] if self.slot==s else MUTED)
        label(14,105,"P Pin    C Ease    B Raise    T Stamp    J Join    A Animate    V Side    +/- Zoom",MUTED,12)
        box(0,h-78,w,78,bg)
        label(16,h-29,"ATELIER    /    PATTERN",WHITE,16)
        label(w-171,h-28,"M   Mirror "+("ON" if self.mirror else "off")+"    •    5 cm",COLORS[0])
        for i,t in enumerate(TOOLS):
            if t==self.tool:
                box(i*w/8,h-72,w/8,30,(.025,.28,.25,1))
            label(i*w/8+5,h-62,t,size=12)
        if self.sim and self.tool in {"Pin","Ease","Raise"}:
            field = {"Pin":self.sim.pin,"Ease":self.sim.clearance,"Raise":self.sim.relief}[self.tool]
            for i,value in enumerate(field):
                if value>0:
                    q = view.location_3d_to_region_2d(self.region,self.rv,self.obj.location+Vector(self.sim.x[i]))
                    if q and q.x>w:
                        box(q.x-2,q.y-2,4,4,COLORS[1])
            if self.mouse.x>w:
                radius = self.radius*self.region.width/self.rv.view_distance/2
                draw([self.mouse+Vector((math.cos(t*math.pi/20),math.sin(t*math.pi/20)))*radius for t in range(41)],WHITE)
        def stroke(key):
            s,i = key
            return [self.project(v,s) for v in curve(self.data["pieces"][s],i)]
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
                right.reverse()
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
        box(w+14,h-48,188,33,bg)
        if self.control:
            box(w+14,h-94,310,38,bg)
            label(w+23,h-81,f"{self.control}   {self.obj[self.control]:.0%}    ← / →     K key",WHITE)
        label(w+25,h-37,"3D    /    "+("LIVE CLOTH" if self.play or self.animate or getattr(self,"stepping",False) else "ARRANGEMENT"),COLORS[0])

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
        return ((a-b).dot(c-d)<0)!=self.flip

    def finish_piece(self):
        pts = self.pending[:]
        if self.mirror:
            pts += [[-x,y] for x,y in reversed(pts) if abs(x)>.002]
        if len(pts)<3:
            raise ValueError("Draw at least three corners")
        self.save()
        self.data["pieces"].append(dict(points=pts,handles={},lines=[],depth=.19,
                                       angle=0,warp=.96,weft=.72))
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
        self.area.tag_redraw()
        key = event.type
        if key=='TIMER':
            if self.play and self.sim:
                self.advance(ctx)
            return {'RUNNING_MODAL'}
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
            elif self.sim and self.tool in {"Pin","Ease","Raise"}:
                self.save()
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
        elif key in {"P","C","B"} and self.sim:
            self.tool = {"P":"Pin","C":"Ease","B":"Raise"}[key]
            self.first = None
            self.note = self.tool+" brush   /   Shift erases   /   [ ] radius"
        elif key in {"MINUS","EQUAL","NUMPAD_PLUS","NUMPAD_MINUS"}:
            self.zoom = min(4,max(.15,self.zoom*(.8 if "MINUS" in key else 1.25)))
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
            if self.tool in {"Pin","Ease","Raise"}:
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
            p[field] = min(high,max(low,p[field]+(-step if event.shift else step)))
            self.rebuild()
        return {'RUNNING_MODAL'}

    def cancel(self,ctx):
        if self.handle is None:
            return
        bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW')
        self.handle = None
        ctx.window_manager.event_timer_remove(self.timer)
        self.restore()

    def restore(self):
        sp = self.area.spaces.active
        (sp.show_region_ui,sp.show_region_toolbar,sp.overlay.show_overlays,
         self.rv.view_location,self.rv.view_rotation,self.rv.view_distance,
         self.rv.view_perspective,sp.shading.color_type) = self.saved
        self.area.tag_redraw()


