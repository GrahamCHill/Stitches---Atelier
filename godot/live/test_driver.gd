extends SceneTree
func _initialize():
    call_deferred("run")
func run():
    var skeleton=Skeleton3D.new()
    root.add_child(skeleton)
    skeleton.add_bone("root")
    skeleton.add_bone("arm")
    skeleton.set_bone_parent(1,0)
    var driver=preload("res://skeleton_driver.gd").new()
    root.add_child(driver)
    var solver=preload("res://solver.gd").new()
    solver.setup(PackedFloat32Array([0,1,0,0,0,1,.02,.4, .1,1,0,0,0,1,.02,.9]),PackedInt32Array([0,1]))
    driver.bind(skeleton,solver,PackedInt32Array([0,1,0,0,0,1,0,0]),PackedFloat32Array([.7,.3,0,0,.4,.6,0,0]),[])
    for i in 120:
        skeleton.set_bone_pose_rotation(1,Quaternion(Vector3.FORWARD,.25*sin(i*.08)))
        skeleton.position.y=.15*sin(i*.12)
        driver.update_pose(1./60.)
    print("Skeleton response ",solver.peak)
    var garment=MeshInstance3D.new()
    root.add_child(garment)
    var a=[]
    a.resize(Mesh.ARRAY_MAX)
    a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.UP,Vector3.RIGHT])
    a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.BACK,Vector3.BACK,Vector3.BACK])
    a[Mesh.ARRAY_BONES]=PackedInt32Array([0,0,0,0,1,0,0,0,1,0,0,0])
    a[Mesh.ARRAY_WEIGHTS]=PackedFloat32Array([1,0,0,0,1,0,0,0,1,0,0,0])
    a[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2])
    garment.mesh=ArrayMesh.new()
    garment.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
    if not driver.attach_surface(skeleton,garment,PackedFloat32Array([1,0,0]),Color.GREEN):
        quit(1)
        return
    driver.update_pose(1./60.)
    print("Skinned test particles ",driver.solver.rest.size())
    quit(0 if solver.peak>.005 and solver.peak<.05 else 1)
