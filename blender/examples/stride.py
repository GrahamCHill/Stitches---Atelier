"""Articulated movement study for the MakeHuman example meshes. Metres, Z up."""
import math, bpy
from math import sin, cos, pi
from mathutils import Quaternion, Vector
import sys, os
sys.path.insert(0, os.path.abspath("blender"))
from stitch import tools

V=Vector
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def load(name,build,strength,h):
    verts=[];faces=[];joints={}
    group=''
    for line in open('blender/assets/mannequin.obj'):
        if line.startswith('v '):verts.append(V(map(float,line.split()[1:4])))
        if line.startswith('g '):group=line.split()[1]
        if line.startswith('f '):
            ids=[int(a.split('/')[0])-1 for a in line.split()[1:]]
            if group=='body':faces.append(ids)
            elif group.startswith('joint-'):joints.setdefault(group[6:],set()).update(ids)
    count=max(map(max,faces))+1
    for target,w in [(name+'-young',1.),('universal-'+name.split('-')[1]+'-young-'+build,strength)]:
        for line in open('blender/assets/mannequin_shapes/'+target+'.target'):
            if line.startswith('#') or not line.strip():continue
            i,x,y,z=line.split()
            verts[int(i)]+=w*V((float(x),float(y),float(z)))
    low=min(p.y for p in verts[:count])
    k=h/(max(p.y for p in verts[:count])-low)
    verts=[k*V((x,-z,y-low)) for x,y,z in verts]
    j={key:sum((verts[i] for i in ids),V())/len(ids) for key,ids in joints.items()}
    return verts[:count],faces,j

def skeleton(ctx,body,h,j):
    arm=bpy.data.armatures.new('Stride')
    rig=bpy.data.objects.new('Stride',arm)
    ctx.collection.objects.link(rig)
    rig.location=body.location
    tools.activate(ctx,rig)
    bpy.ops.object.mode_set(mode='EDIT')
    rules=[('pelvis',None),('spine-2','pelvis'),('neck','spine-2')]
    for pre in ('l-','r-'):
        rules.extend([(pre+'upper-leg','pelvis'),(pre+'knee',pre+'upper-leg'),(pre+'ankle',pre+'knee'),
                      (pre+'shoulder','spine-2'),(pre+'elbow',pre+'shoulder')])
    for name,parent in rules:
        b=arm.edit_bones.new(name)
        b.head=j[name]
        b.tail=j[name]+.065*Y
        if parent:b.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={n:body.vertex_groups.new(name=n) for n,_ in rules}
    for v in body.data.vertices:
        x,y,z=v.co/h
        side='l-' if x>0 else 'r-'
        threshold=.083+.077*min(1,max(0,(.748-z)/.125))
        a=smooth((abs(x)-threshold)/.047)*smooth((z-.46)/.08)
        leg=smooth((.534-z)/.104)*smooth(abs(x)*40)
        spine=smooth((z-.52)/.155)
        head=smooth((z-.795)/.08)
        elbow=smooth(((v.co-j[side+'shoulder']).length-(j[side+'elbow']-j[side+'shoulder']).length)/(.074*h)+.5)
        knee=smooth((j[side+'knee'].z/h-z)/.082+.5)
        ankle=smooth((j[side+'ankle'].z/h-z)/.051+.6)
        trunk=1-a-leg
        for name,w in [('pelvis',trunk*(1-spine)),('spine-2',trunk*spine*(1-head)),('neck',trunk*spine*head),
                       (side+'shoulder',a*(1-elbow)),(side+'elbow',a*elbow),
                       (side+'upper-leg',leg*(1-knee)),(side+'knee',leg*knee*(1-ankle)),(side+'ankle',leg*ankle)]:
            if w>.0001:groups[name].add([v.index],w,'REPLACE')
    mod=body.modifiers.new('Stride','ARMATURE')
    mod.object=rig
    mod.use_deform_preserve_volume=True
    rig.hide_render=True
    rig.show_in_front=False
    rig.display_type='WIRE'
    return rig

