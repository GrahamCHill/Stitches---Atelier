# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

var ids: PackedInt32Array
var weights: PackedVector3Array
var faces: PackedInt32Array
var reverse: PackedInt32Array
var colors := PackedColorArray()
var binding := PackedByteArray()

func _init(file: FileAccess):
    ids = file.get_buffer(file.get_32()).to_int32_array()
    weights = file.get_buffer(file.get_32()).to_vector3_array()
    faces = file.get_buffer(file.get_32()).to_int32_array()
    reverse = faces.duplicate()
    reverse.reverse()
    for v in file.get_buffer(file.get_32()).to_vector3_array():
        colors.append(Color(v.x,v.y,v.z).srgb_to_linear())
    binding = ids.to_byte_array()
    binding.append_array(weights.to_byte_array())

func deform(x: PackedVector3Array,native: bool) -> PackedVector3Array:
    var count = weights.size()
    if native:
        var buf = PackedInt32Array([x.size(),-1,count,0,0,0,0,0]).to_byte_array()
        buf.append_array(x.to_byte_array())
        buf.append_array(binding)
        var start = buf.size()
        buf.resize(start+12*count)
        var result = ClassDB.class_call_static("AtelierKernel","compute",buf)
        return result.slice(start).to_vector3_array()
    var out := PackedVector3Array()
    for i in count:
        var a = x[ids[3*i]]
        var e = x[ids[3*i+1]]-a
        var f = x[ids[3*i+2]]-a
        var w = weights[i]
        out.append(a+e*w.x+f*w.y+e.cross(f).normalized()*w.z)
    return out

func mesh(x: PackedVector3Array,native: bool):
    var verts = deform(x,native)
    var arrays = []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = verts
    arrays[Mesh.ARRAY_INDEX] = reverse
    arrays[Mesh.ARRAY_COLOR] = colors
    if native:
        arrays[Mesh.ARRAY_NORMAL] = preload("res://fabric_contact.gd").normals(verts,faces)
    else:
        var ns := PackedVector3Array()
        ns.resize(verts.size())
        for j in range(0,faces.size(),3):
            var a = faces[j]
            var b = faces[j+1]
            var c = faces[j+2]
            var n = (verts[b]-verts[a]).cross(verts[c]-verts[a])
            ns[a]+=n
            ns[b]+=n
            ns[c]+=n
        for i in ns.size(): ns[i]=ns[i].normalized()
        arrays[Mesh.ARRAY_NORMAL]=ns
    var result = ArrayMesh.new()
    result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return result
