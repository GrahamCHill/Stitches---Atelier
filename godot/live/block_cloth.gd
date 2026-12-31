# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

# Co-rotating cloth offsets. Adjacent vertices resist differential stretching.
var offset := PackedVector3Array()
var velocity := PackedVector3Array()
var last := PackedVector3Array()
var prior := PackedVector3Array()
var free := PackedFloat32Array()
var edges := PackedInt32Array()
var waist: float
var trim: int
var wind := Vector3.ZERO

func _init(track: Dictionary, cut: int, height: float):
    waist = .567*height
    trim = track.trim
    offset.resize(trim)
    velocity.resize(trim)
    for i in trim:
        var p: Vector3 = track.points[i]/height
        var f = 1.-smoothstep(.52,.78,p.y)
        if cut==2: f = .13*(1.-smoothstep(.26,.43,p.y))
        if cut==3: f = 1. if p.y<.567 else 0.
        if cut==1: f *= smoothstep(.01,.064,absf(p.x))
        free.append(f)
    var faces: PackedInt32Array = track.faces
    for j in range(0,faces.size(),3):
        for k in 3:
            var a = faces[j+k]
            var b = faces[j+(k+1)%3]
            if a<b and b<trim:
                edges.append(a)
                edges.append(b)

func reset():
    last.clear()
    prior.clear()
    offset.fill(Vector3.ZERO)
    velocity.fill(Vector3.ZERO)

func step(target: PackedVector3Array, dt: float) -> PackedVector3Array:
    if last.is_empty():
        last = target
        prior = target
    var x = target.duplicate()
    var accel = (wind+Vector3.DOWN*9.81)*dt*dt
    if ClassDB.class_exists("AtelierKernel"):
        var n=target.size()
        var buf=PackedInt32Array([n,-3,edges.size(),trim,0,0,0,0]).to_byte_array()
        for arr in [target,last,prior,x,offset,velocity,free,edges,PackedVector3Array([accel])]:
            buf.append_array(arr.to_byte_array())
        var data=ClassDB.class_call_static("AtelierKernel","compute",buf)
        var end=32+48*n
        offset=data.slice(end,end+12*trim).to_vector3_array()
        velocity=data.slice(end+12*trim,end+24*trim).to_vector3_array()
        prior=last
        last=target
        return data.slice(end-12*n,end).to_vector3_array()
    for i in trim:
        var inertia = (last[i]*2.-prior[i]-target[i]).limit_length(.04)
        velocity[i] = .71*velocity[i]-.33*offset[i]+free[i]*(.055*accel+.19*inertia)
        x[i] += offset[i]+velocity[i]
    for pass_id in 2:
        for j in range(0,edges.size(),2):
            var a = edges[j]
            var b = edges[j+1]
            var delta = x[b]-x[a]
            var corr = delta*(.29*(1.-target[a].distance_to(target[b])/maxf(.000001,delta.length())))
            x[a] += corr*free[a]
            x[b] -= corr*free[b]
    for i in trim:
        var d = (x[i]-target[i]).limit_length(.014*free[i])
        velocity[i] = d-offset[i]
        offset[i] = d
        x[i] = target[i]+d
    prior = last
    last = target
    return x

# World-space skirt state. last stores cloth, prior stores collision geometry.
func drape(x: PackedVector3Array,body: PackedVector3Array,skin: PackedInt32Array,
        track: Dictionary,dt: float) -> PackedVector3Array:
    if last.is_empty():
        last=x.duplicate()
        prior=body
    var accel=wind+Vector3.DOWN*9.81
    var rest: PackedVector3Array=track.points
    var n=x.size()
    if track.contact_native:
        var buf=PackedInt32Array([n,-4,track.faces.size(),skin.size(),body.size(),0,0,0]).to_byte_array()
        for arr in [x,rest,last,velocity,body,prior,skin,track.faces,
                    PackedVector3Array([accel]),PackedFloat32Array([waist,dt])]:
            buf.append_array(arr.to_byte_array())
        var result=ClassDB.class_call_static("AtelierKernel","compute",buf)
        track.contact.body_contacts+=result.decode_s32(20)
        track.contact.self_contacts+=result.decode_s32(24)
        track.contact.swept_contacts+=result.decode_s32(28)
        prior=body
        velocity=result.slice(32+36*n,32+48*n).to_vector3_array()
        return result.slice(32,32+12*n).to_vector3_array()
    # Portable fallback uses the scene's discrete fabric_contact projection.
    var h=dt/8
    var points=last.duplicate()
    for s in range(1,9):
        var old=points.duplicate()
        for i in n:
            if free[i]>0:
                points[i]+=velocity[i]*(pow(.963,160*h)*h)+accel*h*h
            else:
                points[i]=last[i].lerp(x[i],s/8.)
        for pass_id in 6:
            for k in range(0,edges.size(),2):
                var a=edges[k]
                var b=edges[k+1]
                if free[a]+free[b]<=0:continue
                var d=points[b]-points[a]
                var corr=d.normalized()*(d.length()-rest[a].distance_to(rest[b]))/(free[a]+free[b])
                points[a]+=corr*free[a]
                points[b]-=corr*free[b]
        for i in n:velocity[i]=(points[i]-old[i])/h
    return points
