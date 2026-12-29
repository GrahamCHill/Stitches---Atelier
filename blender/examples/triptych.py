"""View the evaluated cloth three times without duplicating the solver."""
import bpy
from math import pi

def place(sc,turn,before,x,cut):
    turn.rotation_euler.z=0
    group=bpy.data.collections.new(cut+' | Source')
    sc.collection.children.link(group)
    for member in set(sc.objects)-before:
        group.objects.link(member)
        for parent in list(member.users_collection):
            if parent!=group:parent.objects.unlink(member)
    group.instance_offset=(x,0,0)
    for label,angle,level in [('Side',pi/2,-2.1),('Back',pi,-4.2)]:
        view=bpy.data.objects.new(cut+' | '+label,None)
        sc.collection.objects.link(view)
        view.instance_type='COLLECTION'
        view.instance_collection=group
        view.rotation_euler.z=angle
        view.location=(x,0,level)

def camera(sc,cam,sh,quick):
    cam.location.z=-1.16
    sc.render.resolution_x=1440 if quick else 1920
    sc.render.resolution_y=1728 if quick else 2304
    cam.data.ortho_scale=6.3
    sh.curvature_valley_factor=.83
    sc.display.render_aa='5'
    sc.view_settings.exposure=.58
