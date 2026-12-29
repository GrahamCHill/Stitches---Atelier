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

func quit(code=0):
    get_tree().quit(code)

func _ready():
    call_deferred("start")

func setup():
    viewport=root
    var env=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color("495463")
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("dde6ef")
    env.ambient_light_energy=0.35
    env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    var world=WorldEnvironment.new()
    world.environment=env
    root.add_child(world)
    cam=Camera3D.new()
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=2.99
    cam.position=Vector3(0,1.76,8)
    root.add_child(cam)
    cam.look_at(Vector3(0,.9,0))
    cam.current=true
    var ground=MeshInstance3D.new()
    var floor_mesh=PlaneMesh.new()
    floor_mesh.size=Vector2(100,100)
    var mat=StandardMaterial3D.new()
    mat.albedo_color=Color("576474")
    mat.roughness=1.0
    floor_mesh.material=mat
    ground.mesh=floor_mesh
    ground.position.y=-.04
    root.add_child(ground)
    for i in range(3):
        var light=DirectionalLight3D.new()
        light.rotation_degrees=[Vector3(-47,-32,0),Vector3(-27,145,0),Vector3(-25,40,0)][i]
        light.light_energy=[.61,.38,.13][i]
        light.light_color=[Color("fff2de"),Color("e2efff"),Color("e1edff")][i]
        light.shadow_enabled=i==0
        light.shadow_bias=.32
        light.shadow_normal_bias=1.45
        light.directional_shadow_max_distance=13
        light.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL
        root.add_child(light)

var solvers=[]
var materials=[]
var shader=preload("res://fabric.gdshader")
var angle=0
var clock=0.0

func block(file):
    return file.get_buffer(file.get_32())

func load_outfits():
    for i in 4:
        var file=FileAccess.open("res://"+OUTFITS[i]+".dat",FileAccess.READ)
        var solver=preload("res://solver.gd").new()
        solver.setup(block(file).to_float32_array(),block(file).to_int32_array())
        solvers.append(solver)
        var pivot=Node3D.new()
        pivot.position.x=(i-1.5)*1.38
        root.add_child(pivot)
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
                mat.set_shader_parameter("tint",Color(color[0],color[1],color[2]).linear_to_srgb())
                m.surface_set_material(k,mat)
                materials.append(mat)
            node.mesh=m
            node.extra_cull_margin=2
            pivot.add_child(node)
            items.append(node)
        file.close()

func pose(time):
    var t=fmod(time,6.)
    var air=clampf((t-.45)/.64,0.,1.)
    var jump=1.65*air*(1.-air)
    var bend=.67*exp(-pow((t-.30)/.14,2))+.74*exp(-pow((t-1.2)/.18,2))
    bend+=smoothstep(2.,2.78,t)*(1.-smoothstep(3.04,3.93,t))
    var turn=smoothstep(4.,6.,t)
    return Vector4(jump,bend,TAU*turn,.51*sin(TAU*turn))

func tick(action):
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
    cam.size=3.16
    for model in models:model.rotation.y=angles[i]

func start():
    setup()
    load_outfits()
    print("Device ",RenderingServer.get_video_adapter_name()," meshes ",items.size())
    view(0)
    if "--verify" in OS.get_cmdline_user_args():
        verify_motion()
        return
    capture="--capture" in OS.get_cmdline_user_args()
    if not capture:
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
            await RenderingServer.frame_post_draw
            var pic=root.get_texture().get_image()
            if pic.save_png(output+"view%d_%03d.png"%[i,frame])!=OK:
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
    for action in 3:
        view(action)
        for solver in solvers:
            solver.peak=0.
        for step in 120:
            tick(pose(action*2.+step/60.))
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
        clock+=dt
        tick(pose(clock))

func _input(event):
    if event is InputEventKey and event.pressed:
        if event.keycode==KEY_ESCAPE:quit()
        if event.keycode==KEY_SPACE:held=not held
        if event.keycode in [KEY_1,KEY_2,KEY_3]:view(event.keycode-KEY_1)
        if event.keycode==KEY_F:
            for solver in solvers:solver.wind=Vector3.RIGHT*35 if solver.wind==Vector3.ZERO else Vector3.ZERO
