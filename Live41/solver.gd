extends RefCounted
# Positions in metres. Supply animated target positions and body normals every tick.
var rest=PackedVector3Array()
var normal=PackedVector3Array()
var margin=PackedFloat32Array()
var free_weight=PackedFloat32Array()
var edges:PackedInt32Array
var x:PackedVector3Array
var last:PackedVector3Array
var tex:ImageTexture
var image:Image
var peak=0.0
var contacts=0
var gravity=9.81
var damping=.94
var wind=Vector3.ZERO
var stiffness=.28

func setup(data,links):
    edges=links
    for i in range(0,data.size(),8):
        rest.append(Vector3(data[i],data[i+1],data[i+2]))
        normal.append(Vector3(data[i+3],data[i+4],data[i+5]))
        margin.append(data[i+6])
        free_weight.append(data[i+7])
    image=Image.create(rest.size(),1,false,Image.FORMAT_RGBAF)
    tex=ImageTexture.create_from_image(image)
    reset(rest)

func reset(target):
    x=target.duplicate()
    last=x.duplicate()
    peak=0.0
    contacts=0

func advance(target:PackedVector3Array,normals:PackedVector3Array,dt:float):
    var accel=(wind+Vector3.DOWN*gravity)*dt*dt
    for i in x.size():
        var old=x[i]
        x[i]+=(x[i]-last[i])*damping+accel*free_weight[i]
        last[i]=old
    for pass_id in 3:
        for j in range(0,edges.size(),2):
            var a=edges[j]
            var b=edges[j+1]
            var d=x[b]-x[a]
            var length=maxf(d.length(),.000001)
            var goal=target[a].distance_to(target[b])
            var correction=d*(stiffness*(length-goal)/length)
            x[a]+=correction
            x[b]-=correction
        for i in x.size():
            var f=free_weight[i]
            var d=(x[i]-target[i])*(.46+.5*f)
            var penetration=-d.dot(normals[i])-margin[i]
            if penetration>0:
                contacts+=1
                d+=normals[i]*penetration
            x[i]=target[i]+d.limit_length(.001+.048*f)
    for i in x.size():
        var d=x[i]-target[i]
        peak=maxf(peak,d.length())
        image.set_pixel(i,0,Color(d.x,d.y,d.z,1))
    tex.update(image)

