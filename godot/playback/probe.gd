extends SceneTree
func _initialize():
    call_deferred("boot")

func boot():
    var doc=GLTFDocument.new()
    var state=GLTFState.new()
    print("import ",doc.append_from_file("res://../../Game39/HOODIE.glb",state))
    var model=doc.generate_scene(state,20)
    root.add_child(model)
    for mesh in model.find_children("*","MeshInstance3D"):
        print(mesh.name," ",mesh.mesh.get_surface_count(), " ",mesh.get_blend_shape_count()," ",mesh.get_aabb())
    var ap=model.find_children("*","AnimationPlayer")[0]
    print(ap.get_animation_list())
    var clip=ap.get_animation(ap.get_animation_list()[0])
    print(clip.length, " ",clip.get_track_count()," ",clip.track_get_path(0)," ",clip.track_get_key_time(0,0))
    quit()
