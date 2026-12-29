extends Node
@onready var root=get_tree().root
var status:Label
var playing=false
var elapsed=0.0
# Real engine playback via the GLTFDocument importer and AnimationPlayer.
const OUTFITS=["HOODIE","JACKET","CARGO","GOWN"]
var models=[]
var animators=[]
var items=[]
var angles=[0.0,PI/2,PI]
var test=false
var capture=false
var frame_end=174
var output="res://../frames/gd40/"
var log_data=[]
var counter=0
var cam
var weights={}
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

func load_outfits():
    for i in OUTFITS.size():
        var tag=OUTFITS[i]
        var doc=GLTFDocument.new()
        var state=GLTFState.new()
        var folder="res://outfits/"
        var err=doc.append_from_file(folder+tag+".glb",state)
        if err!=OK:
            push_error("Load failure "+tag+" "+str(err))
            return false
        var model=doc.generate_scene(state,20)
        var pivot=Node3D.new()
        pivot.position.x=(i-1.5)*1.312
        root.add_child(pivot)
        pivot.add_child(model)
        model.position.x=-(i-1.5)*1.29
        models.push_back(pivot)
        var player=model.find_children("*","AnimationPlayer")[0]
        player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
        player.play(player.get_animation_list()[0])
        animators.push_back(player)
        for mesh in model.find_children("*","MeshInstance3D"):
            items.push_back(mesh)
            mesh.extra_cull_margin=2.0
            for s in mesh.mesh.get_surface_count():
                var m=mesh.mesh.surface_get_material(s)
                if m:
                    m.cull_mode=BaseMaterial3D.CULL_DISABLED
                    m.roughness=max(.48,m.roughness)
        print("Loaded ",tag," ",player.current_animation_length,"s, ",items.size()," meshes total")
    return items.size()==26

func show_frame(f,angle):
    cam.size=3.17 if angle==1 else 2.63
    for j in models.size():
        models[j].position.x=(j-1.5)*(1.37 if angle==1 else 1.13)
        models[j].rotation.y=angles[angle]
    for player in animators:
        player.seek(f/20.0,true)
        player.advance(0.0)
    var worst=0.0
    for item in items:
        var active=[]
        for i in item.get_blend_shape_count():
            var goal=1.0 if i==f-18 else 0.0
            var current=item.get_blend_shape_value(i)
            worst=max(worst,abs(current-goal))
            if current!=0.0:active.append([i,current])
        if angle==0:
            if not weights.has(item.name):weights[item.name]={}
            weights[item.name][f]=active
    return worst

func record_targets():
    # Capture the buffers Godot actually imported, including seam duplicates.
    var file=FileAccess.open(output+"targets.bin",FileAccess.WRITE)
    file.store_32(items.size())
    for item in items:
        var name_bytes=item.name.to_utf8_buffer()
        file.store_32(name_bytes.size())
        file.store_buffer(name_bytes)
        file.store_32(item.mesh.get_surface_count())
        file.store_32(item.mesh.blend_shape_mode)
        for s in item.mesh.get_surface_count():
            var arrays=item.mesh.surface_get_arrays(s)
            var shapes=item.mesh.surface_get_blend_shape_arrays(s)
            var base=arrays[Mesh.ARRAY_VERTEX].to_byte_array()
            var ids=arrays[Mesh.ARRAY_INDEX].to_byte_array()
            file.store_32(base.size())
            file.store_buffer(base)
            file.store_32(ids.size())
            file.store_buffer(ids)
            file.store_32(shapes.size())
            for m in shapes:file.store_buffer(m[Mesh.ARRAY_VERTEX].to_byte_array())
    file.close()

