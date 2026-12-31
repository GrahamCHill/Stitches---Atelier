# SPDX-License-Identifier: GPL-3.0-or-later
extends Node3D

const Pouch = preload("res://pouch.gd")
const CUTS = ["HOODIE","JACKET","CARGO","DRESS"]
const HEIGHTS = [1.81,1.68,1.87,1.60]
const COLORS = ["218785","b45128","86935b","be425e"]
var actors = []
var challenge = false
var stress = false
var finishes = []
var cut = 0
var frame = 0
var elapsed = 0.
var paused = false
var dump = ""
var hardware = ShaderMaterial.new()
var texture = StandardMaterial3D.new()
var test = false

func read_array(stream: StreamPeerBuffer):
    return stream.get_data(stream.get_u32())[1]

func load_actor(index):
    var file = FileAccess.open("res://block%d.dat"%index, FileAccess.READ)
    var size = file.get_32()
    var stream = StreamPeerBuffer.new()
    stream.data_array = file.get_buffer(file.get_length()-4).decompress(size,FileAccess.COMPRESSION_DEFLATE)
    var actor = {"tracks":[], "views":[], "pockets":[Pouch.new(),Pouch.new()], "props":[]}
    actor.driver = preload("res://block_rig.gd").new(self,read_array(stream).to_vector3_array(),HEIGHTS[index])
    var trim_file = FileAccess.open('res://trim%d.dat'%index,FileAccess.READ)
    actor.external = false
    for i in 5:
        var faces = read_array(stream).to_int32_array()
        var points = read_array(stream).to_vector3_array()
        actor.tracks.append({"faces":faces,"points":points,"count":points.size(),"colors":[]})
        var track = actor.tracks[i]
        track.contact_native = preload("res://fabric_contact.gd").accelerated()
        actor.driver.prepare(track,i==4)
        if i==0:
            track.reverse = faces.duplicate()
            track.reverse.reverse()
            continue
        if i==4:
            actor.belt = read_array(stream).to_int32_array()
            actor.targets = read_array(stream).to_int32_array()
            actor.weights = read_array(stream).to_float32_array()
        track.remap = read_array(stream).to_int32_array()
        track.uv = read_array(stream).to_vector2_array()
        track.reverse = read_array(stream).to_int32_array()
        track.trim = read_array(stream).to_int32_array()[0]
        track.tails = preload('res://game_trim.gd').new(trim_file)
        track.contact = preload("res://fabric_contact.gd").new(track.count,track.faces,track.trim if i==2 else -1)
        track.solver = preload("res://block_cloth.gd").new(track,i-1,HEIGHTS[index])
        for j in track.remap.size():
            if track.remap[j]>=track.trim: track.uv[j] = Vector2(.001,.001)
    actor.button_weights = read_array(stream).to_float32_array()
    actor.button_goals = PackedFloat32Array([0.,0.,0.,0.,0.,0.])
    actor.openings = actor.button_goals.duplicate()
    for side in 3:
        var pivot = Node3D.new()
        pivot.position = Vector3(-3.43+4.11*(index%2)+1.36*side,2.05*(1-index/2)+.043,0)
        pivot.rotation.y = [0,PI*.5,PI][side]
        add_child(pivot)
        var pair = []
        for j in 3:
            var model = MeshInstance3D.new()
            model.material_override = hardware if j==2 else texture
            pivot.add_child(model)
            pair.append(model)
        actor.views.append(pair)
        var props = []
        for j in 2:
            var prop = MeshInstance3D.new()
            var sphere = SphereMesh.new()
            sphere.radius = .006*HEIGHTS[index]/1.81
            sphere.height = sphere.radius*2
            prop.mesh = sphere
            pivot.add_child(prop)
            props.append(prop)
            if side == 0:
                actor.pockets[j].insert(prop,[.2,.75][j],.006)
        actor.props.append(props)
    actors.append(actor)

func bind_animation(index: int, skeleton: Skeleton3D, mapping: Dictionary = {}) -> bool:
    finish_dress(actors.size())
    if index<0 or index>=actors.size() or not actors[index].driver.bind(skeleton,mapping):
        return false
    actors[index].external = true
    for t in actors[index].tracks.slice(1): t.solver.reset()
    return true

