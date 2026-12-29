extends Node3D
# Skin each mesh once, then share the posed mesh between all three views.
const LABELS=["Court trainer","Lace-up boot","Penny loafer","Strap sandal","Pool slide","Ribbed sock"]
var people=[]
var style=0
var frame=0
var elapsed=0.0
var paused=false
var label:Label


func block(file):
    return file.get_buffer(file.get_32())

func load_data():
    var file=FileAccess.open("res://footwear.dat",FileAccess.READ)
    for person in 2:
        var count=file.get_32()
        var poses=[]
        for f in 35:
            var bones=[]
            for i in count:
                var a=block(file).to_float32_array()
                bones.append(Transform3D(Vector3(a[0],a[4],a[8]),Vector3(a[1],a[5],a[9]),Vector3(a[2],a[6],a[10]),Vector3(a[3],a[7],a[11])))
            poses.append(bones)
        var parts=[]
        for k in 14:
            var points=block(file).to_vector3_array()
            var normals=block(file).to_vector3_array()
            var weights=block(file).to_float32_array()
            var surfaces=[]
            for slot in file.get_32():
                var rgb=block(file).to_float32_array()
                var mat=StandardMaterial3D.new()
                mat.albedo_color=Color(rgb[0],rgb[1],rgb[2]).linear_to_srgb()
                mat.cull_mode=BaseMaterial3D.CULL_DISABLED
                mat.roughness=.63
                if slot==5:
                    mat.metallic=.85
                    mat.roughness=.28
                if k==1:
                    mat=ShaderMaterial.new()
                    mat.shader=preload("res://kit.gdshader")
                    mat.set_shader_parameter("jersey",[Vector3(.012,.11,.092),Vector3(.32,.05,.021)][person])
                surfaces.append([mat,block(file).to_int32_array()])
            var uv=PackedVector2Array()
            if k==1:
                for p in points:uv.append(Vector2(p.x,p.y)/[1.87,1.61][person])
            parts.append([points,normals,weights,surfaces,uv])
        var views=[]
        for j in 3:
            var pivot=Node3D.new()
            add_child(pivot)
            pivot.position.x=(person*3+j-2.5)*1.475
            pivot.rotation.y=j*PI/2
            for k in 4:
                pivot.add_child(MeshInstance3D.new())
            views.append(pivot)
        people.append([poses,parts,views])
    assert(file.get_position()==file.get_length())

func skin(part,bones,trace=null):
    var points=part[0].duplicate()
    var normals=part[1].duplicate()
    var w=part[2]
    var bottom=INF
    for i in points.size():
        var p=Vector3.ZERO
        var n=Vector3.ZERO
        for j in range(i*8,i*8+8,2):
            if w[j+1]==0:break
            var t:Transform3D=bones[int(w[j])]
            p+=(t*points[i])*w[j+1]
            n+=(t.basis*normals[i])*w[j+1]
        points[i]=p
        normals[i]=n.normalized()
        bottom=min(bottom,p.y)
    if trace:
        trace.store_buffer(points.to_byte_array())
        return
    var mesh=ArrayMesh.new()
    var arrays=[]
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX]=points
    arrays[Mesh.ARRAY_NORMAL]=normals
    if not part[4].is_empty():arrays[Mesh.ARRAY_TEX_UV]=part[4]
    for surface in part[3]:
        arrays[Mesh.ARRAY_INDEX]=surface[1]
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
        mesh.surface_set_material(mesh.get_surface_count()-1,surface[0])
    return [mesh,bottom]

func show_frame():
    for person in people:
        var low=INF
        var foot=0.
        for j in 4:
            var part=j if j<2 else j+style*2
            var result=skin(person[1][part],person[0][frame])
            if j==0:foot=max(0.,result[1])
            low=min(low,result[1])
            for view in person[2]:view.get_child(j).mesh=result[0]
        for view in person[2]:view.position.y=foot-low
    label.text="   STITCHES   /   ATELIER          %s     ·     %s        |        1–6   Style      Space   Pause      Tab   Outfits"%[LABELS[style],"Walk" if frame<22 else "Run"]

func verify(write_trace):
    var trace
    if write_trace:
        DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://../frames"))
        trace=FileAccess.open("res://../frames/footwear.bin",FileAccess.WRITE)
    for person in people:
        for pose in person[0]:
            for part in person[1]:skin(part,pose,trace)
    if trace:trace.close()
    print("Verified 840 footwear frames")

func start(stage):
    load_data()
    var args=OS.get_cmdline_user_args()
    if "--verify-shoes" in args:
        paused=true
        verify("--trace" in args)
        get_tree().quit()
        return
    stage.cam.size=4.978125
    stage.cam.position=Vector3(0,2.24,10)
    stage.cam.look_at(Vector3(0,.94,0))
    stage.ground.position.y=0
    stage.ground.material_override=StandardMaterial3D.new()
    stage.ground.material_override.albedo_color=Color("6e7579")
    label=Label.new()
    label.position=Vector2(10,12)
    label.add_theme_font_size_override("font_size",24)
    add_child(label)
    if "--capture" in args:
        paused=true
        label.hide()
        var path="res://../frames/footwear_final/"
        DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(path))
        for k in 6:
            style=k
            for f in 35:
                frame=f
                show_frame()
                await RenderingServer.frame_post_draw
                var pic=get_viewport().get_texture().get_image()
                var error=pic.get_region(Rect2(0,600,3840,960)).save_png(path+"%s-%03d.png"%[["TRAINER","BOOT","LOAFER","SANDAL","SLIDE","SOCKS"][k],f])
                if error!=OK or pic.get_width()!=3840:
                    get_tree().quit(1)
                    return
        get_tree().quit()
    else:show_frame()

func _process(dt):
    if paused or people.is_empty():return
    elapsed+=dt
    if elapsed>=.05:
        elapsed=fmod(elapsed,.05)
        frame=(frame+1)%35
        show_frame()

func _input(event):
    if event is InputEventKey and event.pressed:
        if event.keycode==KEY_SPACE:paused=not paused
        if event.keycode>=KEY_1 and event.keycode<=KEY_6:
            style=event.keycode-KEY_1
            show_frame()

