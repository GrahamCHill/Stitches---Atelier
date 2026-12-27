extends SceneTree
func _initialize():
    call_deferred("check")
func check():
    for file in ["zip","buttons"]:
        var c=load("res://cloth.gd").new()
        var bones=Skeleton3D.new()
        root.add_child(bones)
        bones.add_bone("Root")
        c.avatar_rig=bones
        var pull=Node3D.new()
        root.add_child(pull)
        c.fasteners.append(pull)
        c.source="res://"+file+".stc"
        root.add_child(c)
        bones.set_bone_pose_position(0,Vector3(.01,0,0))
        bones.force_update_all_bone_transforms()
        c.skin_pose()
        if c.pose[0].distance_to(c.bind_points[0])<.009:quit(2);return
        for t in [0.,1.,0.]:
            c.zip=t
            c.buttons.fill(t)
            for i in 10:c.advance(1./60)
            c.draw_mesh()
            var gap=0.
            for l in c.links:gap+=c.points[l.x].distance_to(c.points[l.y])/c.links.size()
            print(file," ",gap)
            if not is_finite(gap) or (gap<.001)!=(t==1.) or c.mesh.get_surface_count()!=1:
                quit(1)
                return
        c.free()
        bones.free()
        pull.free()
    quit(0)
