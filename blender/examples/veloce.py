# SPDX-License-Identifier: GPL-3.0-or-later
"""Veloce 01. Build an editable studio look and render its product plates."""
import bpy,sys,math
from pathlib import Path
from math import sin,cos,pi,exp,sqrt,copysign
from mathutils import Vector as V
from mathutils import Euler
if not bpy.app.background:raise RuntimeError('Use Blender background mode')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
out=Path(__file__).resolve().parents[2]/'artifacts'/'Veloce'
out.mkdir(exist_ok=True,parents=True)
def group(name):
    global col
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
def material(name,rgb,rough=.54,metal=0,scale=0,strength=.24,sheen=.0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Sheen Weight'].default_value=sheen
    if scale:
        tex=nodes.new('ShaderNodeTexCoord')
        tex.location=(-810,50)
        noise=nodes.new('ShaderNodeTexNoise')
        noise.location=(-600,10)
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=2
        link(tex.outputs['Object'],noise.inputs['Vector'])
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-290,-175)
        bump.inputs['Strength'].default_value=strength
        bump.inputs['Distance'].default_value=.0006
        link(noise.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],bs.inputs['Normal'])
        ramp=nodes.new('ShaderNodeValToRGB')
        ramp.location=(-320,165)
        for e,q in zip(ramp.color_ramp.elements,[.56,1.39]):
            e.color=(*(x*q for x in rgb),1)
        link(noise.outputs['Fac'],ramp.inputs['Fac'])
        link(ramp.outputs[0],bs.inputs['Base Color'])
    return mat
red=material('Amarena • satin twill',(.17,.011,.021),.56,0,1530,.31,.075)
rib=material('Garnet • knit',(.102,.006,.015),.67,0,1100,.44,.12)
gold=material('Brushed champagne',(.69,.365,.109),.28,.94)
ecru=material('Ecru • braid',(.825,.688,.465),.62,0,1620,.4,.16)
thread=material('Flax stitch',(.67,.469,.25),.69)
navy=material('Carbon • wool gabardine',(.056,.048,.041),.68,0,1360,.37,.13)
seam=material('Tailor seam',(.012,.014,.018),.63)
leather=material('Porcelain • tumbled calf',(.81,.737,.587),.42,0,825,.27)
wine=material('Oxblood • leather',(.097,.028,.013),.34,0,790,.22)
sand=material('Biscuit • split suede',(.344,.226,.134),.79,0,1340,.55,.26)
sole=material('Natural rubber',(.245,.102,.034),.63,0,1100,.3)
cream=material('Chalk rubber',(.662,.574,.404),.59,0,720,.25)
black=material('Shadow',(.006,.004,.003),.84)
bg=material('Atelier sand',(.55,.501,.436),.82)
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def obj(name,data,mat):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    data.materials.append(mat)
    return o
def seq(a,b,n):
    return [a+(b-a)*i/n for i in range(n+1)]
def loft(name,rows,mat,loop=True,thick=0,sub=0,flip=False):
    n=len(rows[0])
    faces=[]
    for j in range(len(rows)-1):
        for i in range(n if loop else n-1):
            a=j*n+i
            b=j*n+(i+1)%n
            face=(a,b,b+n,a+n)
            faces.append(face[::-1] if flip else face)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for r in rows for v in r],[],faces)
    mesh.update()
    for p in mesh.polygons:p.use_smooth=True
    o=obj(name,mesh,mat)
    if sub:
        m=o.modifiers.new('Tailored smoothing','SUBSURF')
        m.levels=m.render_levels=sub
    if thick:
        m=o.modifiers.new('Turned edge','SOLIDIFY')
        m.thickness=thick
        m.offset=-1
        m=o.modifiers.new('Rolled rim','BEVEL')
        m.width=thick*.35
        m.segments=2
    return o
def lines(name,paths,r,mat):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=r
    curve.bevel_resolution=2
    curve.use_fill_caps=True
    for path in paths:
        line=curve.splines.new('POLY')
        line.points.add(len(path)-1)
        for p,v in zip(line.points,path):p.co=(*v,1)
    return obj(name,curve,mat)
def line(name,path,r,mat):
    return lines(name,[path],r,mat)
def stitch(name,path,mat=thread,r=.00036):
    pieces=[]
    for a,b in zip(path,path[1:]):
        n=max(1,round((a-b).length/.004))
        pieces.extend([[a.lerp(b,k/n),a.lerp(b,(k+.68)/n)] for k in range(n)])
    return lines(name,pieces,r,mat)
