extends Node
## Apply real Skeleton3D poses to a cloth proxy with four bone influences per particle.
## Bind in skeleton rest space, metres, with standard skinned render surfaces.
var rig:Skeleton3D
var solver
var indices:PackedInt32Array
var weights:PackedFloat32Array
var previous=Transform3D.IDENTITY
var initialized=false
var inv_rest=[]
var elapsed=0.0

func bind(skeleton:Skeleton3D,cloth,bones:PackedInt32Array,influences:PackedFloat32Array,materials:Array):
    assert(bones.size()==4*cloth.rest.size() and influences.size()==bones.size())
    rig=skeleton
    solver=cloth
    indices=bones
    weights=influences
    initialized=false
    inv_rest.clear()
    for i in rig.get_bone_count():inv_rest.append(rig.get_bone_global_rest(i).affine_inverse())
    for m in materials:
        m.set_shader_parameter("driven_by_skin",true)
        m.set_shader_parameter("motion",solver.tex)

func update_pose(dt):
    var transforms=[]
    for i in inv_rest.size():transforms.append(rig.get_bone_global_pose(i)*inv_rest[i])
    var target=solver.rest.duplicate()
    var normals=solver.normal.duplicate()
    for j in target.size():
        var p=Vector3.ZERO
        var n=Vector3.ZERO
        var w=0.0
        for k in range(4*j,4*j+4):
            if weights[k]<=0:continue
            var xf:Transform3D=transforms[indices[k]]
            p+=(xf*solver.rest[j])*weights[k]
            n+=(xf.basis*solver.normal[j])*weights[k]
            w+=weights[k]
        if w>0:
            target[j]=p/w
            normals[j]=n.normalized()
    var movement=rig.global_transform.affine_inverse()*previous
    if not initialized or movement.origin.length()>1.5:
        solver.reset(target)
        initialized=true
    else:
        for i in target.size():
            solver.x[i]=movement*solver.x[i]
            solver.last[i]=movement*solver.last[i]
    previous=rig.global_transform
    solver.advance(target,normals,dt)

func _physics_process(delta):
    if not rig:return
    elapsed+=min(delta,.1)
    while elapsed>=1./60.:
        update_pose(1./60.)
        elapsed-=1./60.

## Convenience setup for an existing four-weight skinned garment in skeleton
## rest space. Expects one ArrayMesh surface, with no custom channels in use.
## Weld duplicate seam positions into one particle before solving.
func attach_surface(skeleton:Skeleton3D, garment:MeshInstance3D, pins:PackedFloat32Array, tint:Color):
    var mesh=garment.mesh
    if mesh.get_surface_count()!=1 or mesh.get_blend_shape_count()!=0:return false
    var a=mesh.surface_get_arrays(0)
    var v=a[Mesh.ARRAY_VERTEX]
    if a[Mesh.ARRAY_BONES]==null or a[Mesh.ARRAY_NORMAL]==null or a[Mesh.ARRAY_INDEX]==null:return false
    if a[Mesh.ARRAY_CUSTOM0]!=null or a[Mesh.ARRAY_CUSTOM1]!=null:return false
    if a[Mesh.ARRAY_BONES].size()!=4*v.size() or pins.size()!=v.size():return false
    var data=PackedFloat32Array()
    var bones=PackedInt32Array()
    var influences=PackedFloat32Array()
    var lookup={}
    var mapping=PackedInt32Array()
    var units=PackedFloat32Array()
    var channels=PackedFloat32Array()
    var skin=garment.skin
    for i in v.size():
        var point:Vector3=v[i]
        if not lookup.has(point):
            lookup[point]=lookup.size()
            var n:Vector3=a[Mesh.ARRAY_NORMAL][i]
            data.append_array(PackedFloat32Array([point.x,point.y,point.z,n.x,n.y,n.z,.004,1.-clampf(pins[i],0.,1.)]))
            for k in range(i*4,i*4+4):
                var index=a[Mesh.ARRAY_BONES][k]
                if skin:
                    if index>=skin.get_bind_count():return false
                    var name_id=skin.get_bind_name(index)
                    index=skeleton.find_bone(name_id) if name_id!=&"" else skin.get_bind_bone(index)
                if index<0 or index>=skeleton.get_bone_count():return false
                bones.append(index)
                influences.append(a[Mesh.ARRAY_WEIGHTS][k])
        mapping.append(lookup[point])
        channels.append_array(PackedFloat32Array([lookup[point],0,0,0]))
        units.append_array(PackedFloat32Array([1,0,0,0]))
    if lookup.size()>8192:return false
    var seen={}
    var links=PackedInt32Array()
    var ids=a[Mesh.ARRAY_INDEX]
    for i in range(0,ids.size(),3):
        for k in 3:
            var x0=mapping[ids[i+k]]
            var x1=mapping[ids[i+(k+1)%3]]
            var edge=Vector2i(mini(x0,x1),maxi(x0,x1))
            if x0!=x1 and not seen.has(edge):
                seen[edge]=true
                links.append(edge.x)
                links.append(edge.y)
    var cloth=preload("res://solver.gd").new()
    cloth.setup(data,links)
    a[Mesh.ARRAY_CUSTOM0]=channels
    a[Mesh.ARRAY_CUSTOM1]=units
    var result=ArrayMesh.new()
    var flags=(Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)|(Mesh.ARRAY_CUSTOM_RGBA_FLOAT<<Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
    result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{},flags)
    var shader_mat=ShaderMaterial.new()
    shader_mat.shader=preload("res://fabric.gdshader")
    shader_mat.set_shader_parameter("tint",tint)
    bind(skeleton,cloth,bones,influences,[shader_mat])
    result.surface_set_material(0,shader_mat)
    garment.mesh=result
    garment.skeleton=garment.get_path_to(skeleton)
    garment.extra_cull_margin=.1
    return true
