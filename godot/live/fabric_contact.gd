# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

# Vertex/triangle contacts in metres. Grid contains the cloth queries, so
# triangles spanning several cells cannot fall between sample locations.
const GRID := 32.0
const BODY := .0025
const SELF := .0011
const DEPTH := .005
var rigid_start: int
var previous := PackedVector3Array()
var last_body := PackedVector3Array()
var swept_contacts := 0

static func accelerated():
    if ClassDB.class_exists("AtelierKernel"): return true
    if FileAccess.file_exists("res://atelier.gdextension"):
        GDExtensionManager.load_extension("res://atelier.gdextension")
    return ClassDB.class_exists("AtelierKernel")

static func normals(x: PackedVector3Array, faces: PackedInt32Array) -> PackedVector3Array:
    var buf = PackedInt32Array([x.size(),0,faces.size(),0,0,0,0,0]).to_byte_array()
    buf.append_array(x.to_byte_array())
    buf.resize(buf.size()+x.size()*12)
    buf.append_array(faces.to_byte_array())
    var output = ClassDB.class_call_static("AtelierKernel","compute",buf)
    return output.slice(32+12*x.size(),32+24*x.size()).to_vector3_array()

var body_contacts := 0
var self_contacts := 0
var adjacency: Array[Dictionary] = []

func _init(count: int, faces: PackedInt32Array, hardware: int = -1):
    rigid_start = count if hardware<0 else hardware
    for i in count: adjacency.append({})
    for k in range(0,faces.size(),3):
        for j in 3:
            var a := faces[k+j]
            var b := faces[k+(j+1)%3]
            adjacency[a][b] = true
            adjacency[b][a] = true

func project(x: PackedVector3Array, body: PackedVector3Array, skin: PackedInt32Array,
        cloth: PackedInt32Array, solver):
    var before := x.duplicate()
    if accelerated():
        var buf = PackedInt32Array([x.size(),body.size(),cloth.size(),skin.size(),mini(rigid_start,x.size()),0,0,0]).to_byte_array()
        var valid = previous.size()==x.size() and last_body.size()==body.size()
        for array in [x, previous if valid else x, body, last_body if valid else body, cloth, skin]:
            buf.append_array(array.to_byte_array())
        var result = ClassDB.class_call_static("AtelierKernel","compute",buf)
        body_contacts += result.decode_s32(20)
        self_contacts += result.decode_s32(24)
        swept_contacts += result.decode_s32(28)
        if result.decode_s32(20)+result.decode_s32(24)>0:
            var fixed = result.slice(32,32+12*x.size()).to_vector3_array()
            for i in x.size(): x[i] = fixed[i]
        previous = x.duplicate()
        last_body = body.duplicate()
        if before!=x: feedback(solver,x,before)
        return
    var grid := {}
    var bounds := AABB(x[0], Vector3.ZERO)
    for i in x.size():
        var cell := Vector3i((x[i]*GRID).floor())
        if not grid.has(cell): grid[cell] = []
        grid[cell].append(i)
        bounds = bounds.expand(x[i])
    bounds = bounds.grow(DEPTH)
    contacts(x,grid,bounds,body,skin,false)
    contacts(x,grid,bounds,x,cloth,true)
    feedback(solver,x,before)
    previous = x.duplicate()

func feedback(solver,x: PackedVector3Array,before: PackedVector3Array):
    for i in solver.trim:
        var correction := x[i]-before[i]
        if correction.length_squared()>0:
            solver.offset[i] += correction
            solver.velocity[i] = solver.velocity[i].slide(correction.normalized())

func contacts(x: PackedVector3Array, grid: Dictionary, bounds: AABB,
        surface: PackedVector3Array, faces: PackedInt32Array, same: bool):
    var gap := SELF if same else BODY
    var padding := Vector3.ONE*(SELF if same else DEPTH)
    var corrections := PackedVector3Array()
    corrections.resize(x.size())
    for k in range(0,faces.size(),3):
        var i := faces[k]
        # Button rims have a separate contact solve in jacket_target.
        if same and i>=rigid_start: continue
        var j := faces[k+1]
        var l := faces[k+2]
        var a := surface[i]
        var b := surface[j]
        var c := surface[l]
        var low := a.min(b).min(c)
        var high := a.max(b).max(c)
        if not bounds.intersects(AABB(low-padding,high-low+2*padding)): continue
        var lo := Vector3i(((low-padding)*GRID).floor())
        var hi := Vector3i(((high+padding)*GRID).floor())
        var e := b-a
        var f := c-a
        var n := e.cross(f).normalized()
        if n.is_zero_approx(): continue
        for u in range(lo.x,hi.x+1):
            for v in range(lo.y,hi.y+1):
                for w in range(lo.z,hi.z+1):
                    var key := Vector3i(u,v,w)
                    if not grid.has(key): continue
                    for id: int in grid[key]:
                        if same and (id>=rigid_start or id==i or id==j or id==l or adjacency[id].has(i) or adjacency[id].has(j) or adjacency[id].has(l)): continue
                        var p := x[id]-a
                        var d := n.dot(p)
                        if d>=gap or d<(-SELF if same else -DEPTH): continue
                        if e.cross(p).dot(n)<0 or p.cross(f).dot(n)<0 or (f-e).cross(p-e).dot(n)<0: continue
                        var side := 1.
                        if same:
                            side = signf(d)
                            if previous.size()==x.size():
                                var normal := (previous[j]-previous[i]).cross(previous[l]-previous[i])
                                side = signf(normal.dot(previous[id]-previous[i]))
                            if side==0: side = 1.
                            self_contacts += 1
                        else:
                            body_contacts += 1
                        var delta := n*(side*gap-d)
                        if delta.length_squared()>corrections[id].length_squared():
                            corrections[id] = delta
    for id in x.size(): x[id] += corrections[id]