func surface(track: Dictionary,x: PackedVector3Array,index: int,body: bool):
    var arrays = []
    arrays.resize(Mesh.ARRAY_MAX)
    var normals = PackedVector3Array()
    normals.resize(x.size())
    var f: PackedInt32Array = track.faces
    if track.contact_native:
        normals = preload("res://fabric_contact.gd").normals(x,f)
    else:
        for i in range(0,f.size(),3):
            var a: int = f[i]
            var b: int = f[i+1]
            var c: int = f[i+2]
            var n: Vector3 = (x[b]-x[a]).cross(x[c]-x[a])
            normals[a] += n
            normals[b] += n
            normals[c] += n
        for i in normals.size():
            normals[i] = normals[i].normalized()
    if track.colors.is_empty() or (body and track.get("cut",-1)!=cut):
        var colors = PackedColorArray()
        var cloth = Color(COLORS[cut])
        var skin = Color(["bc886a","925638","d8a281","dfa788"][index])
        for j in (x.size() if body else track.remap.size()):
            var i = j if body else track.remap[j]
            var p = track.points[i]/HEIGHTS[index]
            var color = Color.WHITE
            if body:
                var covered = p.y>.056 and p.y<.566 and absf(p.x)<.17
                if cut==2: covered = p.y>.49 and p.y<.848 and absf(p.x)<.25
                if cut==3: covered = p.y>.46 and p.y<.565 and absf(p.x)<.125
                color = Color("253341") if covered else skin
            elif cut==2 and i>=track.trim:
                var k = (i-track.trim)%169
                color = cloth.darkened(.45 if k>=143 or k%13 in [0,12] else .17)
            elif cut==1 and i>=track.trim:
                color = Color("ffc973")
            colors.append(color)
        track.colors = colors
        track.cut = cut
    arrays[Mesh.ARRAY_COLOR] = track.colors
    if body:
        arrays[Mesh.ARRAY_VERTEX] = x
        arrays[Mesh.ARRAY_NORMAL] = normals
    else:
        var verts = PackedVector3Array()
        var smooth = PackedVector3Array()
        if track.contact_native:
            var n=track.remap.size()
            var buf=PackedInt32Array([x.size(),-5,n,0,0,0,0,0]).to_byte_array()
            buf.append_array(x.to_byte_array())
            buf.append_array(normals.to_byte_array())
            buf.append_array(track.remap.to_byte_array())
            var offset=buf.size()
            buf.resize(offset+24*n)
            var data=ClassDB.class_call_static("AtelierKernel","compute",buf)
            verts=data.slice(offset,offset+12*n).to_vector3_array()
            smooth=data.slice(offset+12*n).to_vector3_array()
        else:
            for id in track.remap:
                verts.append(x[id])
                smooth.append(normals[id])
        arrays[Mesh.ARRAY_VERTEX] = verts
        arrays[Mesh.ARRAY_NORMAL] = smooth
        arrays[Mesh.ARRAY_TEX_UV] = track.uv
        if not track.has("detail"):
            var detail := PackedVector2Array()
            for id in track.remap:
                var k = (id-track.trim)%169
                detail.append(Vector2(1.+(k%13)/12.,1.+(k/13)/12.) if id>=track.trim and cut==2 else Vector2.ZERO)
            track.detail = detail
        arrays[Mesh.ARRAY_TEX_UV2] = track.detail
    arrays[Mesh.ARRAY_INDEX] = track.reverse
    var mesh = ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return mesh

func set_button(index: int, button: int, fastened: bool):
    if index<0 or index>=actors.size() or button<0 or button>=6: return false
    actors[index].button_goals[button] = 0. if fastened else 1.
    return true

