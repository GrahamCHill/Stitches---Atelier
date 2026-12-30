extends Node
@onready var root=get_tree().root
var playing=false
# Single rest pose with a fixed-step constraint solver.
const OUTFITS=["HOODIE","JACKET","CARGO","GOWN"]
var models=[]
var items=[]
var angles=[0.0,PI/2,PI]
var capture=false
var output="res://../frames/live41/"
var cam
var viewport
var held=false
var studio=ShaderMaterial.new()
var ground
var shoes=false
var stride=false
var tracks=[]
var step_index=0
var gait_time=0.

func quit(code=0):
    get_tree().quit(code)

func _ready():
    call_deferred("start")

func setup():
    viewport=root
    if "--gallery" in OS.get_cmdline_user_args():
        root.content_scale_size=Vector2i(1280,720)
        output="res://../frames/gallery/"
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("495463")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("e6edf5")
    env.ambient_light_energy=0.22
    env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    var world=WorldEnvironment.new()
    world.environment=env
    add_child(world)
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=2.99
    cam.position=Vector3(0,2.55,8)
    add_child(cam)
    cam.look_at(Vector3(0,1.03,0))
    cam.current=true
    ground=MeshInstance3D.new()
    var floor_mesh=PlaneMesh.new()
    floor_mesh.size=Vector2(100,100)
    studio.shader=preload("res://studio.gdshader")
    floor_mesh.material=studio
    ground.mesh=floor_mesh
    ground.position.y=-.04
    add_child(ground)
    for i in range(3):
        var light=DirectionalLight3D.new()
        light.rotation_degrees=[Vector3(-42,-42,0),Vector3(-22,145,0),Vector3(-25,40,0)][i]
        light.light_energy=[.59,.63,.12][i]
        light.light_color=[Color("fff2de"),Color("e2efff"),Color("e1edff")][i]
        light.shadow_enabled=i==0
        light.shadow_bias=.32
        light.shadow_normal_bias=1.45
        light.directional_shadow_max_distance=13
        light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
        add_child(light)

var solvers=[]
var materials=[]
var shader=preload("res://fabric.gdshader")
var angle=0
var clock=0.0

func block(file):
    return file.get_buffer(file.get_32())

# The exported mesh names identify the sample outfits. Other surfaces keep their imported tint.
const SWATCHES={
    "TEE":["bfad91"], "CARGO":["667059","343f36","545d4c"],
    "HOODIE":["23746d","124c49"], "JACKET":["bd582f","703725"],
    "GOWN":["913652","502337"],
    "GOWN_1_Bound_neckline_and_welts":["d9ad78","682039"],
    "JACKET_1_Bound_neckline_and_welts":["552d22","e2985b"],
    "HOODIE_2_Pocket_construction":["216962","71a69a"],
    "CARGO_1_Pocket_construction":["525c4c","91937a","ba9153","353f35"],
    "JACKET_2_Pocket_construction":["984327","e2a068","ba9153","632f21"]
}

func finish(mat,part:String,k:int,color):
    var tint=Color(color[0],color[1],color[2]).linear_to_srgb()
    var cloth=true
    var metal=false
    if part.ends_with("_Model"):
        tint=Color(["928c82","242932","453d35","15181c"][k])
        cloth=k==1
    elif "_Shoe" in part:
        var style=OUTFITS.find(part.get_slice("_",0))
        if style>=0:
            tint=Color(["d4ccb7","75422c","73785d","61323a"][style])
            mat.set_shader_parameter("quarter",Color(["234d45","362922","30352e","302127"][style]))
            mat.set_shader_parameter("shoe",true)
        cloth=false
    elif part in SWATCHES and k<SWATCHES[part].size():
        tint=Color(SWATCHES[part][k])
    if ("Pocket" in part and k==2) or ("cords" in part and k==0) or "Zip" in part:
        metal=true
        cloth=false
    mat.set_shader_parameter("tint",tint)
    mat.set_shader_parameter("textile",cloth)
    mat.set_shader_parameter("hardware",metal)
    mat.set_shader_parameter("ribbed",k==1 and part in OUTFITS)

