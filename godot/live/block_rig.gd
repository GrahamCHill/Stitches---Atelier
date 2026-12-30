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
    var skirt := PackedInt32Array()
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
            skirt.append(i)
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
    track.skirt = skirt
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
        track.sparse=sparse

func skin(track: Dictionary) -> PackedVector3Array:
    var out := PackedVector3Array()
    var points: PackedVector3Array = track.points
    var ids: PackedInt32Array = track.ids
    var weights: PackedFloat32Array = track.weights
    var ends: PackedInt32Array = track.ends
    var j := 0
    if track.has("sparse"):
        var buf=PackedInt32Array([points.size(),-2,ids.size(),0,0,0,0,0]).to_byte_array()
        buf.append_array(points.to_byte_array())
        buf.append_array(track.sparse)
        var matrices=PackedFloat32Array()
        for m in pose:
            var b=m.basis
            var t=m.origin
            matrices.append_array(PackedFloat32Array([b.x.x,b.y.x,b.z.x,t.x,b.x.y,b.y.y,b.z.y,t.y,b.x.z,b.y.z,b.z.z,t.z,0,0,0,1]))
        buf.append_array(matrices.to_byte_array())
        var start=buf.size()
        buf.resize(start+12*points.size())
        var result=ClassDB.class_call_static("AtelierKernel","compute",buf)
        out=result.slice(start).to_vector3_array()
    else:
        out.resize(points.size())
        for i in points.size():
            var v := Vector3.ZERO
            while j<ends[i]:
                v += (pose[ids[j]]*points[i])*weights[j]
                j += 1
            out[i] = v
    # The skirt spans both legs. Expand the front and rear only by the
    # advancing and retreating thigh displacements in pelvis space.
    if track.skirt.size():
        var inv = pose[0].affine_inverse()
        var a = inv*pose[3]
        var b = inv*pose[8]
        var bend=smoothstep(.12,.54,minf(a.basis.z.y,b.basis.z.y))
        for i in track.skirt:
            var p = points[i]
            var center = Vector3(0,p.y-.013*height,joints[0].z)
            var l = (a*center-center).z
            var r = (b*center-center).z
            var d = smoothstep(.0,.048,(joints[0].y-p.y)/height+.045)
            var front = smoothstep(-.045,.045,(p.z-joints[0].z)/height)
            var swing = lerpf(minf(0,minf(l,r)),maxf(0,maxf(l,r)),front)
            var carry=maxf(0,minf(l,r))*bend
            var drop=smoothstep(.015,.21,(joints[0].y-p.y)/height)
            var forward=swing*1.32+carry*(.43*drop*(1.-front)-.24*front)
            var lift=.23*absf(swing)+carry*(.16*front+.035*drop)
            out[i] += pose[0].basis*Vector3(0,lift,forward)*d
    return out