def box(name,p,size,mat,bevel=.001,rot=0):
    x,y,z=[s/2 for s in size]
    data=bpy.data.meshes.new(name)
    data.from_pydata([(a,b,c) for c in (-z,z) for a,b in ((-x,-y),(x,-y),(x,y),(-x,y))],[],
                     [(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,4+(j+1)%4,4+j) for j in range(4)])
    o=obj(name,data,mat)
    o.location=p
    o.rotation_euler.z=rot
    if bevel:
        m=o.modifiers.new('Soft edge','BEVEL')
        m.width=bevel
        m.segments=3
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def ring(n=96):return [2*pi*i/n for i in range(n)]
def profile(table,t):
    for j in range(len(table)-1):
        a,b=table[j:j+2]
        if t<=b[0]:break
    u=min(1,max(0,(t-a[0])/(b[0]-a[0])))
    p,q=table[max(0,j-1)],table[min(len(table)-1,j+2)]
    return [v*(1-u)+w*u+u*(1-u)*((1-u)*((w-x)*.5-w+v)+u*(w-v-(y-v)*.5))
            for x,v,w,y in zip(p[1:],a[1:],b[1:],q[1:])]
def sp(v,n=.86):return copysign(abs(v)**n,v)
def wave(v):return exp(-v*v)
group('01   /   Soundings • coastal field shirt')
canvas=material('Petrol • washed canvas',(.009,.034,.043),.79,0,1370,.49,.085)
cord=material('Umber • corduroy',(.078,.027,.011),.84,0,1150,.38,.14)
tonal=material('Topstitch • faded teal',(.075,.137,.132),.73)
table=[(.932,.214,.162),(1.02,.209,.16),(1.17,.19,.14),(1.31,.196,.144),(1.43,.206,.146),(1.51,.174,.114),(1.545,.112,.09),(1.562,.084,.071)]
def chest(a,z,d=0):
    w,h=profile(table,z)
    f=(.005*sin(12*a+9*z)+.003*sin(19*a+2*z))*wave((z-1.137)/.21)
    f+=.004*sin(75*z+6*sin(a*4))*wave((z-1.16)/.072)*abs(sin(a))**2
    f+=.006*sin(65*z+9*abs(sin(a)))*wave((z-1.32)/.09)*abs(sin(a))**3
    f*=min(1,abs(sin(a))*5)
    return V(((w+d+f)*sin(a),-(h+d+f)*cos(a),z+.005*sin(a*3)*wave((z-.94)/.09)))
def front(x,z,d=0):
    return chest(math.asin(x/profile(table,z)[0]),z,d)
# Sew the sleeves directly into the side openings. Both sides share
# vertex indices along the entire armscye, including the underarm.
zs=seq(.932,1.306,36)[:-1]+seq(1.306,1.525,20)[:-1]+seq(1.525,1.562,6)
verts=[chest(a,z) for z in zs for a in ring(96)]
faces=[]
def bridge(first,last,skip=(),flip=False):
    for i in range(len(first)):
        if i in skip:continue
        j=(i+1)%len(first)
        f=(first[i],first[j],last[j],last[i])
        faces.append(f[::-1] if flip else f)
for j in range(len(zs)-1):
    bridge(range(j*96,j*96+96),range(j*96+96,j*96+192),
           list(range(14,34))+list(range(62,82)) if 36<=j<56 else ())
for side in [-1,1]:
    def arm(a,t,d=0):
        cx,z,r=profile([(0,.181,1.412,.107),(.1,.210,1.39,.089),(.25,.241,1.308,.076),(.5,.281,1.18,.069),(.68,.305,1.095,.064),(.88,.332,.996,.056),(1,.345,.938,.052)],t)
        r+=.0045*sin(54*t+3*cos(a)+sin(a*2))*wave((t-.58)/.125)+.002*sin(a*7+t*11)
        r+=.004*sin(t*91+2*sin(3*a))*wave((t-.83)/.06)
        return V((side*(cx+(r+d)*sin(a)*.965),-.084*t*t-(r+d)*cos(a),z+.25*(r+d)*sin(a)))
    border=([(14,k) for k in range(46,56)]+[(k,56) for k in range(14,34)]+
            [(34,k) for k in range(56,36,-1)]+[(k,36) for k in range(34,14,-1)]+
            [(14,k) for k in range(36,46)])
    start=[96*j+(side*i)%96 for i,j in border]
    last=start
    for t in seq(.021,.9,46):
        row=list(range(len(verts),len(verts)+80))
        for i,a in enumerate(ring(80)):
            p=arm(a,t)
            u=min(1,t/.162)
            verts.append(verts[start[i]].lerp(p,u*(2-u)))
        bridge(last,row,flip=side==1)
        last=row
    loft('Barrel cuff',[[arm(a,t,.002) for a in ring(80)] for t in seq(.892,1,8)],canvas,True,.003,1,side==1)
    for t in [.901,.991]:
        stitch('Cuff stitch',[arm(a,t,.003) for a in seq(0,2*pi,96)],tonal)