func jacket_target(actor: Dictionary, track: Dictionary, height: float):
    var openings: PackedFloat32Array = actor.openings
    for j in 6:
        openings[j] = move_toward(openings[j],actor.button_goals[j],.20)
    if actor.has("last_open") and actor.last_open==openings:
        var cached=track.duplicate()
        cached.points=actor.seated
        cached.dynamic_rest=true
        return actor.driver.skin(cached)
    var weights: PackedFloat32Array = actor.button_weights
    var rest: PackedVector3Array = track.points
    var x = rest.duplicate()
    for i in x.size():
        var release := 0.
        for j in 6:
            release += weights[i*6+j]*openings[j]
        x[i].x += release*.036*height/1.81
    # Seat each rim against the outermost layer under its footprint. A
    # released button drops onto the underlap as the top flap clears it.
    var faces: PackedInt32Array = track.faces
    var stride: int = (x.size()-track.trim)/6
    for j in 6:
        var start: int = track.trim+j*stride
        var center: Vector3 = x[start+stride-2]
        var lift := -INF
        for f in range(0,faces.size(),3):
            var a = x[faces[f]]
            if faces[f]>=track.trim: break
            if a.z<0 or absf(a.y-center.y)>.075 or absf(a.x-center.x)>.09: continue
            var ab = x[faces[f+1]]-a
            var ac = x[faces[f+2]]-a
            var det = ab.x*ac.y-ab.y*ac.x
            if absf(det)<.0000001: continue
            for q in range(0,21,2):
                var p = (x[start+q] if q<20 else center)-a
                var u = (p.x*ac.y-p.y*ac.x)/det
                var v = (ab.x*p.y-ab.y*p.x)/det
                if u>=0 and v>=0 and u+v<=1:
                    lift = maxf(lift,u*ab.z+v*ac.z-p.z)
        if is_finite(lift):
            for k in range(start,start+stride):
                x[k].z += lift+.0012*height/1.81
    actor.last_open = openings.duplicate()
    actor.seated = x
    var working = track.duplicate()
    working.points = x
    working.dynamic_rest=true
    return actor.driver.skin(working)

# The workers only read the sampled matrices and build new mesh resources.
# Present the completed resources on the main thread before sampling again.
var pending_job=-1
func begin_dress(count):
    for i in count:sample_pose(i)
    pending_job=WorkerThreadPool.add_group_task(compute_actor,count,count,true)

func finish_dress(count):
    if pending_job<0:return
    WorkerThreadPool.wait_for_group_task_completion(pending_job)
    pending_job=-1
    for i in count:present_actor(i)

func _exit_tree():
    if pending_job>=0:
        WorkerThreadPool.wait_for_group_task_completion(pending_job)
        pending_job=-1

func update_all(count=4):
    for i in count: sample_pose(i)
    if count>1 and actors[0].tracks[0].contact_native:
        var job = WorkerThreadPool.add_group_task(compute_actor,count,count,true)
        WorkerThreadPool.wait_for_group_task_completion(job)
    else:
        for i in count: compute_actor(i)
    for i in count: present_actor(i)

var dress_hz := 20
var physics_only := false

func seconds_per_pose():
    return 1.0/dress_hz if cut==3 else .05

func pose_count(short_motion):
    return 1+roundi((31 if short_motion else 96)/20.0/seconds_per_pose())

func sample_pose(index):
    var actor = actors[index]
    var track = actor.tracks[cut+1]
    if challenge:
        preload("res://test_block_motion.gd").pose(actor.driver.rig,frame*20.0*seconds_per_pose(),stress)
    elif not actor.external:
        actor.driver.animate(frame*seconds_per_pose())
    actor.driver.sample()

func compute_actor(index):
    var actor = actors[index]
    var track = actor.tracks[cut+1]
    var body: PackedVector3Array = actor.driver.skin(actor.tracks[0],not actor.external)
    var x: PackedVector3Array = jacket_target(actor,track,HEIGHTS[index]) if cut==1 else actor.driver.skin(track)
    if not actor.external:
        var floor_y: float=actor.tracks[0].get("floor_y",INF)
        if floor_y==INF:
            for point: Vector3 in body:
                floor_y=minf(floor_y,point.y)
        var lift = Transform3D(Basis.IDENTITY,Vector3.DOWN*floor_y)
        body = lift*body
        x = lift*x
    if frame==0 and not actor.external: track.solver.reset()
    if cut!=3: x = track.solver.step(x,.05)
    var centers = PackedVector3Array()
    var scale_factor = HEIGHTS[index]/1.81
    if cut == 3:
        var belt: PackedInt32Array = actor.belt
        var targets: PackedInt32Array = actor.targets
        var weights: PackedFloat32Array = actor.weights
        for j in belt.size():
            var k := belt[j]
            var delta := x[k]-body[targets[j]]
            x[k] -= delta*weights[j]*maxf(0,1-.013*scale_factor/maxf(delta.length(),.000001))
        x = track.solver.drape(x,body,actor.tracks[0].faces,track,seconds_per_pose())
    for j in 2:
        var pocket = actor.pockets[j]
        if cut == 2:
            centers.append(pocket.solve(x,x.size()-676+j*338,scale_factor,.05))
    if frame==0: track.contact.previous.clear()
    if cut!=3 or not track.contact_native:
        track.contact.project(x,body,actor.tracks[0].faces,track.faces,track.solver)
    if cut==3:track.solver.last=x.duplicate()
    actor.result = [body,x,centers]
    if physics_only or test and dump!="" and DisplayServer.get_name()=="headless":return
    var skin = surface(actor.tracks[0],body,index,true)
    var fabric = surface(track,x,index,false)
    actor.models = [skin,fabric,track.tails.mesh(x,track.contact_native)]