func record_geometry(f):
    # Capture Godot's evaluated mesh positions once per pose, before camera rotation.
    var buffer=FileAccess.open(output+"mesh_%03d.bin"%f,FileAccess.WRITE)
    buffer.store_32(items.size())
    for item in items:
        var baked=item.bake_mesh_from_current_blend_shape_mix()
        var data=item.name.to_utf8_buffer()
        buffer.store_32(data.size())
        buffer.store_buffer(data)
        buffer.store_32(baked.get_surface_count())
        for i in baked.get_surface_count():
            var arrays=baked.surface_get_arrays(i)
            var coords=arrays[Mesh.ARRAY_VERTEX].to_byte_array()
            var triangles=arrays[Mesh.ARRAY_INDEX].to_byte_array()
            buffer.store_32(coords.size())
            buffer.store_buffer(coords)
            buffer.store_32(triangles.size())
            buffer.store_buffer(triangles)
    buffer.close()

func start():
    test="--probe" in OS.get_cmdline_user_args()
    capture="--capture" in OS.get_cmdline_user_args()
    if test:frame_end=174
    setup()
    if not load_outfits():
        quit(1)
        return
    print("Renderer ",RenderingServer.get_video_adapter_name())
    if capture or test:
        DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output))
        if capture:record_targets()
        for angle in range(3):
            for f in ([33,63,119,145] if test else range(17,frame_end+1)):
                var error=show_frame(f,angle)
                await RenderingServer.frame_post_draw
                if angle==0 and "--measure" in OS.get_cmdline_user_args():record_geometry(f)
                var picture=root.get_texture().get_image()
                var path=output+("probe" if test else "frame")+"%d_%03d.png"%[angle,f]
                var result=picture.save_png(path)
                if result!=OK:quit(2);return
                log_data.push_back([angle,f,error])
                if test or f%20==0:print("Saved ",path," error ",error)
        var log_file=FileAccess.open(output+"playback.json",FileAccess.WRITE)
        log_file.store_string(JSON.stringify({"gpu":RenderingServer.get_video_adapter_name(),"engine":Engine.get_version_info().string,"meshes":items.size(),"checks":log_data}))
        log_file.close()
        var weight_file=FileAccess.open(output+"weights.json",FileAccess.WRITE)
        weight_file.store_string(JSON.stringify(weights))
        weight_file.close()
        quit()
    else:
        var overlay=CanvasLayer.new()
        add_child(overlay)
        var bar=ColorRect.new()
        bar.size=Vector2(1920,72)
        bar.color=Color("18222d")
        overlay.add_child(bar)
        status=Label.new()
        status.position=Vector2(36,16)
        status.add_theme_font_size_override("font_size",26)
        overlay.add_child(status)
        var help=Label.new()
        help.text="1–3  View       W  Walk       R  Run       B  Bow       T  Turn       Space  Pause       ← →  Step       Esc  Exit"
        help.add_theme_font_size_override("font_size",23)
        help.position=Vector2(54,1012)
        help.add_theme_color_override("font_color",Color("17212b"))
        overlay.add_child(help)
        playing=true
        refresh()

func refresh():
    var f=17+counter%(frame_end-16)
    var angle=int(counter/(frame_end-16))%3
    var action="Walk" if f<50 else "Run" if f<103 else "Forward bow" if f<135 else "Torso turn"
    status.text="STITCHES  /  ATELIER                       %s      •      %s                       Frame %03d     %s"%[["Front","Side","Back"][angle],action,f,"Paused" if held else ""]
    show_frame(f,angle)

func _process(delta):
    if playing and not held:
        elapsed+=delta
        if elapsed>=0.05:
            counter+=int(elapsed*20)
            elapsed=fmod(elapsed,0.05)
            refresh()

func _input(event):
    if not playing:return
    if event is InputEventKey and event.pressed:
        if event.keycode==KEY_SPACE:held=not held
        if event.keycode==KEY_ESCAPE:quit()
        if event.keycode==KEY_RIGHT:held=true;counter+=1
        if event.keycode==KEY_LEFT:held=true;counter=max(0,counter-1)
        var shortcuts={KEY_W:17,KEY_R:63,KEY_B:103,KEY_T:135}
        if shortcuts.has(event.keycode):
            counter=int(counter/(frame_end-16))*(frame_end-16)+shortcuts[event.keycode]-17
            held=false
        if event.keycode in [KEY_1,KEY_2,KEY_3]:
            counter=counter%(frame_end-16)+(event.keycode-KEY_1)*(frame_end-16)
        refresh()

