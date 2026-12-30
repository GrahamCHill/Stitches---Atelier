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
    var grid := {}
    var bounds := AABB(x[0], Vector3.ZERO)
    for i in x.size():
        var cell := Vector3i((x[i]*GRID).floor())
        if not grid.has(cell): grid[cell] = []
        grid[cell].append(i)
        bounds = bounds.expand(x[i])
    bounds = bounds.grow(DEPTH)
    var before := x.duplicate()
    contacts(x,grid,bounds,body,skin,false)
    contacts(x,grid,bounds,x,cloth,true)
    for i in solver.trim:
        var correction := x[i]-before[i]
        if correction.length_squared()>0:
            solver.offset[i] += correction
            solver.velocity[i] = solver.velocity[i].slide(correction.normalized())
    previous = x.duplicate()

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