func present_actor(index):
    if physics_only:return
    var actor = actors[index]
    var body = actor.result[0]
    var x = actor.result[1]
    var centers = actor.result[2]
    for j in 2:
        var pocket = actor.pockets[j]
        if cut==2 and pocket.item: pocket.item.position = centers[j]
        for props in actor.props:
            props[j].visible = cut==2 and pocket.item!=null
            if props[j].visible: props[j].position = pocket.item.position
    if test and dump!="":
        var body_file = FileAccess.open(dump+"/body_%d_%03d.pose"%[index,frame],FileAccess.WRITE)
        body_file.store_buffer(body.to_byte_array())
        body_file.close()
        var out = FileAccess.open(dump+"/%s_%d_%03d.bin"%[CUTS[cut],index,frame],FileAccess.WRITE)
        out.store_buffer(x.to_byte_array())
        out.store_buffer(centers.to_byte_array())
        out.close()
        if DisplayServer.get_name()=="headless": return
    for pair in actor.views:
        pair[0].mesh = actor.models[0]
        pair[1].material_override = finishes[cut]
        pair[1].mesh = actor.models[1]
        pair[2].mesh = actor.models[2]

# Count displayed frames separately from unique physics states.
func render_clock(count,steps,limit,path):
    Engine.max_fps=limit
    var records=PackedStringArray()
    frame=0
    update_all(count)
    var tick=0
    var start=Time.get_ticks_usec()
    var before=start
    frame=1
    begin_dress(count)
    while true:
        if tick+1<steps and before-start>=(tick+1)*50000:
            finish_dress(count)
            tick+=1
            if tick+1<steps:
                frame=tick+1
                begin_dress(count)
        await RenderingServer.frame_post_draw
        var now=Time.get_ticks_usec()
        records.append("%d,%.6f"%[tick,(now-before)*.001])
        before=now
        if tick==steps-1 and now-start>=steps*50000:break
    var output=FileAccess.open(path,FileAccess.WRITE)
    output.store_string("\n".join(records)+"\n")
    output.close()
    print("Render cap ",limit," frames ",records.size()," fps ",records.size()*1e6/(before-start)," physics ",steps*1e6/(before-start))

