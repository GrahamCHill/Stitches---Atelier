import os,sys,bpy,json,math
from mathutils import Vector
from math import sin,cos,pi
sys.path.insert(0, os.path.abspath("blender"))
import stitch
from stitch.finishing import seam_distance
bpy.ops.wm.read_factory_settings(use_empty=True)
ctx=bpy.context
sc=ctx.scene
sc.render.engine='CYCLES'
sc.cycles.samples=16
sc.cycles.use_denoising=True
sc.render.resolution_x=1350
sc.render.resolution_y=1512
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Day')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.21,.23,.29,1)
sc.view_settings.look='AgX - Medium High Contrast'
def mat(name,color,rough=.58,metallic=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    for key,value in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metallic)]:
        b.inputs[key].default_value=value
    return m
def graph(m):
    global tree,bs
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
def node(name,x,y):
    ob=tree.nodes.new('ShaderNode'+name)
    ob.location=(x,y)
    return ob
def setv(input,val):
    if isinstance(val,bpy.types.NodeSocket):
        tree.links.new(val,input)
    else:
        input.default_value=val
def mathnode(op,a,b,x,y):
    k=node('Math',x,y)
    k.operation=op
    setv(k.inputs[0],a)
    setv(k.inputs[1],b)
    return k.outputs[0]
def colorramp(inp,colors,x,y):
    k=node('ValToRGB',x,y)
    setv(k.inputs[0],inp)
    ramp=k.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i,(t,c) in enumerate(colors):
        e=ramp.elements.new(t) if i else ramp.elements[0]
        e.color=(*c,1)
    return k.outputs[0]
def noise(scale,x,y,coord=None):
    k=node('TexNoise',x,y)
    k.inputs['Scale'].default_value=scale
    k.inputs['Detail'].default_value=3
    if coord is not None:setv(k.inputs[0],coord)
    return k.outputs[0]
def bump(inp,h,strength,x,y,normal=None):
    k=node('Bump',x,y)
    k.inputs['Strength'].default_value=strength
    k.inputs['Distance'].default_value=h
    setv(k.inputs['Height'],inp)
    if normal is not None:setv(k.inputs['Normal'],normal)
    return k.outputs[0]
def mix(f,a,b,x,y,mode='MIX'):
    k=node('MixRGB',x,y)
    k.blend_type=mode
    for i,v in enumerate([f,a,b]):setv(k.inputs[i],v)
    return k.outputs[0]
def attr(name,x,y):
    k=node('Attribute',x,y)
    k.attribute_name=name
    return k.outputs['Fac']
def assign(ob,m):
    ob.data.materials.append(m)
    return ob