func load_outfits():
    for i in 4:
        var file=FileAccess.open("res://"+OUTFITS[i]+".dat",FileAccess.READ)
        var solver=preload("res://solver.gd").new()
        solver.setup(block(file).to_float32_array(),block(file).to_int32_array())
        solvers.append(solver)
        var pivot=Node3D.new()
        pivot.position.x=(i-1.5)*(1.4 if stride else 1.21)
        add_child(pivot)
        models.append(pivot)
        for j in file.get_32():
            var node=MeshInstance3D.new()
            node.name=block(file).get_string_from_utf8()
            var m=ArrayMesh.new()
            var a=[]
            a.resize(Mesh.ARRAY_MAX)
            a[Mesh.ARRAY_VERTEX]=block(file).to_vector3_array()
            a[Mesh.ARRAY_NORMAL]=block(file).to_vector3_array()
            a[Mesh.ARRAY_CUSTOM0]=block(file).to_float32_array()
            a[Mesh.ARRAY_CUSTOM1]=block(file).to_float32_array()
            for k in file.get_32():
                var color=block(file).to_float32_array()
                a[Mesh.ARRAY_INDEX]=block(file).to_int32_array()
                var flags=(Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)|(Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
                m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},flags)
                var mat=ShaderMaterial.new()
                mat.shader=shader
                mat.set_shader_parameter("motion",solver.tex)
                finish(mat,String(node.name),k,color)
                m.surface_set_material(k,mat)
                materials.append(mat)
            node.mesh=m
            node.extra_cull_margin=2
            pivot.add_child(node)
            items.append(node)
        file.close()
        if stride:
            for side in 2:
                var inner=pivot.get_node(OUTFITS[i]+"_Shoe"+str(side)).duplicate()
                inner.name=OUTFITS[i]+"_Sock"+str(side)
                inner.mesh=inner.mesh.duplicate()
                for slot in inner.mesh.get_surface_count():
                    var knit=inner.mesh.surface_get_material(slot).duplicate()
                    knit.set_shader_parameter("motion",solver.tex)
                    knit.set_shader_parameter("shoe",false)
                    knit.set_shader_parameter("sock",true)
                    knit.set_shader_parameter("tint",Color("ede1c8"))
                    inner.mesh.surface_set_material(slot,knit)
                pivot.add_child(inner)
            var track=preload("res://stride.gd").new()
            track.setup(OUTFITS[i],pivot,solver)
            tracks.append(track)

func pose(time):
    var t=fmod(time,6.)
    var air=clampf((t-.45)/.64,0.,1.)
    var jump=1.65*air*(1.-air)
    var bend=.67*exp(-pow((t-.30)/.14,2))+.74*exp(-pow((t-1.2)/.18,2))
    bend+=smoothstep(2.,2.78,t)*(1.-smoothstep(3.04,3.93,t))
    var turn=smoothstep(4.,6.,t)
    return Vector4(jump,bend,TAU*turn,.51*sin(TAU*turn))

func tick(action):
    studio.set_shader_parameter("lift",action.x)
    for mat in materials:mat.set_shader_parameter("action",action)
    for solver in solvers:
        var goals=solver.rest.duplicate()
        var normals=solver.normal.duplicate()
        for j in goals.size():
            var p=goals[j]
            var h=p.y
            var knee=smoothstep(.08,.49,h)*(1.-smoothstep(.49,.98,h))
            var hip=smoothstep(.09,1.,h)
            var upper=smoothstep(.72,1.24,h)
            p.z+=action.y*(.165*knee-.10*hip)
            p.y-=action.y*.245*hip
            var center=Vector3(0,.94-.245*action.y,-.1*action.y)
            var lean=action.y*.32*upper
            var turn=-action.z-action.w*upper
            p=(center+(p-center).rotated(Vector3.RIGHT,lean)).rotated(Vector3.UP,turn)
            p.y+=action.x
            goals[j]=p
            normals[j]=normals[j].rotated(Vector3.RIGHT,lean).rotated(Vector3.UP,turn)
        solver.advance(goals,normals,1./60.)

func view(i):
    angle=i
    cam.size=3.18 if stride else 2.72
    for model in models:model.rotation.y=angles[i]

