# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree

func _init():
    var tri = PackedInt32Array([0,1,2])
    var empty = PackedInt32Array()
    var plane = PackedVector3Array([Vector3.ZERO,Vector3(.04,0,0),Vector3(0,.04,0)])
    var x = plane.duplicate()
    x.append(Vector3(.01,.01,.0002))
    var contacts = preload("res://fabric_contact.gd").new(4,tri)
    var solver = {"trim":0}
    contacts.project(x,plane,empty,tri,solver)
    var valid = is_equal_approx(x[3].z,.0011)
    x[3].z = -.0002
    contacts.project(x,plane,empty,tri,solver)
    valid = valid and is_equal_approx(x[3].z,.0011)
    var y = PackedVector3Array([Vector3(.01,.01,-.002)])
    contacts.project(y,plane,tri,empty,solver)
    if not valid or not is_equal_approx(y[0].z,.0025) or contacts.self_contacts!=2 or contacts.body_contacts!=1:
        push_error("Forced contact regression failed")
        quit(1)
        return
    if contacts.accelerated():
        var high = PackedVector3Array([Vector3(.01,.01,.03)])
        contacts.previous = high.duplicate()
        contacts.last_body = plane.duplicate()
        high[0].z = -.03
        var prior = contacts.swept_contacts
        contacts.project(high,plane,tri,empty,solver)
        if contacts.swept_contacts!=prior+1 or not is_equal_approx(high[0].z,.0025):
            push_error("Tunnelling regression failed")
            quit(1)
            return
        var blade = PackedVector3Array([Vector3(-.05,0,.03),Vector3(.05,0,.03),Vector3(0,.002,.05)])
        var barrier = PackedVector3Array([Vector3(0,-.05,0),Vector3(0,.05,0),Vector3(.002,0,-.05)])
        contacts.previous = blade.duplicate()
        contacts.last_body = barrier.duplicate()
        blade[0].z = -.03
        blade[1].z = -.03
        prior = contacts.swept_contacts
        contacts.project(blade,barrier,tri,tri,solver)
        if contacts.swept_contacts<=prior or blade[0].z+blade[1].z<=0:
            push_error("Swept edge regression failed")
            quit(1)
            return
        print("Swept contact passed including edge-only crossing")
    print("Forced contact tests passed")
    quit()
