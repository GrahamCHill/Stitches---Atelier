# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

# Measure both side seams independently. Bind height bands once in the
# standing pose so a passing hand cannot inflate the skirt.
var body_ids := PackedInt32Array()
var cloth_ids := PackedInt32Array()
var bands := PackedInt32Array()
var rows := PackedFloat32Array()
var scale: float

func _init(body, cloth, height):
    scale = height/1.81
    for group in 2:
        var track = [body,cloth][group]
        for i in track.count:
            var p: Vector3 = track.points[i]
            var row = (.715*height-p.y)/(.03*scale)
            if absf(p.x) > .32*scale or row<4 or row>=24: continue
            if group==0:
                body_ids.append(i)
                bands.append(int(row))
            elif row>7 and row<23:
                cloth_ids.append(i)
                rows.append(row-.5)

func apply(x: PackedVector3Array, body: PackedVector3Array):
    for side in [-1.,1.]:
        var edge := PackedFloat32Array()
        edge.resize(24)
        for j in body_ids.size():
            var k = bands[j]
            edge[k] = maxf(edge[k],side*body[body_ids[j]].x)
        var profile := edge.duplicate()
        for k in range(6,23):
            profile[k] = (.25*edge[k-1]+.5*edge[k]+.25*edge[k+1])
        for j in cloth_ids.size():
            var i = cloth_ids[j]
            var u = rows[j]
            var k = int(u)
            var hip = lerpf(profile[k],profile[k+1],u-k)
            if hip<.07*scale: continue
            var drop = (u+.5)*.03
            var ease = scale*(.012+.027*smoothstep(.32,.62,drop))
            var blend = smoothstep(.21,.29,drop)*(1.-smoothstep(.46,.69,drop))
            var excess = side*x[i].x-hip-ease
            if excess>0:
                x[i].x -= side*blend*excess*.94