def box(name,loc,size,material,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    ob=ctx.object
    ob.dimensions=size
    ob.name=name
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=ob.modifiers.new('Eased edges','BEVEL')
        mod.width=bevel
        mod.segments=5
    return assign(ob,material)
def line(name,path,r,m):
    curve=bpy.data.curves.new(name,'CURVE')
    curve.dimensions='3D'
    curve.bevel_depth=r
    curve.bevel_resolution=4
    sp=curve.splines.new('POLY')
    sp.points.add(len(path)-1)
    for p,co in zip(sp.points,path):
        p.co=(*co,1)
    ob=bpy.data.objects.new(name,curve)
    sc.collection.objects.link(ob)
    return assign(ob,m)
def mesh(name,pts,faces):
    ob=stitch.create(ctx,name,pts,faces,(0,0,0))
    for f in ob.data.polygons:f.use_smooth=True
    return ob

d=json.load(open(os.environ.get("DRAPE","hang16.json")))
for i,p in enumerate(d['pts']):
    x,y,z=p
    if .31<z and abs(x)<.22 and i<d['end']:
        side=-1 if i<2296 else 1
        lift=min(1,max(0,(z-.31)/.065))
        if abs(y)>.000001:
            p[1]=side*max(abs(y),lift*.013)
obj=mesh('Breton • gravity study',d['pts'],d['faces'])
uv=obj.data.uv_layers.new()
for a,b in zip(uv.data,d['uv']):a.uv=b
seam_distance(obj.data)
for key,values in [('course',[r[2] for r in d['rest']]),('wale',[r[0] for r in d['rest']]),
                   ('neck',[float(r[2]>.31) for r in d['rest']])]:
    layer=obj.data.attributes.new(key,'FLOAT','POINT')
    layer.data.foreach_set('value',values)
smooth=obj.modifiers.new('Cotton','SMOOTH')
smooth.factor=.59
smooth.iterations=3
sub=obj.modifiers.new('Finish','SUBSURF')
sub.levels=2
sub.render_levels=2
solid=obj.modifiers.new('Interlock','SOLIDIFY')
solid.thickness=.0015
m=mat('Midnight • combed cotton',(.016,.041,.073),.84)
assign(obj,m)
graph(m)
bs.inputs['Sheen Weight'].default_value=.07
bs.inputs['Specular IOR Level'].default_value=.16
bs.inputs['Sheen Roughness'].default_value=.68
ink=(.012,.029,.058)
cream=(.78,.69,.53)
course=attr('course',-2700,850)
wale=attr('wale',-2700,-200)
hem=attr('hem_distance',-2700,0)
neck=attr('neck',-2700,250)
cycles=mathnode('MULTIPLY',course,26,-2500,850)
frac=mathnode('FRACT',cycles,0,-2300,850)
stripe=mathnode('LESS_THAN',frac,.27,-2080,850)
stripe=mathnode('MULTIPLY',stripe,mathnode('LESS_THAN',course,.220,-2250,650),-1800,820)
stripe=mathnode('MULTIPLY',stripe,mathnode('GREATER_THAN',hem,.023,-2270,420),-1540,815)
base=mix(stripe,(*ink,1),(*cream,1),-1250,800)
grain=noise(485,-1240,-530)
slub=noise(89,-1200,-900)
tone=colorramp(grain,[(.17,(.14,.13,.12)),(.82,(1,1,.98))],-900,370)
base=mix(.84,base,tone,-620,670,'MULTIPLY')
base=mix(.38,base,slub,-410,620,'MULTIPLY')
edge=mathnode('DIVIDE',hem,.023,-1940,255)
profile=colorramp(edge,[(0,(.8,)*3),(.45,(.8,)*3),(.51,(.1,)*3),(.58,(.8,)*3),(.7,(.82,)*3),(.77,(.12,)*3),(.84,(.79,)*3),(1,(.36,)*3)],-1600,120)
stitching=mathnode('FRACT',mathnode('MULTIPLY',wale,315,-2450,-210),0,-2230,-210)
stitching=mathnode('LESS_THAN',stitching,.75,-2010,-210)
thread=mathnode('MULTIPLY',stitching,mathnode('LESS_THAN',profile,.23,-1230,70),-1020,70)
setv(bs.inputs['Base Color'],mix(thread,base,(.079,.106,.128,1),-220,470))
rib=mathnode('SINE',mathnode('MULTIPLY',wale,3450,-2100,-540),0,-1860,-540)
rib=mathnode('MULTIPLY',rib,mathnode('LESS_THAN',edge,.64,-1860,-760),-1560,-680)
rib=mathnode('MULTIPLY',rib,neck,-1320,-810)
normal=bump(grain,.0014,.85,-880,-420)
normal=bump(rib,.00019,.6,-640,-620,normal)
normal=bump(profile,.0018,.94,-600,-170,normal)
setv(bs.inputs['Normal'],bump(thread,.00038,.84,-300,-190,normal))
# Steam bent walnut hanger
wood=mat('Walnut',(.25,.085,.03),.38)
graph(wood)
coords=node('TexCoord',-1350,100)
mult=node('VectorMath',-1140,90)
mult.operation='MULTIPLY'
mult.inputs[1].default_value=(1,2.4,17)
setv(mult.inputs[0],coords.outputs['Object'])
grain=noise(18,-880,100,mult.outputs[0])
setv(bs.inputs[0],colorramp(grain,[(.22,(.042,.009,.002)),(.53,(.225,.079,.019)),(.8,(.46,.218,.064))],-560,280))
setv(bs.inputs['Normal'],bump(grain,.00023,.44,-300,-200))
brass=mat('Aged brass',(.59,.323,.103),.32,.91)
pts=[];faces=[]
for i in range(101):
    x=(i-50)*.00385
    z=.422-.40*(math.sqrt(x*x+.00036)-.019)
    h=.009+.015*math.exp(-(x/.052)**2)
    for y,dz in [(-.007,-h),(-.007,h),(.007,h),(.007,-h)]:
        pts.append((x,y,z+dz))
    if i:
        for k in range(4):
            a=4*i+k;b=4*i+(k+1)%4
            faces.append([a-4,b-4,b,a])
faces.extend([(3,2,1,0),(400,401,402,403)])
hanger=assign(mesh('Walnut • 41 cm',pts,faces),wood)
bevel=hanger.modifiers.new('Roundover','BEVEL')
bevel.width=.004
bevel.segments=5
line('Hook',[(0,0,.44),(0,0,.476),(-.004,0,.484),(-.019,0,.496)]+[(.024*cos(a),0,.511+.024*sin(a)) for a in [pi+.53-i*.054 for i in range(81)]],.0027,brass)
line('Peg',[(0,-.012,.522),(0,.231,.522)],.010,brass)
line('Peg lip',[(0,-.018,.522),(0,-.012,.522)],.014,brass)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=20,location=(0,-.018,.522))
cap=assign(ctx.object,brass)
cap.scale=(.014,.004,.014)
for poly in cap.data.polygons:poly.use_smooth=True
line('Ferrule',[(0,0,.442),(0,0,.451)],.005,brass)
def text(name,word,loc,size,color):
    data=bpy.data.curves.new(name,'FONT')
    data.body=word
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=size
    ob=bpy.data.objects.new(name,data)
    sc.collection.objects.link(ob)
    ob.location=loc
    ob.rotation_euler.x=pi/2
    assign(ob,color)
