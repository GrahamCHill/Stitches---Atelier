# SPDX-License-Identifier: GPL-3.0-or-later
extends Node3D

const Pouch = preload("res://pouch.gd")
const CUTS = ["HOODIE","JACKET","CARGO","DRESS"]
const HEIGHTS = [1.81,1.68,1.87,1.60]
const COLORS = ["218785","b45128","86935b","be425e"]
var actors = []
var finishes = []
var cut = 0
var frame = 0
var elapsed = 0.
var paused = false
var dump = ""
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
    for i in 5:
        var faces = read_array(stream).to_int32_array()
        var points = read_array(stream).to_vector3_array()
        actor.tracks.append({"faces":faces,"points":points,"count":points.size()/97,"colors":[]})
        var track = actor.tracks[i]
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
        for j in track.remap.size():
            if track.remap[j]>=track.trim: track.uv[j] = Vector2(.001,.001)
    for side in 3:
        var pivot = Node3D.new()
        pivot.position = Vector3(-3.43+4.11*(index%2)+1.36*side,2.05*(1-index/2)+.043,0)
        pivot.rotation.y = [0,PI*.5,PI][side]
        add_child(pivot)
        var pair = []
        for j in 2:
            var model = MeshInstance3D.new()
            model.material_override = texture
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
    actor.hips = preload("res://hip_fit.gd").new(actor.tracks[0],actor.tracks[4],HEIGHTS[index])
    actors.append(actor)

func pose(track):
    return track.points.slice(frame*track.count,(frame+1)*track.count)

func surface(track: Dictionary,x: PackedVector3Array,index: int,body: bool):
    var arrays = []
    arrays.resize(Mesh.ARRAY_MAX)
    var normals = PackedVector3Array()
    normals.resize(x.size())
    var f: PackedInt32Array = track.faces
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
        for id in track.remap:
            verts.append(x[id])
            smooth.append(normals[id])
        arrays[Mesh.ARRAY_VERTEX] = verts
        arrays[Mesh.ARRAY_NORMAL] = smooth
        arrays[Mesh.ARRAY_TEX_UV] = track.uv
    arrays[Mesh.ARRAY_INDEX] = track.reverse
    var mesh = ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return mesh

func update_actor(index):
    var actor = actors[index]
    var track = actor.tracks[cut+1]
    var body = pose(actor.tracks[0])
    var x = pose(track)
    var centers = PackedVector3Array()
    var scale_factor = HEIGHTS[index]/1.81
    if cut == 3:
        for j in actor.belt.size():
            var k = actor.belt[j]
            var delta = x[k]-body[actor.targets[j]]
            x[k] -= delta*actor.weights[j]*maxf(0,1-.013*scale_factor/maxf(delta.length(),.000001))
        actor.hips.apply(x,body)
    for j in 2:
        var pocket = actor.pockets[j]
        if cut == 2:
            centers.append(pocket.solve(x,x.size()-676+j*338,scale_factor,.05))
        for props in actor.props:
            props[j].visible = cut==2 and pocket.item!=null
            if props[j].visible: props[j].position = pocket.item.position
    if test:
        var out = FileAccess.open(dump+"/%s_%d_%03d.bin"%[CUTS[cut],index,frame],FileAccess.WRITE)
        out.store_buffer(x.to_byte_array())
        out.store_buffer(centers.to_byte_array())
        out.close()
        if DisplayServer.get_name()=="headless": return
    var skin = surface(actor.tracks[0],body,index,true)
    var fabric = surface(track,x,index,false)
    for pair in actor.views:
        pair[0].mesh = skin
        pair[1].material_override = finishes[cut]
        pair[1].mesh = fabric

func _ready():
    texture.vertex_color_use_as_albedo = true
    texture.cull_mode = BaseMaterial3D.CULL_DISABLED
    texture.roughness = .91
    for style in CUTS:
        var mat = texture.duplicate()
        var image = Image.new()
        image.load_png_from_buffer(FileAccess.get_file_as_bytes("res://"+style+"_block.dat"))
        image.flip_y()
        image.fill_rect(Rect2i(0,0,10,10),Color.WHITE)
        image.generate_mipmaps()
        mat.albedo_texture = ImageTexture.create_from_image(image)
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
    for i in 4: load_actor(i)
    var args = OS.get_cmdline_user_args()
    if "--blocks-test" in args:
        test = true
        dump = args[args.find("--blocks-test")+1]
        DirAccess.make_dir_recursive_absolute(dump)
        get_window().content_scale_size = Vector2i(1728,864)
        for c in 4:
            if "--cut" in args and CUTS[c]!=args[args.find("--cut")+1]: continue
            cut = c
            for f in 97:
                frame = f
                for i in 4: update_actor(i)
                if DisplayServer.get_name()!="headless":
                    await RenderingServer.frame_post_draw
                    get_viewport().get_texture().get_image().save_png(dump+"/%s_%03d.png"%[CUTS[c],f])
            print("Checked ",CUTS[c])
        get_tree().quit()

func _process(dt):
    if test or paused: return
    elapsed += dt
    if elapsed >= .05:
        elapsed = fmod(elapsed,.05)
        for i in 4: update_actor(i)
        frame = (frame+1)%97

func _input(e):
    if test or not e is InputEventKey or not e.pressed or e.echo: return
    if e.keycode == KEY_ESCAPE: get_tree().change_scene_to_file("res://main.tscn")
    if e.keycode == KEY_SPACE: paused = not paused
    if e.keycode in [KEY_1,KEY_2,KEY_3,KEY_4]:
        cut = e.keycode-KEY_1
        frame = 0
    if e.keycode in [KEY_L,KEY_R]:
        var j = int(e.keycode==KEY_R)
        for actor in actors:
            var pocket = actor.pockets[j]
            if pocket.item: pocket.take()
            else: pocket.insert(actor.props[0][j],[.2,.75][j],.006)