import bmesh
mesh=bpy.data.meshes.new('Field shirt')
mesh.from_pydata(verts,[],faces)
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
caps=[v for v in bm.verts if abs(v.co.x)>.088 and 1.28<v.co.z<1.544]
for _ in range(15):
    bmesh.ops.smooth_vert(bm,verts=caps,factor=.74,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(mesh)
bm.free()
for poly in mesh.polygons:poly.use_smooth=True
shirt=obj('Continuous shoulder shell',mesh,canvas)
shirt.modifiers.new('Smooth','SUBSURF').render_levels=1
shirt.modifiers.new('Facing','SOLIDIFY').thickness=.002
for z in [.939,.943]:
    stitch('Hem',[chest(a,z,.001) for a in seq(0,2*pi,180)],tonal)
loft('Button stand',[[front(x,z,.003) for x in seq(-.019,.019,8)] for z in seq(.932,1.56,100)],canvas,False,.003,1)
def snap(x,z,d):
    p=front(x,z,d)
    for r,y,mat in [(.008,0,cord),(.006,-.002,gold),(.004,-.003,cord)]:
        loft('Ring snap',[[p+V((size*sin(a),y+j,size*cos(a))) for a in ring(32)]
              for size,j in [(r,.002),(r,0),(.88*r,-.001),(.0001,-.001)]],mat,True,0,1)
for z in seq(.973,1.511,7):snap(0,z,.006)
for side in [-1,1]:
    stitch('Stand thread',[front(side*.015,z,.004) for z in seq(.939,1.554,95)],tonal)
    def collar(a,t):
        f=max(0,cos(a))**5
        z=1.584-.032*f-t*(.06+.036*f)
        p=chest(a,min(z,1.562),.005+.008*sin(pi*t))
        p.z=z
        p.x+=.038*f*t**1.6
        p.y-=.009*f*t
        p.x*=side
        return p
    loft('Folded collar',[[collar(a,t) for a in seq(.044,pi,80)] for t in seq(0,1,24)],cord,False,.004,1,side>0)
    for a in seq(.045,pi,172):
        line('Cord wale',[collar(a,t) for t in seq(0,1,21)],.00066,cord)
    stitch('Collar edge',[collar(a,.94)-Y*.001 for a in seq(.085,pi,126)],thread)
    for top,height,x0,width in [(1.178,.202,.058,.121)]+([(1.405,.124,.042,.106)] if side==1 else []):
        def patch(u,v,d=.005):
            z=top-height*v+.023*max(0,abs(u-.5)*2-.72)*v**8*3.57
            return front(side*(x0+width*u),z,d+.004*sin(pi*u)*sin(pi*v))
        loft('Bellows pocket',[[patch(u,v) for u in seq(0,1,26)] for v in seq(1,0,32)],canvas,False,.003,1,side<0)
        stitch('Pocket perimeter',[patch(.035,v,.006) for v in seq(0,.976,48)]+[patch(u,.976,.006) for u in seq(.035,.965,30)]+[patch(.965,v,.006) for v in seq(.976,0,48)],tonal)
        stitch('Turnover',[patch(u,.075,.006) for u in seq(0,1,40)],tonal)
        if top>1.3:
            loft('Envelope flap',[[patch(u,v+.08*sin(pi*u),.011) for u in seq(0,1,32)] for v in seq(.23,-.024,12)],canvas,False,.003,1)
            snap(.095,1.383,.016)
            box('Selvedge tab',patch(.03,.48,.007),(.014,.004,.022),wine,.001)

group('02   /   Carbon pleated trousers')
for side in [-1,1]:
    def leg(a,z,d=0):
        w,h,cx=profile([(.112,.078,.09,.121),(.15,.081,.093,.121),(.19,.074,.081,.119),(.24,.075,.082,.118),(.45,.077,.084,.112),(.52,.079,.09,.109),(.7,.087,.105,.101),(.825,.095,.123,.095),(.94,.084,.112,.080),(1.018,.081,.109,.076),(1.064,.072,.095,.068)],z)
        ripple=.0042*sin(z*99+2*cos(a*3))*wave((z-.18)/.059)+.003*sin(63*z+4*sin(a))*wave((z-.51)/.071)
        ripple+=.0032*cos(a*8+z*2)*wave((z-.76)/.29)
        pleat=.007*wave(sin(a)*12)-.005*wave((sin(a)-.09)*17)*wave((z-.89)/.135)
        w+=ripple
        h+=ripple+pleat
        v=sp(sin(a),.82)
        x=cx+(w+d)*v
        y=-(h+d)*sp(cos(a),.83)-.011*wave((z-.52)/.16)
        # Blend the inside seam into the seat.
        mix=min(1,max(0,(z-.82)/.125))
        if v<0:
            x=x*(1-mix)+mix*cx*(1+v)
            y=y*(1-mix)+mix*copysign((h+d)*sqrt(max(0,1-(x/(2*cx))**2)) / sqrt(.75) ** (x/cx),y)
        return V((side*x,y,z+.004*sin(3*a+.2)*wave((z-.135)/.037)))
    loft('Knife pleat trouser',[[leg(a,z) for a in ring(100)] for z in seq(.112,1.062,93)],navy,True,.002,1,side<0)
    line('Pressed side seam',[leg(pi*.5,z,.001) for z in seq(.115,1.052,115)],.0013,seam)
    for z in [.118,.124]:
        stitch('Turn-up',[leg(a,z,.001) for a in seq(0,2*pi,92)],seam,.00044)
    line('Slash pocket',[leg(.765+t*.74,1.036-.162*t,.002) for t in seq(0,1,48)],.003,seam)
    line('Rear welt',[leg(a,.945,.002) for a in seq(2.43,3.53,36)],.004,seam)
    line('Narrow piping',[leg(1.40,z,.0018) for z in seq(.123,1.018,150)],.0011,rib)
group('03   /   Corsa court shoes')
for side in [-1,1]:
    theta=side*.15
    def world(v):
        x,y,z=v
        return V((.121*side+.001*(x*cos(theta)-y*sin(theta)),.001*(x*sin(theta)+y*cos(theta)),.001*z))
    def shoe(a,t,d=0):
        width,length,center,z=profile([(0,53,145,-70,27),(.10,53,143,-70,37),(.22,51,140,-69,47),(.34,48,128,-61,53),(.47,46,106,-44,58),(.65,45,79,-21,73),(.84,44,61,-5,94),(1,43,56,-3,106)],t)
        f=sp(cos(a),.76)
        s=sp(sin(a),.76)
        width*=1+.052*f-.13*wave((f+.25)*2.8)
        x=(width+d)*s-side*(5*f+3*f*f)*(1-t)
        y=center-(length+d)*f
        z+=max(f,0)**5*(7-13*t)-8*wave((t-.93)/.19)*s*s+d*(.8 if t>.22 else .18)
        return world((x,y,z))
    def base(a,z,d=0):
        v=shoe(a,0,d)
        v.z+=.001*(z-27)
        return v
    for mat,pr in [(sole,[(3,-2),(4,1),(7,2),(11,2),(12,1)]),(cream,[(11,1),(13,2),(24,2),(27,1),(29,-1)])]:
        loft('Layered sole',[[base(a,z,d) for a in ring(104)] for z,d in pr],mat,True,.0012,1)
    for z in [13,22,25]:
        line('Foxing',[base(a,z,2) for a in seq(0,2*pi,168)],.00062,cream)
    stitch('Welt lockstitch',[base(a,23.5,2.15) for a in seq(0,2*pi,206)],sand)
    # Curved tread bars and a recessed footbed
    for k,y in enumerate(seq(-204,63,33)):
        w=84*(1-.29*wave((y+40)/48))*(1-.42*wave((y+205)/21)-.3*wave((y-60)/18))
        box('Herringbone tread',world((-side*4,y,4+7*max(0,(-y-70)/145)**5)),(.001*w,.007,.007),sole,.0015,theta+(-1)**k*.054)
    loft('Cup / bottom',[[base(a,4).lerp(world((0,-70,4)),t) for a in ring()] for t in [0,.5,.999]],sole)
    loft('Leather upper',[[shoe(a,t) for a in ring(112)] for t in seq(0,1,31)],leather,True,.002,1)
    loft('Padded ankle lining',[[shoe(a,1,-1).lerp(world((0,0,52)),t) for a in ring()] for t in [0,.1,.21,.6,.999]],rib,True,.001,1,True)
    line('Rolled topline',[shoe(a,1) for a in seq(0,2*pi,136)],.003,wine)
    def patch(name,mat,az,lower,upper,d):
        def at(a,u):return shoe(a,lower(a)*(1-u)+upper(a)*u,d)
        loft(name,[[at(a,u) for a in az] for u in seq(0,1,9)],mat,False,.0014,1,az[-1]<az[0])
        for u in [.06,.936]:stitch('Saddle stitch',[shoe(a,lower(a)*(1-u)+upper(a)*u,d+.58) for a in az],thread,.00028)
    patch('Suede toe guard',sand,seq(-1.42,1.42,82),lambda a:.007,lambda a:.199+.159*wave(a/.78),1.94)
    patch('Heel counter',wine,seq(2.11,2*pi-2.11,60),lambda a:.02,lambda a:.71-.26*cos(a*2),2.12)
    patch('Heel tab',wine,seq(2.61,2*pi-2.61,52),lambda a:.77,lambda a:1,3.2)
    for sign in (-1,1):
        patch('Eyestay',sand,seq(sign*.465,sign*.82,14),lambda a:.466,lambda a:.963,2.55)
        for r in [0,1]:
            aa=seq(sign*(1.04+.24*r),sign*(1.59+.24*r),26)
            patch('Twin chevron',wine,aa,lambda a:.17+.7*(abs(a)-1.04-.24*r),lambda a:.305+.7*(abs(a)-1.04-.24*r),2.85)
    patch('Tongue',leather,seq(-.465,.465,28),lambda a:.436,lambda a:1,2.7)
    for row in range(7):
        t=.49+row*.069
        for sign in [-1,1]:
            center=shoe(.574*sign,t,4.05)
            axis=(shoe(.575*sign,t,4.05)-center).normalized()
            along=(shoe(.574*sign,t+.005,4.05)-center).normalized()
            line('Inset eyelet',[center+.003*(axis*cos(a)+along*sin(a)) for a in seq(0,2*pi,22)],.00078,gold)
            if row==6:continue
            path=[]
            for u in seq(0,1,30):
                a=sign*.574*(1-2*u)
                path.append(shoe(a,t+.069*u,4.85+sin(u*pi)*(3.2 if sign==1 else 1.1)))
            line('Cotton lace',path,.00205,ecru)
    for j in range(4):
        for k in range(-4+j,5-j):
            a=.079*k
            t=.38+j*.028-.013*abs(k)
            center=shoe(a,t,1.0)
            tangent=(shoe(a+.003,t,1)-center).normalized()
            along=(shoe(a,t+.002,1)-center).normalized()
            line('Perforation',[center+.00063*(cos(b)*tangent+sin(b)*along) for b in seq(0,2*pi,10)],.00051,sand)
    for t in [.845,.905]:
        line('Heel foil',[shoe(a,t,4.1) for a in seq(3.04,3.243,19)],.00081,gold)
group('04   /   Studio')
box('Seamless plinth',(0,0,-.013),(200,200,.026),bg,0)
sc.world=bpy.data.worlds.new('Silk')
sc.world.color=(.42,.38,.34)
def aim(o,at):o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,power,size,colr in [((-1.5,-1.75,2.68),129,1.28,(1,.875,.744)),((1.9,-1.4,1.68),69,1.65,(.76,.87,1)),((.85,1.04,2.37),126,1.1,(1,.83,.61))]:
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=power
    light.size=size
    light.color=colr
    lamp=bpy.data.objects.new('Softbox',light)
    col.objects.link(lamp)
    lamp.location=loc
    aim(lamp,(0,0,.84))
cam=bpy.data.cameras.new('Lookbook')
cam.type='ORTHO'
camera=bpy.data.objects.new('Lookbook',cam)
col.objects.link(camera)
sc.camera=camera
sc.render.engine='CYCLES'
sc.cycles.samples=8 if '--proof' in sys.argv else 32
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=40 if '--proof' in sys.argv else 100
sc.render.image_settings.file_format='PNG'
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    if any(d.type=='OPTIX' for d in pref.devices):
        for device in pref.devices:device.use=device.type=='OPTIX'
        sc.cycles.device='GPU'
except Exception:pass
def plate(name,size,target,offset,span):
    sc.render.resolution_x,sc.render.resolution_y=size
    camera.location=V(target)+V(offset)
    aim(camera,target)
    cam.ortho_scale=span
    sc.render.filepath=str(out/(name+'.png'))
    if name=='Veloce' and '--proof' not in sys.argv:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Veloce.blend'),compress=True)
    bpy.ops.render.render(write_still=True)
plate('Veloce',(1440,2160),(0,0,.815),(1.15,-3.9,1.16),1.875)
plate('Corsa',(2048,1280),(.09,-.066,.075),(.61,-.615,.35),.412)
plate('Soundings',(1800,1260),(0,0,1.38),(.83,-3,1.35),.797)