func _ready():
    hardware.shader = Shader.new()
    hardware.shader.code = """shader_type spatial;
render_mode cull_disabled;
void fragment(){
    bool brass = COLOR.r>.72 && COLOR.g>.27 && COLOR.b<.14;
    ALBEDO=COLOR.rgb;
    if (brass) {
        vec3 r=reflect(-VIEW,normalize(NORMAL));
        float box=pow(max(0.,dot(r,normalize(vec3(-.65,.52,.78)))),10.);
        float strip=pow(abs(r.x),22.);
        ALBEDO=vec3(.46,.20,.065);
        EMISSION=vec3(1.,.74,.39)*(.046+.59*box+.25*strip);
    }
    METALLIC=brass?.81:0.;
    ROUGHNESS=brass?.27:.76;
}"""
    texture.vertex_color_use_as_albedo = true
    texture.cull_mode = BaseMaterial3D.CULL_DISABLED
    texture.roughness = .91
    var fibre = Image.new()
    fibre.load_png_from_buffer(FileAccess.get_file_as_bytes("res://fibre.dat"))
    fibre.generate_mipmaps()
    var yarn = ImageTexture.create_from_image(fibre)
    for style in CUTS:
        var mat = ShaderMaterial.new()
        mat.shader = preload("res://block_fabric.gdshader")
        mat.set_shader_parameter("yarn",yarn)
        mat.set_shader_parameter("repeats",[15.,21.,18.,24.][CUTS.find(style)])
        mat.set_shader_parameter("nap",[.58,.34,.46,.28][CUTS.find(style)])
        var image = Image.new()
        image.load_png_from_buffer(FileAccess.get_file_as_bytes("res://"+style+"_block.dat"))
        image.flip_y()
        image.fill_rect(Rect2i(0,0,10,10),Color.WHITE)
        image.generate_mipmaps()
        mat.set_shader_parameter("atlas",ImageTexture.create_from_image(image))
        finishes.append(mat)
    var camera = Camera3D.new()
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.keep_aspect = Camera3D.KEEP_WIDTH
    camera.size = 8.22
    camera.position = Vector3(0,2.07,6)
    add_child(camera)
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-35,-30,0)
    light.light_energy = 1.25
    add_child(light)
    var env = Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("dae3e4")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color.WHITE
    env.ambient_light_energy = .43
    camera.environment = env
    var args = OS.get_cmdline_user_args()
    var solo = "--solo" in args and "--blocks-test" not in args
    for i in (1 if solo else 4): load_actor(i)
    if solo:
        camera.position = Vector3(-2.07,3.06,6)
        camera.size = 4.24
    if "--cut" in args and args.find("--cut")+1<args.size():
        cut=maxi(0,CUTS.find(args[args.find("--cut")+1]))
    if "--physics-hz" in args:
        if args.find("--physics-hz")+1>=args.size():
            get_tree().quit(1)
            return
        dress_hz=int(args[args.find("--physics-hz")+1])
        if dress_hz not in [20,60,120] or "--render-fps" in args:
            push_error("Choose 20, 60 or 120 Hz without --render-fps")
            get_tree().quit(1)
            return
    physics_only="--physics-only" in args and "--bench" in args
    if "--details" in args:
        # A grazing key and close shadow range reveal the raised hardware.
        light.rotation_degrees = Vector3(-39,-54,0)
        light.light_energy = 1.65
        light.shadow_enabled = true
        light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
        light.directional_shadow_max_distance = 1.6
        light.shadow_bias = .025
        light.shadow_normal_bias = .35
        env.ambient_light_energy = .28
        var rim = DirectionalLight3D.new()
        rim.rotation_degrees = Vector3(-12,96,0)
        rim.light_energy = .68
        add_child(rim)
    if "--bench" in args:
        test = true
        var count = 1 if "--solo" in args else 4
        var timed = "--timings" in args
        if "--stress" in args:
            stress=true
            challenge=true
            for i in count:
                for pair in actors[i].views:
                    pair[0].get_parent().scale=Vector3.ONE*.86
                var source=actors[i].driver.rig.duplicate()
                add_child(source)
                if not bind_animation(i,source):
                    get_tree().quit(1)
                    return
        for c in 4:
            if "--cut" in args and CUTS[c]!=args[args.find("--cut")+1]:continue
            cut = c
            var times = []
            var steps=pose_count(stress)
            frame=0
            if timed:
                update_all(count)
                await RenderingServer.frame_post_draw
                for i in count:actors[i].tracks[c+1].solver.reset()
            if c==3 and timed and "--render-fps" in args:
                await render_clock(count,steps,int(args[args.find("--render-fps")+1]),args[args.find("--timings")+1])
                continue
            var start=Time.get_ticks_usec()
            var pipeline = c==3 and count>1
            if pipeline:begin_dress(count)
            for f in steps:
                if pipeline:
                    finish_dress(count)
                    if f+1<steps:
                        frame=f+1
                        begin_dress(count)
                else:
                    frame=f
                    update_all(count)
                if not physics_only:await RenderingServer.frame_post_draw
                var now=Time.get_ticks_usec()
                if timed or f>1:times.append((now-start)*.001)
                start=now
            if timed:
                var log_file=FileAccess.open(args[args.find("--timings")+1],FileAccess.WRITE)
                for ms in times:log_file.store_line(str(ms))
                log_file.close()
            times.sort()
            print("Benchmark ",count," ",CUTS[c]," mean ms ",times.reduce(func(a,b):return a+b)/times.size()," p95 ",times[ceili(times.size()*.95)-1])
        get_tree().quit()
        return
    if "--blocks-test" in args:
        test = true
        dump = args[args.find("--blocks-test")+1]
        DirAccess.make_dir_recursive_absolute(dump)
        get_window().content_scale_size = Vector2i(1728,864)
        stress = "--stress" in args
        challenge = stress or "--challenge" in args
        if stress:
            for actor in actors:
                for pair in actor.views:
                    pair[0].get_parent().scale=Vector3.ONE*.86
        if challenge:
            for index in 4:
                var source = actors[index].driver.rig.duplicate()
                add_child(source)
                if not bind_animation(index,source):
                    push_error("Cannot bind external Skeleton3D")
                    get_tree().quit(1)
                    return
        for c in 4:
            if "--cut" in args and CUTS[c]!=args[args.find("--cut")+1]: continue
            cut = c
            if "--details" in args:
                camera.position = Vector3(-3.43,2.093+[1.409,1.355,.75,1.125][c],1)
                camera.size = [.41,.33,.33,.335][c]
                if c==2:
                    camera.position.x = -2.07
            for f in pose_count(challenge):
                if ("--details" in args or "--angles" in args) and f>0: break
                if "--preview" in args and f!=73: continue
                frame = f
                if c==1 and not challenge and "--details" not in args:
                    for index in 4:
                        set_button(index,5,f<14 or f>=80)
                        set_button(index,4,f<23 or f>=70)
                        set_button(index,3,f<32 or f>=60)
                update_all()
                if DisplayServer.get_name()!="headless":
                    if "--angles" in args:
                        camera.size = 1.12
                        for view in 3:
                            camera.position = Vector3(-3.43+1.36*view,2.093+[1.55,1.35,.76,1.13][c],6)
                            await RenderingServer.frame_post_draw
                            get_viewport().get_texture().get_image().save_png(dump+"/%s_%d.png"%[CUTS[c],view])
                        continue
                    await RenderingServer.frame_post_draw
                    get_viewport().get_texture().get_image().save_png(dump+"/%s_%03d.png"%[CUTS[c],f])
            for actor in actors:
                var contact = actor.tracks[c+1].contact
                print("Contacts ",CUTS[c]," ",contact.body_contacts," ",contact.self_contacts)
            print("Checked ",CUTS[c])
        get_tree().quit()

