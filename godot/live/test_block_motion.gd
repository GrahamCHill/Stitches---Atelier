# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted

# Independent Skeleton3D input for the binding test. Dip, turn, jump and land.
static func pose(source: Skeleton3D, frame: float, stress=false):
    var u = frame/31.
    var crouch = pow(sin(2.*PI*u),2)
    var jump = maxf(0.,1.-pow((u-.5)/.16,2))
    var yaw = (1.45 if stress else .54)*sin(TAU*u)
    var h = source.get_bone_rest(0).origin.y
    source.set_bone_pose_position(0,source.get_bone_rest(0).origin+Vector3.UP*h*(jump*(.32 if stress else .15)-(.27 if stress else .074)*crouch))
    source.set_bone_pose_rotation(0,Quaternion(Vector3.UP,yaw))
    source.set_bone_pose_rotation(1,Quaternion(Vector3.RIGHT,(-.32 if stress else -.14)*crouch))
    for side in 2:
        var i = 3+side*5
        source.set_bone_pose_rotation(i,Quaternion(Vector3.RIGHT,(-.84 if stress else -.40)*crouch))
        source.set_bone_pose_rotation(i+1,Quaternion(Vector3.RIGHT,(1.68 if stress else .80)*crouch))
        source.set_bone_pose_rotation(i+2,Quaternion(Vector3.RIGHT,(-.84 if stress else -.4)*crouch))
        source.set_bone_pose_rotation(i+3,Quaternion(Vector3.RIGHT,(-.85 if stress else -.39)*crouch)*Quaternion(Vector3.BACK,(1-2*side)*((.72 if stress else .33)*jump-.10)))
        source.set_bone_pose_rotation(i+4,Quaternion(Vector3.RIGHT,(-.58 if stress else -.27)*crouch))