def pose(rig,j,body,h,index,start,frames):
    # Foot contacts are separated by half a cycle. Phase zero is heel strike.
    def curve(phase,values):
        x=(phase%1)*len(values)
        i=int(x);t=x-i
        a,b,c,d=[values[(i+k)%len(values)] for k in (-1,0,1,2)]
        return .5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
    def direction(a,spread):
        return V((spread,-sin(a),-cos(a))).normalized()
    soles={}
    for side in ('l-','r-'):
        soles[side]=[v.co-j[side+'ankle'] for v in body.data.vertices if v.co.z<h*.048 and (v.co.x>0)==(side=='l-')]
    def swing(side,bone,end,d):
        v=j[side+end]-j[side+bone]
        return v.normalized().rotation_difference(d),v.length
    prev={}
    phase=.06*index
    for f in range(1,start+frames+1):
        time=(f-start)/20
        run=smooth((time-1.65)/.68)
        blend=smooth((f-1)/(start-4))
        if f>=start:phase+=(.91+.61*run)/20
        cycle=2*pi*phase
        roll=.04*sin(cycle)
        hip=Quaternion(Z,-.1*cos(cycle))@Quaternion(Y,roll)
        chest=Quaternion(Z,.14*cos(cycle))@Quaternion(X,.045+.20*run)@Quaternion(Y,-roll*.65)
        q={'pelvis':hip,'spine-2':hip.inverted()@chest,'neck':chest.inverted()@Quaternion(X,.08*run)}
        heights=[]
        for side,sign in [('l-',1),('r-',-1)]:
            p=phase+(.5 if sign<0 else 0)
            def value(w,r):return (curve(p,w)*(1-run)+curve(p,r)*run)*pi/180
            thigh=value([26,22,9,-6,-14,-4,17,28],[30,17,-5,-21,-9,23,46,41])
            bend=value([6,16,11,7,25,57,50,23],[18,35,36,39,73,99,83,47])
            pitch=value([-10,0,0,7,26,38,12,-3],[0,0,17,48,64,54,18,4])
            upper,L=swing(side,'upper-leg','knee',direction(thigh,sign*.016))
            lower,K=swing(side,'knee','ankle',direction(thigh-bend,sign*.012))
            foot=Quaternion(X,pitch)
            q[side+'upper-leg']=hip.inverted()@upper
            q[side+'knee']=upper.inverted()@lower
            q[side+'ankle']=lower.inverted()@foot
            ankle=j['pelvis']+hip@(j[side+'upper-leg']-j['pelvis'])+direction(thigh,sign*.016)*L+direction(thigh-bend,sign*.012)*K
            heights.append(ankle.z+min((foot@v).z for v in soles[side]))
            a=-.14-.39*run-(.31+.36*run)*cos(2*pi*p-.24)
            fore=a+.34+run*.98+.08*sin(2*pi*p)
            arm,_=swing(side,'shoulder','elbow',direction(a,sign*(.44 if index==3 else .33)))
            elbow,_=swing(side,'elbow','hand',direction(fore,sign*(.20 if index==3 else .09)))
            q[side+'shoulder']=chest.inverted()@arm
            q[side+'elbow']=arm.inverted()@elbow
        rise=-min(heights)+run*.034*max(0,-cos(2*cycle-.85))
        root=rig.pose.bones['pelvis']
        root.location=blend*V((.022*sin(cycle),0,rise))
        root.keyframe_insert('location',frame=f)
        for name,rot in q.items():
            b=rig.pose.bones[name]
            rot=Quaternion().slerp(rot,blend)
            if name in prev and prev[name].dot(rot)<0:rot.negate()
            b.rotation_quaternion=rot
            prev[name]=rot
            b.keyframe_insert('rotation_quaternion',frame=f)

def footwear(ctx,body,rig,j,h):
    from stitch import create
    from stitch.textiles import mat
    for side in ['l-','r-']:
        ankle=j[side+'ankle']
        foot=[v.co for v in body.data.vertices if (v.co.x>0)==(side=='l-') and v.co.z<h*.046]
        front=min(v.y for v in foot)-.019
        back=max(v.y for v in foot)+.014
        mid=(front+back)*.5
        radius=(back-front)*.5
        x=sum(v.x for v in foot)/len(foot)
        width=max(abs(v.x-x) for v in foot)+.009
        verts=[];faces=[]
        def curve(t):return math.copysign(abs(t)**.72,t)
        for i,(z,w,d,shift) in enumerate([(-.015,.91,.97,0),(-.011,1,1,0),(.012,1,1,0),(.016,.96,.99,0),(.042,.94,.985,0),(.058,.9,.92,.05),(.078,.79,.67,.26),(.115,.72,.44,.48),(.12,.68,.41,.48),(.115,.56,.36,.48)]):
            for k in range(32):
                a=2*pi*k/32
                t=curve(sin(a))
                y=mid+radius*(t*d+shift)
                u=x+(ankle.x-x)*min(1,max(0,(y-mid)/radius*1.6))
                verts.append((u+width*curve(cos(a))*w*(1-.12*t),y,z+.012*max(0,-t)**5))
                if i:
                    m=(i-1)*32+k
                    n=(i-1)*32+(k+1)%32
                    faces.append((m,n,n+32,m+32))
        faces.append(tuple(reversed(range(32))))
        ob=create(ctx,'Runner',verts,faces,body.location)
        ob.data.materials.append(mat('Suede',(.044,.052,.066)))
        ob.data.materials.append(mat('Rubber',(.54,.51,.43)))
        for p in ob.data.polygons:
            p.material_index=int(p.index<96)
            p.use_smooth=True
        ob.vertex_groups.new(name=side+'ankle').add(list(range(len(verts))),1,'REPLACE')
        ob.modifiers.new('Stride','ARMATURE').object=rig
        ob.parent=body
        ob.location=(0,0,0)

