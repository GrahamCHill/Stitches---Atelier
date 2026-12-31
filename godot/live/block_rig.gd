# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

const NAMES = ["pelvis","spine-2","neck","l-upper-leg","l-knee","l-ankle","l-shoulder","l-elbow",
    "r-upper-leg","r-knee","r-ankle","r-shoulder","r-elbow"]
const PARENT = [-1,0,1,0,3,4,1,6,0,8,9,1,11]
var joints: PackedVector3Array
var rig: Skeleton3D
var bones := PackedInt32Array()
var inverse: Array[Transform3D] = []
var pose: Array[Transform3D] = []
var height: float
var palette := PackedByteArray()

func _init(parent: Node, points: PackedVector3Array, h: float):
    height = h
    joints = points
    var demo = Skeleton3D.new()
    parent.add_child(demo)
    for i in NAMES.size():
        demo.add_bone(NAMES[i])
        var t = joints[i]
        if i>0:
            demo.set_bone_parent(i,PARENT[i])
            t -= joints[PARENT[i]]
        demo.set_bone_rest(i,Transform3D(Basis.IDENTITY,t))
    demo.reset_bone_poses()
    bind(demo)

# Use matching bone names or a dictionary from NAMES to the game's bone names.
# The input rig and garment must share the same rest pose, scale and axes.
func bind(source: Skeleton3D, mapping: Dictionary = {}) -> bool:
    var ids := PackedInt32Array()
    for key in NAMES:
        var i = source.find_bone(mapping.get(key,key))
        if i<0: return false
        ids.append(i)
    bones = ids
    rig = source
    inverse.clear()
    for i in bones:
        inverse.append(rig.get_bone_global_rest(i).affine_inverse())
    return true

func sample():
    pose.clear()
    for i in bones.size():
        pose.append(rig.get_bone_global_pose(bones[i])*inverse[i])
    var matrices=PackedFloat32Array()
    for m in pose:
        var b=m.basis
        var t=m.origin
        matrices.append_array(PackedFloat32Array([b.x.x,b.y.x,b.z.x,t.x,b.x.y,b.y.y,b.z.y,t.y,b.x.z,b.y.z,b.z.z,t.z,0,0,0,1]))
    palette=matrices.to_byte_array()

# Procedural preview. No pose tables. All four bodies use the same local rotations.
func animate(time: float):
    var run = smoothstep(1.75,2.55,time)
    var t = TAU*(.9*time+.58*maxf(time-2.15,0))
    var stride = (.32+.19*run)*sin(t)
    var bob = (.015+.034*run)*pow(cos(t),2)
    rig.set_bone_pose_position(0,joints[0]+Vector3.UP*(bob-.012)*height/1.81)
    rig.set_bone_pose_rotation(0,Quaternion(Vector3.UP,.085*sin(t)))
    rig.set_bone_pose_rotation(1,Quaternion(Vector3.UP,-.16*sin(t))*Quaternion(Vector3.RIGHT,-.035-.11*run))
    rig.set_bone_pose_rotation(2,Quaternion(Vector3.RIGHT,.025+.08*run))
    for j in 2:
        var s = 1.-2.*j
        var k = 3+5*j
        var bend = .10+(.57+.47*run)*pow(maxf(0,cos(t)*s),2)
        rig.set_bone_pose_rotation(k,Quaternion(Vector3.RIGHT,-s*stride-.06))
        rig.set_bone_pose_rotation(k+1,Quaternion(Vector3.RIGHT,bend))
        rig.set_bone_pose_rotation(k+2,Quaternion(Vector3.RIGHT,s*stride*.38+.05-bend*.23))
        rig.set_bone_pose_rotation(k+3,Quaternion(Vector3.RIGHT,s*stride)*Quaternion(Vector3.BACK,-s*(.21+.055*run)))
        rig.set_bone_pose_rotation(k+4,Quaternion(Vector3.RIGHT,-.22-.43*run))

