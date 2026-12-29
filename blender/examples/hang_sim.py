import os,sys,bpy,math,json
from mathutils import Vector
from math import sin,cos,pi,exp
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
scene=ctx.scene
s=scene.stitch
s.style='TEE'
s.density=40
s.folds=.22
s.angle=.85
for a in ('DRAFT','SEW'):
    bpy.ops.stitch.build(action=a)
obj=ctx.object
n=s.density
rows=round(71*n/52)
mesh=obj.data
arm=round(19*rows/71)
end=2*(n+1)*(rows+1)-2*(rows-arm+1)-2*(n//2-round(n*.15)+1)
pin=obj.vertex_groups['Anchors']
pin.remove(list(range(len(mesh.vertices))))
rest=[]
for v in mesh.vertices:
    x,y,z=v.co
    if v.index<end:
        side=-1 if v.index<(rows+1)*(n+1) else 1
        if side<0:
            row,col=divmod(v.index,n+1)
            u=2*col/n-1
        else:
            k=v.index-(rows+1)*(n+1)
            if k<(rows-arm+1)*(n-1):
                row,col=divmod(k,n-1)
                u=2*(col+1)/n-1
            elif k<(rows-arm+1)*(n-1)+(arm-1)*(n+1):
                row,col=divmod(k-(rows-arm+1)*(n-1),n+1)
                row+=rows-arm+1
                u=2*col/n-1
            else:
                row=rows
                u=(k-end+(rows+1)*(n+1)+round(n*.15))/ (n/2)
        lift=max(0,(row-rows+arm)/arm)
        a=abs(u)
        depth=(.065-.047*lift)*max(0,1-a**4)**.52
        fold=(.013*sin(13*u+.9*sin(6*z))+.007*cos(24*u+3*z+.3*side))*(1-lift)*(1-a**4)
        xx=u*(.287-.026*lift)
        yy=side*(depth+fold+.055*a**4*sin(lift*pi))
        zz=z-.040*a*lift-.009*sin(4*u+1)*max(0,-z*3)
        if row==rows and abs(u)>=.299:
            yy=0
            zz=.442-.265*abs(xx)-.041*max(0,a-.68)
            if a<.81:
                pin.add([v.index],1,'REPLACE')
        if row==rows and abs(u)<.299:
            yy=side*.026*math.sqrt(max(0,1-(u/.30)**2))
            zz-=.013
        v.co=(xx,yy,zz)
        rest.append([u*.31,0,-.27+.71*row/rows])
    else:
        step=max(5,round(.235*n/.52))
        slot,local=divmod(v.index-end,step*2*arm)
        j,i=divmod(local,2*arm)
        t=(j+1)/step
        b=i*pi/arm
        xx=.275+.138*t-.066*t*cos(b)
        yy=-.063*sin(b)
        zz=.299-.211*t-.063*cos(b)
        v.co=((2*slot-1)*xx,yy,zz)
        rest.append([.10*b,1,.25-.235*t])
mesh.update()
cloth=obj.modifiers[0]
cloth.settings.quality=6
cloth.settings.mass=.16
cloth.settings.tension_stiffness=35
cloth.settings.compression_stiffness=30
cloth.settings.shear_stiffness=20
cloth.settings.bending_stiffness=.38
cloth.settings.air_damping=3
cloth.collision_settings.self_distance_min=.0025
cloth.collision_settings.self_friction=3
print(n,rows,arm,end,len(mesh.vertices),flush=True)
for frame in range(1,25):
    scene.frame_set(frame)
    e=obj.evaluated_get(ctx.evaluated_depsgraph_get())
    if frame in [1,8,16,24]:
        print(frame,e.dimensions[:],flush=True)
        json.dump(dict(pts=[list(v.co) for v in e.data.vertices],faces=[list(f.vertices) for f in mesh.polygons],uv=[list(d.uv) for d in mesh.uv_layers.active.data],rest=rest,n=n,rows=rows,end=end),open('hang%d.json'%frame,'w'))