ecru=mat('Cotton tape',(.67,.566,.42),.9)
letter=mat('Letterpress',(.028,.017,.011),.75)
box('Back neck label',(0,.005,.369),(.045,.0012,.018),ecru,.0005)
text('Size label','A T E L I E R',(0,.0042,.371),.0058,letter)
text('Size','M',(0,.0042,.365),.0038,letter)
text('Deboss','S T I T C H',(0,-.0074,.422),.008,letter)
tab=mat('Selvedge',(.39,.028,.009),.86)
ev=obj.evaluated_get(ctx.evaluated_depsgraph_get())
p=min((v.co.copy() for v in ev.data.vertices if abs(v.co.z+.225)<.003),key=lambda p:p.x)
box('Woven tab',p+Vector((-.002,0,0)),(.015,.002,.017),tab,.0008)
# Backdrop
wall=mat('Chalk plaster',(.50,.445,.357),.9)
graph(wall)
setv(bs.inputs['Normal'],bump(noise(480,-680,100),.001,.65,-310,40))
box('Wall',(0,.23,.08),(5,.02,4),wall)
def light(pos,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=pos)
    ob=ctx.object
    ob.rotation_euler=(Vector((0,0,.12))-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.data.energy=power
    ob.data.size=size
    ob.data.color=color
light((-.93,-.69,1.07),43,.33,(1,.85,.72))
light((1,-1,.45),14,1.1,(.76,.87,1))
bpy.ops.object.camera_add(location=(.33,-1.94,.23))
cam=sc.camera=ctx.object
cam.rotation_euler=(Vector((0,0,.11))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=71
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=1.94
cam.data.dof.aperture_fstop=7
cam.data.clip_start=.01
ctx.preferences.filepaths.save_version=0
for area in ctx.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
sc.render.filepath='//Atelier.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Atelier.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
