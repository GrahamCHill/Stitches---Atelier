extends MeshInstance3D
## Assign the local skinned positions to pose each physics tick for animated avatars.
@export_file("*.stc") var source = "res://zip.stc"
@export_range(0,1) var zip:float = 0.
@export var demo:bool = false
@export var avatar_rig:Skeleton3D
@export var fasteners:Array[Node3D]=[]
## Match each Node3D name to the exported Blender rigid target name.
@export var rigid_targets:Array[Node3D]=[]
var attachments:Array=[]
var bind_points:=PackedVector3Array()
var influences:Array=[]
var buttons:=PackedFloat32Array()
var pose:=PackedVector3Array()
var points:=PackedVector3Array()
var old:=PackedVector3Array()
var pins:=PackedFloat32Array()
var triangles:=PackedInt32Array()
var links:Array[Vector3i]=[]
var edges:Array[Vector2i]=[]
var lengths:=PackedFloat32Array()
var spheres:Array[Vector4]=[]

func _ready():
    var f=FileAccess.open(source,FileAccess.READ)
    if not f:
        set_physics_process(false)
        push_error("Cannot open "+source)
        return
    var header=f.get_line().split(" ")
    assert(header[0]=="STC1")
    for i in int(header[1]):
        var row=f.get_line().split_floats(" ")
        pose.append(Vector3(row[0],row[1],row[2]))
        pins.append(row[3])
    for i in int(header[2]):
        var row=f.get_line().split(" ")
        triangles.append_array(PackedInt32Array([int(row[0]),int(row[2]),int(row[1])]))
    for i in int(header[3]):
        var row=f.get_line().split(" ")
        edges.append(Vector2i(int(row[0]),int(row[1])))
        lengths.append(float(row[2]))
    for i in int(header[4]):
        var row=f.get_line().split(" ")
        links.append(Vector3i(int(row[0]),int(row[1]),int(row[2])))
        buttons.append(0.)
    points=pose.duplicate()
    old=pose.duplicate()
    bind_points=pose.duplicate()
    var path=source.get_basename()+".skin.json"
    if FileAccess.file_exists(path):
        var skin=JSON.parse_string(FileAccess.get_file_as_string(path))
        if skin:
            bind_rigid(skin.get("rigid_blender_local",[]))
        if avatar_rig and skin and skin.weights.size()==pose.size():
            for row in skin.weights:
                var weights=[]
                for pair in row:
                    var idx=avatar_rig.find_bone(pair[0])
                    if idx>=0:weights.append([idx,pair[1]])
                influences.append(weights)
    mesh=ArrayMesh.new()
    draw_mesh()

func bind_rigid(rows):
    attachments.clear()
    for row in rows:
        var found=false
        for node in rigid_targets:
            if not node or String(node.name)!=row.target:continue
            for v in row.vertices:
                var i=int(v[0])
                if i<0 or i>=points.size():continue
                attachments.append([node,i,Vector3(v[1],v[3],-v[2])])
                pins[i]=1.
            found=true
            break
        if not found:push_warning("Assign rigid target "+row.target)

func advance(dt:float):
    for item in attachments:
        if is_instance_valid(item[0]):
            pose[item[1]]=to_local(item[0].to_global(item[2]))
    for i in points.size():
        var p=points[i]
        points[i]+=(p-old[i])*.925+Vector3.DOWN*9.81*dt*dt
        old[i]=p
    for pass_id in 4:
        for i in points.size():
            points[i]=points[i].lerp(pose[i],.023+.977*pins[i])
        for i in edges.size():
            var e=edges[i]
            var d=points[e.y]-points[e.x]
            var a=1.-pins[e.x]
            var b=1.-pins[e.y]
            if a+b<.00001:continue
            var corr=d*(1.-lengths[i]/maxf(d.length(),.000001))*.72/(a+b)
            points[e.x]+=corr*a
            points[e.y]-=corr*b
        for i in links.size():
            var e=links[i]
            var w=clampf(zip*links.size()-i if e.z<0 else buttons[e.z],0.,1.)
            var gap=(points[e.y]-points[e.x])*.5
            var corr=gap*w+(gap-(pose[e.y]-pose[e.x])*.5)*(.12*(1.-w))
            points[e.x]+=corr
            points[e.y]-=corr
        for s in spheres:
            var center=Vector3(s.x,s.y,s.z)
            for i in points.size():
                var delta=points[i]-center
                if delta.length()<s.w:points[i]=center+delta.normalized()*s.w

    for item in attachments:
        points[item[1]]=pose[item[1]]

func draw_mesh():
    var data=[]
    data.resize(Mesh.ARRAY_MAX)
    data[Mesh.ARRAY_VERTEX]=points
    data[Mesh.ARRAY_INDEX]=triangles
    mesh.clear_surfaces()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    if links.is_empty():return
    for i in mini(fasteners.size(),links.size()):
        if not fasteners[i]:continue
        var p=points[links[i].y]
        if links[i].z<0:
            var travel=clampf(zip,0.,1.)*(links.size()-1)
            var j=floori(travel)
            p=points[links[j].y].lerp(points[links[mini(j+1,links.size()-1)].y],travel-j)
        fasteners[i].global_position=to_global(p+Vector3(0,0,.005))

func skin_pose():
    var transforms=[]
    var to_local_space=global_transform.affine_inverse()*avatar_rig.global_transform
    for i in avatar_rig.get_bone_count():
        var delta=avatar_rig.get_bone_global_pose(i)*avatar_rig.get_bone_global_rest(i).affine_inverse()
        transforms.append(to_local_space*delta*to_local_space.affine_inverse())
    for i in influences.size():
        var p=Vector3.ZERO
        var total=0.
        for pair in influences[i]:
            p+=(transforms[pair[0]]*bind_points[i])*pair[1]
            total+=pair[1]
        if total>.0001:pose[i]=p/total

func _physics_process(dt):
    if avatar_rig and not influences.is_empty():skin_pose()
    if demo:
        zip=clampf(get_viewport().get_mouse_position().x/get_viewport().get_visible_rect().size.x,0.,1.)
        for i in buttons.size():buttons[i]=float(i+1<=zip*buttons.size())
    advance(minf(dt,1./60))
    draw_mesh()
