extends RefCounted
# All surfaces share the same animated vertex order as the live garment.
var solver
var frames=[]
var textures=[]
var tag
var trace
var pivot
var support={}

func setup(name,model,cloth):
    tag=name
    pivot=model
    solver=cloth
    var path="res://"+tag+"_pins.dat"
    if FileAccess.file_exists(path):
        for id in FileAccess.get_file_as_bytes(path).to_int32_array():support[id]=true
    var source=FileAccess.open("res://"+tag+"_stride.dat",FileAccess.READ)
    var sizes=[]
    for part in pivot.get_children():
        var count=part.mesh.surface_get_array_len(0)
        var tex=ImageTexture.new()
        for k in part.mesh.get_surface_count():
            var mat=part.mesh.surface_get_material(k)
            mat.set_shader_parameter("stride",true)
            mat.set_shader_parameter("target_pose",tex)
        sizes.append(count)
        textures.append(tex)
    for f in 35:
        var targets=source.get_buffer(solver.rest.size()*12).to_vector3_array()
        var images=[]
        var bottom=INF
        for j in sizes.size():
            var bytes=source.get_buffer(sizes[j]*12)
            if "_Shoe" in pivot.get_child(j).name:
                for v in bytes.to_vector3_array():bottom=minf(bottom,v.y)
            var rows=ceili(sizes[j]/512.)
            bytes.resize(rows*512*12)
            var image=Image.create_from_data(512,rows,false,Image.FORMAT_RGBF,bytes)
            images.append(image)
            if f==0:textures[j].set_image(image)
        frames.append([targets,images,bottom])
    assert(source.get_position()==source.get_length())

func advance(f,record):
    var pose=frames[f]
    if f in [0,22]:
        solver.reset(pose[0])
        if record and f==0:trace=FileAccess.open("res://../frames/"+tag+"_stride_v2.bin",FileAccess.WRITE)
    # Advance the existing solver against the walking targets. Keep the
    # integrated secondary movement inside the allowance of the fitted panels.
    var before=frames[(f+34)%35][0]
    for step in 3:
        var goal=pose[0].duplicate()
        if f not in [0,22] and step<2:
            for i in goal.size():goal[i]=before[i].lerp(goal[i],(step+1)/3.)
        solver.advance(goal,solver.normal,1./60.)
    for j in solver.x.size():
        var d=(solver.x[j]-pose[0][j]).limit_length(.002)
        if support.has(j):d=Vector3.ZERO
        solver.image.set_pixel(j,0,Color(d.x,d.y,d.z,1))
    solver.tex.update(solver.image)
    if record:trace.store_buffer(solver.image.get_data())
    if f==34 and record:trace.close()
    pivot.position.y=-.04-minf(pose[2],0.)
    for j in textures.size():textures[j].update(pose[1][j])