func _process(dt):
    if test or paused: return
    elapsed += dt
    var period: float=seconds_per_pose()
    if cut==3 and dress_hz>20 and actors.size()==1 and not actors[0].external:
        # A 60 Hz display can consume a 120 Hz procedural simulation. Draw
        # only the last pose due, keeping every intermediate collision solve.
        # Bound the backlog after a pause without jumping the pose index.
        elapsed=minf(elapsed,4*period)
        while elapsed>=period:
            elapsed-=period
            physics_only=elapsed>=period
            update_all(1)
            frame=(frame+1)%pose_count(false)
        physics_only=false
        return
    if elapsed >= period:
        elapsed = fmod(elapsed,period)
        if cut==3 and actors.size()>1:
            if pending_job>=0:
                finish_dress(actors.size())
                frame = (frame+1)%pose_count(false)
            begin_dress(actors.size())
        else:
            update_all(actors.size())
            frame = (frame+1)%pose_count(false)

func _input(e):
    if test or not e is InputEventKey or not e.pressed or e.echo: return
    if e.keycode == KEY_ESCAPE: get_tree().change_scene_to_file("res://main.tscn")
    if e.keycode == KEY_SPACE: paused = not paused
    if e.keycode in [KEY_1,KEY_2,KEY_3,KEY_4]:
        finish_dress(actors.size())
        cut = e.keycode-KEY_1
        frame = 0
    if cut==1 and e.keycode in [KEY_Z,KEY_X,KEY_C,KEY_V,KEY_B,KEY_N]:
        var slot = [KEY_Z,KEY_X,KEY_C,KEY_V,KEY_B,KEY_N].find(e.keycode)
        for index in actors.size():
            set_button(index,slot,actors[index].button_goals[slot]>.5)
    if e.keycode in [KEY_L,KEY_R]:
        var j = int(e.keycode==KEY_R)
        for actor in actors:
            var pocket = actor.pockets[j]
            if pocket.item: pocket.take()
            else: pocket.insert(actor.props[0][j],[.2,.75][j],.006)