func prepare(track: Dictionary, dress: bool):
    var ids := PackedInt32Array()
    var weights := PackedFloat32Array()
    var ends := PackedInt32Array()
    for i in track.count:
        var v: Vector3 = track.points[i]
        var p = v/height
        var k = 3 if p.x>0 else 8
        var threshold = .073+.035*clampf((.76-p.y)/.18,0,1)
        var arm = smoothstep(threshold,threshold+.098,absf(p.x))*smoothstep(.47,.61,p.y)
        # Distal hands can sit below the waist in the bind pose.
        arm = maxf(arm,smoothstep(.185,.22,absf(p.x))*smoothstep(.365,.435,p.y))
        var leg = (1.-smoothstep(.43,.534,p.y))*lerpf(1.,smoothstep(0,.023,absf(p.x)),smoothstep(.34,.435,p.y))
        if dress and p.y<.57:
            arm = 0.
            leg = 0.
        var spine = smoothstep(.52,.675,p.y)
        var head = smoothstep(.795,.875,p.y)
        var elbow = smoothstep(-.08,.08,(v.distance_to(joints[k+3])-joints[k+4].distance_to(joints[k+3]))/height)
        var knee = smoothstep(-.105,.105,joints[k+1].y/height-p.y)
        var ankle = smoothstep(-.028,.063,joints[k+2].y/height-p.y)
        leg *= 1.-arm
        var trunk = maxf(0.,1.-arm-leg)
        var w = [trunk*(1-spine),trunk*spine*(1-head),trunk*spine*head,
            leg*(1-knee),leg*knee*(1-ankle),leg*knee*ankle,arm*(1-elbow),arm*elbow]
        var total = trunk+leg+arm
        for j in 8:
            if w[j]>0:
                ids.append(j if j<3 else k+j-3)
                weights.append(w[j]/total)
        ends.append(ids.size())
    track.ids = ids
    track.weights = weights
    track.ends = ends
    if track.get("contact_native",false):
        var sparse = PackedByteArray()
        sparse.resize(12*ids.size())
        var offset = 0
        for i in ends.size():
            while offset<ends[i]:
                sparse.encode_s32(offset*12,i)
                sparse.encode_s32(offset*12+4,ids[offset])
                sparse.encode_float(offset*12+8,weights[offset])
                offset+=1
        # Rest geometry and influences are immutable for this track. Change
        # only the transform palette between solves, retaining the output span.
        var buf=PackedInt32Array([track.points.size(),-2,ids.size(),0,0,0,0,0]).to_byte_array()
        buf.append_array(track.points.to_byte_array())
        buf.append_array(sparse)
        track.palette_start=buf.size()
        buf.resize(buf.size()+13*64+12*track.points.size())
        track.skin_buffer=buf

func skin(track: Dictionary, measure_floor=false) -> PackedVector3Array:
    var out := PackedVector3Array()
    var points: PackedVector3Array = track.points
    var ids: PackedInt32Array = track.ids
    var weights: PackedFloat32Array = track.weights
    var ends: PackedInt32Array = track.ends
    var j := 0
    if track.has("skin_buffer"):
        var buf: PackedByteArray=track.skin_buffer
        track.skin_buffer=null
        buf.encode_s32(12,int(measure_floor))
        var start: int=track.palette_start
        if track.get("dynamic_rest",false):
            # Button seating updates rest points without changing influences.
            var influences=buf.slice(32+12*points.size(),start)
            buf.resize(32)
            buf.append_array(points.to_byte_array())
            buf.append_array(influences)
        else:
            buf.resize(start)
        buf.append_array(palette)
        buf.resize(start+13*64+12*points.size())
        var result: PackedByteArray=ClassDB.class_call_static("AtelierKernel","compute",buf)
        track.skin_buffer=buf
        track.floor_y=result.decode_float(16) if measure_floor and result.decode_s32(20)==1 else INF
        out=result.slice(start+13*64).to_vector3_array()
    else:
        out.resize(points.size())
        for i in points.size():
            var v := Vector3.ZERO
            while j<ends[i]:
                v += (pose[ids[j]]*points[i])*weights[j]
                j += 1
            out[i] = v
    return out