func start():
    setup()
    var args=OS.get_cmdline_user_args()
    stride=get_tree().get_meta("stride","--stride" in args)
    shoes=get_tree().get_meta("shoes","--shoes" in args or "--verify-shoes" in args)
    if shoes:
        if "--capture" in args:root.content_scale_size=Vector2i(3840,2160)
        var gallery=preload("res://footwear.gd").new()
        add_child(gallery)
        gallery.start(self)
        return
    load_outfits()
    print("Device ",RenderingServer.get_video_adapter_name()," meshes ",items.size())
    view(0)
    if stride:
        await locomotion(args)
        return
    if "--verify" in OS.get_cmdline_user_args():
        verify_motion()
        return
    capture="--capture" in OS.get_cmdline_user_args()
    if not capture:
        var hint=Label.new()
        hint.text="G   Walk and run      Tab   Footwear studio"
        hint.position=Vector2(18,15)
        add_child(hint)
        playing=true
        return
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output))
    var results=[]
    for i in 3:
        view(i)
        for solver in solvers:solver.reset(solver.rest)
        for frame in 120:
            if frame%40==0:
                for solver in solvers:solver.peak=0.;solver.contacts=0
            for step in 3:tick(pose((frame*3+step)/60.))
            var gallery="--gallery" in OS.get_cmdline_user_args()
            if not gallery or "--all-views" in OS.get_cmdline_user_args() or i==0 or frame==[0,15,58][i]:
                await RenderingServer.frame_post_draw
                var pic=root.get_texture().get_image()
                var path=output+"view%d_%03d"%[i,frame]
                var error=pic.save_jpg(path+".jpg",.97) if gallery else pic.save_png(path+".png")
                if error!=OK:
                    quit(2)
                    return
            if frame%40==39:
                for j in 4:
                    var solver=solvers[j]
                    results.append([i,OUTFITS[j],frame/40,solver.peak,solver.contacts])
                    assert(solver.peak>.0001 and is_finite(solver.peak))
                print(results[-1])
    var report=FileAccess.open("res://results.json",FileAccess.WRITE)
    report.store_string(JSON.stringify(results))
    report.close()
    quit()

func verify_motion():
    if solvers.size()!=4 or items.is_empty():
        quit(1)
        return
    var trace
    if "--trace" in OS.get_cmdline_user_args():
        DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output))
        trace=FileAccess.open(output+"motion.bin",FileAccess.WRITE)
        if not trace:
            quit(1)
            return
    for action in 3:
        view(action)
        for solver in solvers:
            solver.peak=0.
        for step in 120:
            var state=pose((action*120+step)/60.)
            tick(state)
            if trace:
                trace.store_buffer(PackedFloat32Array([state.x,state.y,state.z,state.w]).to_byte_array())
                for solver in solvers:
                    trace.store_buffer(solver.image.get_data())
            for solver in solvers:
                for p in solver.x:
                    if not p.is_finite():
                        quit(1)
                        return
        for j in 4:
            var peak=solvers[j].peak
            print(OUTFITS[j]," action ",action," peak ",peak)
            if not is_finite(peak) or peak<=.0001:
                quit(1)
                return
    print("Verified 360 cloth steps")
    quit()

func _physics_process(dt):
    if playing and not held:
        if stride:
            gait_time+=dt
            if gait_time>=.05:
                gait_time-=.05
                advance_stride()
            return
        clock+=dt
        tick(pose(clock))

func _input(event):
    if event is InputEventKey and event.pressed:
        if event.keycode==KEY_B and not event.echo:
            get_tree().change_scene_to_file("res://blocks.tscn")
            return
        if event.keycode==KEY_ESCAPE:quit()
        if event.keycode==KEY_TAB and not event.echo:
            get_tree().set_meta("shoes",not shoes)
            get_tree().reload_current_scene()
            return
        if shoes:return
        if event.keycode==KEY_G and not event.echo:
            get_tree().set_meta("stride",not stride)
            get_tree().reload_current_scene()
            return
        if event.keycode==KEY_SPACE:held=not held
        if event.keycode in [KEY_1,KEY_2,KEY_3]:view(event.keycode-KEY_1)
        if event.keycode==KEY_F:
            for solver in solvers:solver.wind=Vector3.RIGHT*35 if solver.wind==Vector3.ZERO else Vector3.ZERO

func advance_stride(record=false):
    for track in tracks:track.advance(step_index,record)
    step_index=(step_index+1)%35

func locomotion(args):
    studio.set_shader_parameter("spacing",1.4)
    var path="res://../frames/live_walk/"
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path))
    if "--verify" in args:
        for i in 35:advance_stride(true)
        print("Verified 140 live outfit poses")
        quit()
        return
    if "--capture" in args:
        root.content_scale_size=Vector2i(3840,2160)
        for f in 35:
            advance_stride(true)
            for a in 3:
                view(a)
                await RenderingServer.frame_post_draw
                var pic=root.get_texture().get_image()
                if pic.get_width()!=3840 or pic.save_jpg(path+"view%d_%03d.jpg"%[a,f],.99)!=OK:
                    quit(1)
                    return
        quit()
        return
    var hint=Label.new()
    hint.text="1–3   Camera     Space   Pause     G   Jump / crouch / turn     Tab   Footwear studio"
    hint.position=Vector2(18,15)
    add_child(hint)
    advance_stride()
    playing=true
