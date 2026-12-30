# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

# Per-pouch critically damped floor spring. Lengths in metres, load in kg.
var sag := 0.0
var speed := 0.0
var previous := Vector3.ZERO
var velocity := Vector3.ZERO
var item: Node3D
var kg := 0.0
var radius := 0.0

func insert(prop: Node3D, mass_kg: float, bounding_radius: float) -> bool:
    if item != null or prop == null or mass_kg <= 0 or mass_kg > 1 or bounding_radius <= 0 or bounding_radius > .007:
        return false
    item = prop
    kg = mass_kg
    radius = bounding_radius
    return true

func take() -> Node3D:
    var prop = item
    item = null
    kg = 0
    radius = 0
    return prop

func solve(x: PackedVector3Array, start: int, scale: float, dt: float):
    var anchor = x[start+175]
    var up = (x[start+214]-anchor).normalized()
    var v: Vector3 = Vector3.ZERO if previous == Vector3.ZERO else (anchor-previous)/dt
    var force = clampf((Vector3.UP*9.81+(v-velocity)/dt).dot(up), 0, 19)
    previous = anchor
    velocity = v
    var goal = minf(.016, kg*force/550.)
    for i in 5:
        speed += ((goal-sag)*625.-speed*50.)*dt/5
        sag += speed*dt/5
    var center := Vector3.ZERO
    for j in 13:
        for i in 13:
            var k = start+j*13+i
            var normal = (x[k]-x[k+169]).normalized()
            var blend = exp(-pow((i-6.)/4.,2)-pow(j/5.,2))
            x[k] += blend*(normal*(2*radius+sag*.65)-up*sag)*scale
            if i == 6 and j == 1:
                center = (x[k]+x[k+169])*.5
    if is_instance_valid(item):
        item.position = center
    return center
