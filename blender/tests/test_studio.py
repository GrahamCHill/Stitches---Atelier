# SPDX-License-Identifier: GPL-3.0-or-later
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stitch.draft_solver import build, Cloth

piece = dict(points=[[-.2,-.25],[.2,-.25],[.2,.25],[-.2,.25]],
             handles={"2":[0,.18]},depth=.15,angle=0,warp=.95,weft=.4,lines=[])
data = dict(pieces=[piece,piece],seams=[[[0,1],[1,1],False]])
geom = build(data,.025)
assert geom[-1] and not geom[-2]
assert max(w for _,_,w in geom[3])>.9
# Editing changes physical rest data without adding velocity. Erasing
# restores the original cut, including its seam constraints.
from stitch.sculpt_physics import SculptRest
sheet = Cloth(geom,None,(0,0,0))
shape = SculptRest(sheet)
base = sheet.x.copy()
delta = np.zeros_like(base)
delta[0,1] = .01
shape.set_shape(sheet,base,delta)
assert np.any(shape.margin) and np.allclose(sheet.old,sheet.x)
assert any(np.any(group[3]!=rest) for group,rest in zip(sheet.groups,shape.rest))
shape.set_shape(sheet,base,np.zeros_like(delta))
assert not np.any(shape.margin) and np.allclose(sheet.x,base)
assert all(np.allclose(group[3],rest) for group,rest in zip(sheet.groups,shape.rest))

# Structural stretch excludes the zero-length seams and hinge springs.
from stitch.strain import measure, colors, PALETTE
ids = []
cache = {}
sample = Cloth(build(data,.025,ids,cache),None,(0,0,0))
assert cache[0][1][-1].shape==(ids.count(0),2)
sample.x[np.array(ids)==1]*=1.10
sample.x[np.array(ids)==0]*=.95
values,slot,peak,_ = measure(sample,ids)
assert slot==1 and np.isclose(peak,.10)
assert np.allclose(values,np.where(np.array(ids)==1,.10,-.05))
assert np.allclose(colors(np.array([-.3,0,.05,.22]),.10),PALETTE)
from stitch.relax import propose
import copy
# Two independent pieces, one stretched and the other compressed.
design = dict(copy.deepcopy(data),spacing=.025)
design['pieces']=[copy.deepcopy(p) for p in data['pieces']]
relaxed=propose(design,sample)
assert relaxed['pieces'][0]==design['pieces'][0]
before=np.asarray(design['pieces'][1]['points'])
after=np.asarray(relaxed['pieces'][1]['points'])
assert np.allclose(after,before*1.045)
assert np.allclose(relaxed['pieces'][1]['handles']['2'],[0,.18*1.045])
assert 'relaxed' not in design
assert build(relaxed,.025)[-1]
try:
    propose(relaxed,sample)
    raise AssertionError('Relaxation should not accumulate')
except ValueError:pass
sample.groups[0][3][:]*=1.10
assert measure(sample,ids)[2]<1e-8

piece["angle"] = 90
rotated = build(data,.025)
assert rotated[3]!=geom[3]
for kind in ["Line","Dart","Pleat"]:
    piece["lines"]=[[kind,[0,-.2],[0,.1],.045]]
    g = build(data,.025)
    assert g[-2]
    if kind=='Line':
        assert all(r>0 for a,b,r in g[-2])
    else:
        assert all(r==0 for a,b,r in g[-2])
    sim = Cloth(g,None,(0,0,0))
    a,b = g[-1][0]
    target = np.array([-.25,-.15,-.2])
    idx = np.argmin(np.linalg.norm(sim.x-target,axis=1))
    initial = np.linalg.norm(sim.x[idx]-target)
    for i in range(8):
        sim.advance((idx,target))
    assert np.isfinite(sim.x).all()
    assert np.linalg.norm(sim.x[a]-sim.x[b])<.15
    assert np.linalg.norm(sim.x[idx]-target)<initial

from stitch.contact import check_folds, separate, Body
import bpy
from mathutils import Vector

piece["lines"] = []
ids = []
panels = [dict(piece,side_plane=(i>1),offset=(0,.04*i)) for i in range(7)]
many = build(dict(pieces=panels,seams=[]),.04,ids)
assert set(ids)==set(range(7)) and len(ids)==len(many[0])
assert len({(int(2*u),int(4*v)) for u,v in many[2]})==7
try:
    check_folds([["Dart",[0,0],[0,1],.045],["Pleat",[.02,0],[.02,1],.045]])
except ValueError as exc:
    assert "overlap" in str(exc)
else:
    raise AssertionError("Overlapping folds were accepted")
check_folds([["Dart",[0,0],[0,1],.045],["Pleat",[.2,0],[.2,1],.045]])

x = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],
              [.1,.1,.001],[.2,.1,.001],[.1,.2,.001]])
separate(x,[(0,1,2),(3,4,5)],[{i} for i in range(6)])
assert x[3,2]>.001 and x[0,2]<0

ctx = bpy.context
bpy.ops.mesh.primitive_cube_add(size=.1)
avatar = ctx.object
ctx.view_layer.update()
sim = Cloth(many,Body(ctx,avatar),(0,0,0))
sim.arrange(dict(pieces=panels),ids)
sim.pin[0] = 1.
old = sim.targets[0].copy()
avatar.location.x = .15
ctx.view_layer.update()
sim.follow(Body(ctx,avatar))
sim.advance()
assert np.allclose(sim.x[0],old+[.15,0,0],atol=.00001)

from stitch.seam_join import Weld
from stitch.printing import print_at, pixels
from stitch.studio import STITCH_OT_studio
from types import SimpleNamespace
import stitch

# The UV discontinuity remains on a joined geometric edge.
stitch.register()
piece["lines"] = []
pair = build(data,.025)
sim = Cloth(pair,None,(0,0,0))
mesh = bpy.data.meshes.new("Sewing test")
mesh.from_pydata(pair[0],pair[-1],pair[1])
mesh.update()
uv = mesh.uv_layers.new()
for loop in mesh.loops:
    uv.data[loop.index].uv = pair[2][loop.vertex_index]
obj = bpy.data.objects.new("Print test",mesh)
ctx.collection.objects.link(obj)
mesh.materials.append(bpy.data.materials.new("Fabric"))
for i,j in sim.links:
    sim.x[i,1] = sim.x[j,1] = 0
STITCH_OT_studio.join_seams(SimpleNamespace(sim=sim,obj=obj))
assert len(mesh.vertices)==len(pair[0])-len(pair[-1])
assert not any(e.is_loose for e in mesh.edges)
for i,k in enumerate(sim.weld.corners):
    assert np.allclose(mesh.uv_layers.active.data[i].uv,pair[2][k])
assert not mesh.validate()
settings=ctx.scene.stitch
art=bpy.data.images.new("Checker",8,8,alpha=True)
art.pixels.foreach_set(np.tile(np.array([1.,0.,0.,1.],dtype='f'),64))
art.update()
settings.print_image=art
image=print_at(obj,Vector((0,-2,0)),Vector((0,1,0)),settings,1)
buf=pixels(image)
assert np.any(buf[:,:1024,1]<.01) and np.all(buf[:,1024:,1]>.1)
settings.print_image=None
print_at(obj,Vector((0,2,0)),Vector((0,-1,0)),settings,1)
assert image.packed_file and np.any(pixels(image)[:,1024:,0]>.95)
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    svg = Path(tmp)/'badge.svg'
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30"><path fill="#00ff00" d="M0 0 L60 0 L30 30Z"/></svg>')
    count = len(bpy.data.objects)
    assert bpy.ops.stitch.stamp_file(filepath=str(svg))=={'FINISHED'}
    mark = settings.print_image
    assert len(bpy.data.objects)==count and mark.packed_file
    assert np.isclose(mark.size[0]/mark.size[1],2,atol=.01)
    assert pixels(mark)[:,:,3].min()==0 and pixels(mark)[:,:,3].max()==1
    mark.file_format='PNG'
    mark.filepath_raw=str(Path(tmp)/'stamp.png')
    mark.save()
    for path in (svg,Path(tmp)/'stamp.png'):
        bpy.ops.stitch.stamp_file(filepath=str(path))
        print_at(obj,Vector((0,-2,0)),Vector((0,1,0)),settings,1)
        rgba=pixels(image)
        assert np.any((rgba[:,:1024,1]>.9)&(rgba[:,:1024,0]<.1))
    settings.print_image=None
from stitch.live_blocks import draft,STYLES
from collections import Counter
for style in STYLES:
    recipe = draft(style,1.68)
    sample = build(recipe,recipe["spacing"])
    seams = Weld(len(sample[0]),sample[-1],sample[1])
    incidence = Counter(tuple(sorted((i,j))) for face in seams.faces
                        for i,j in zip(face,face[1:]+face[:1]))
    assert max(incidence.values())==2
    assert len(seams.corners)==3*len(seams.faces)
    assert min(incidence.values())==1
from stitch.live_zip import Zipper
from stitch.attachments import Attachments
for style in ("JACKET","CARGO"):
    ids=[]
    recipe=draft(style,1.81)
    geom=build(recipe,.027,ids)
    sim=Cloth(geom,None,(0,0,0))
    sim.weld=Weld(len(sim.x),sim.links,sim.faces)
    sim.cut=style
    sim.scale=1.
    if style=="JACKET":
        from stitch.placket import ButtonFront,Placket
        sim.zip=ButtonFront(sim.x,ids,1.)
        trim=Placket(sim)
        rest=sim.x.copy()
        for closed in (True,False,True):
            sim.zip.fastened[-1]=float(closed)
            for _ in range(100):
                sim.zip.constrain(rest)
            fitted=trim.positions(sim.weld.reduce(rest))
            a,b=trim.row
            overlap=(fitted[b]-fitted[a])[sim.zip.slots,0]
            assert min(overlap[:-1])>.025
            assert overlap[-1]>.025 if closed else overlap[-1]<-.02
        sim.zip=Zipper(sim.x,ids,1.)
        left,right=sim.zip.edges
        sim.zip.constrain(sim.x)
        assert np.linalg.norm(sim.x[left]-sim.x[right],axis=1).max()<.001
        sim.zip.closed=.25
        for _ in range(12):
            sim.zip.constrain(sim.x)
        assert np.linalg.norm(sim.x[left[-1]]-sim.x[right[-1]])>.05
        assert np.linalg.norm(sim.x[left[0]]-sim.x[right[0]])<.001
    else:
        trim=Attachments(sim,geom[0])
        assert len(trim.pockets)==2
        for _,_,lip,front,back in trim.pockets:
            assert len(lip)>3
            for a,b in zip(lip,lip[1:]):
                assert sum(front[a] in f and front[b] in f for f in trim.faces)==1
                assert not any(front[a] in f and back[b] in f for f in trim.faces)
from stitch.pouch import Load
from stitch.waist import Waist

grid = np.array([[0.,i*.011,j*.014] for j in range(13) for i in range(13)])
unloaded = np.vstack((grid+[.011,0,0],grid))
drops = []
for kg in (.2,.75):
    load = Load()
    for _ in range(30):
        loaded = unloaded.copy()
        center,_,_ = load.step(loaded,0,1.,kg,.05)
    assert loaded[188,0] < center[0] < loaded[19,0]
    drops.append(-loaded[6,2])
    for _ in range(30):
        load.step(unloaded.copy(),0,1.,0,.05)
    assert abs(load.sag)<1e-6
assert .001 < drops[0] < drops[1] < .016
body = np.array([[.12,0,-.19],[.12,0,-.58]])
dress = body + [.035,0,0]
belt = Waist(dress,body,(0,0,0),1.)
belt.apply(dress,body)
assert np.allclose(dress[:,0],[.133,.155])
# A wide skirt should taper over the hips without moving the belt or hem.
body = np.array([[side*.18,0,-(j+.5)*.03] for side in (-1,1) for j in range(4,24)])
dress = np.array([[.19,0,-.17],[.25,0,-.36],[-.25,0,-.36],[.31,0,-.72]])
belt = Waist(dress,body,(0,0,0),1.)
dress[:,0] += 2
belt.shape_hips(dress,body+[2,0,0])
assert np.allclose(dress[[0,3],0],[2.19,2.31])
assert np.all((abs(dress[1:3,0]-2)>.19)&(abs(dress[1:3,0]-2)<.20))
# Import real, transformed Blender planes, reuse unchanged islands, and weld.
from stitch.plane_import import design
from mathutils import Matrix
import math
sources=[]
for k in range(2):
    bpy.ops.mesh.primitive_plane_add(size=.3)
    plane=ctx.object
    plane.matrix_world=(Matrix.Translation((.33*k,0,1.2))
                        @ Matrix.Rotation(math.pi/2,4,'X'))
    if not k:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.subdivide(number_cuts=2)
        bpy.ops.object.mode_set(mode='OBJECT')
    sources.append(plane)
ctx.view_layer.update()
origin,sheets=design(sources,.02)
assert [len(p['points']) for p in sheets['pieces']]==[4,4]
cache={}
raw=build(sheets,.02,cache=cache)
world=np.asarray(raw[0])+np.array(origin)
print('Imported plane bounds',world.min(axis=0),world.max(axis=0),flush=True)
assert np.max(np.abs(world[:,1]))<1e-5
assert np.allclose(world.min(axis=0),[-.15,0,1.05],atol=1e-6,rtol=0)
assert np.allclose(world.max(axis=0),[.48,0,1.35],atol=1e-6,rtol=0)
def vertical(slot,sign):
    pts=sheets['pieces'][slot]['points']
    return [slot,max(range(len(pts)),key=lambda i:sign*(pts[i][0]+pts[(i+1)%len(pts)][0]))]
sheets['seams']=[[vertical(0,1),vertical(1,-1),True]]
old=[cache[i][1] for i in range(2)]
g=build(sheets,.02,cache=cache)
assert g==build(sheets,.02) and all(cache[i][1] is old[i] for i in range(2))
assert len(g[-1])==16
assert all(abs(g[0][a][2]-g[0][b][2])<1e-5 for a,b in g[-1])
joined=Weld(len(g[0]),g[-1],g[1])
assert len(joined.reduce(np.asarray(g[0])))==len(g[0])-16
sheets['pieces'][0]['points'][0][0]-=.07
assert build(sheets,.02,cache=cache)==build(sheets,.02)
assert cache[0][1] is not old[0] and cache[1][1] is old[1]
assert build(sheets,.031,cache=cache)==build(sheets,.031)
assert cache[1][1] is not old[1]
bpy.ops.mesh.primitive_cube_add(size=.15)
try:
    design([ctx.object],.02)
except ValueError:
    pass
else:
    raise AssertionError('A solid is not a planar sheet')
print('Custom plane seams and panel cache passed')
# Deliberately overlap two disconnected sheets within the 5 mm shell.
from stitch.preview import lib
if any((Path(__file__).resolve().parents[1]/'stitch').glob('pattern_preview.*')):
    assert lib, "Packaged preview library failed to load"
if lib:
    avatar=ctx.object
    avatar.location=(0,0,-10)
    ctx.view_layer.update()
    collider=Body(ctx,avatar)
    pts=[(0,0,0),(1,0,0),(0,1,0),(.1,.1,.001),(.2,.1,.001),(.1,.2,.001)]
    sheets=(pts,[(0,1,2),(3,4,5)],[],[(0,1,.95),(3,4,.95)],[],[])
    reference=Cloth(sheets,collider,(0,0,0))
    fast=Cloth(sheets,collider,(0,0,0))
    fast.live_preview=True
    fast.advance()
    reference.advance()
    assert fast.accelerated and np.allclose(fast.x,reference.x,atol=1e-7)
    assert fast.x[3,2]-fast.x[0,2]>.001
    fast.advance((0,(0,0,0)))
    assert not fast.accelerated
    # Exercise parallel contact, seam reduction and a moving collision mesh.
    fast=Cloth(g,collider,(0,0,0))
    fast.live_preview=True
    fast.weld=joined
    fast.weld.project(fast.x)
    fast.old=fast.x.copy()
    fast.advance()
    avatar.location.x+=.01
    ctx.view_layer.update()
    fast.follow(Body(ctx,avatar,collider))
    fast.advance()
    assert fast.accelerated and np.isfinite(fast.x).all()
    assert all(np.array_equal(fast.x[i],fast.x[j]) for i,j in fast.links)
    # Switching out of the settling phase rebuilds the collision trees.
    assert hasattr(lib,'preview_stretch')
    fast.scale=1.
    fast.dynamic_relax=True
    old_preview=fast.preview
    fast.x[:]*=1.8
    fast.old[:]=fast.x
    a,b,_,rest,*_=fast.groups[0]
    def extension():
        return np.percentile(np.linalg.norm(fast.x[a]-fast.x[b],axis=1)/rest,95)
    initial=extension()
    fast.advance()
    assert fast.preview is not old_preview and fast.preview.dynamic
    print("95th percentile length ratio",initial,extension())
    assert fast.accelerated and extension()<initial
    assert all(np.array_equal(fast.x[i],fast.x[j]) for i,j in fast.links)
    # Single spring with a pinned end, far from the avatar. Check the
    # maximum directly without the separate sewing and fold constraints.
    from stitch.preview import packed,ptr
    line=np.array([[0.,0.,0.],[1.8,0.,0.]])
    edge=packed([[0,1]])
    mapping=packed([0,1])
    freedom=np.array([0.,1.])
    params=np.array([[1.,1.]])
    lib.preview_stretch(fast.preview.handle,2,ptr(line),1,ptr(edge),ptr(params),
                        ptr(mapping),ptr(freedom),1.,52,.14,.19)
    assert not line[0].any() and 1.14<=line[1,0]<=1.19
    print('Native preview contact and animated seams passed')
# A closed obi couples moving cloth particles, never fixed targets.
from stitch.kimono import draft as kimono_draft, grip
pattern=kimono_draft(1.81)
panels=[]
geometry=build(pattern,pattern["spacing"],panels)
flat=np.asarray(geometry[0])
for tension in (0.,1.):
    wrap=Cloth(geometry,None,(0,0,0))
    grip(wrap,np.asarray(panels),flat,1.,tension)
    a,b,strength,_,_,_=wrap.groups[-1]
    assert len(a)>0 and not wrap.pin.any()
    assert set(np.asarray(panels)[a])=={2} and set(np.asarray(panels)[b])=={0}
    assert np.allclose(strength,.88*tension)
    wrap.advance()
    if tension==0:loose=wrap.x.copy()
    else:assert not np.allclose(loose,wrap.x)
probe=Cloth(geometry,None,(0,0,0))
probe.x[:,2]*=1.5
revised=propose(pattern,probe)
for i,(old,new) in enumerate(zip(pattern["pieces"],revised["pieces"])):
    step=-1 if i<2 else 1
    a,b=old['points'][::step],new['points'][::step]
    assert a[0]==b[0] and a[-1]==b[-1] and b[4][1]>a[4][1]
    assert b[1][0]==a[1][0] and b[1][1]>a[1][1]
assert build(revised,revised['spacing'])[-1]
print("Kimono tension and unpinned grip passed")
# Exercise Blender attribute storage and the exact surface map used by playback.
from stitch.live_sculpt import Layer,coordinates,original
sample=bpy.data.meshes.new("Sculpt persistence")
sample.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
sample.update()
garment=bpy.data.objects.new("Live sculpt test",sample)
source=coordinates(sample)
change=np.array([[0.,0.,.012],[.02,.01,0],[0,0,0]])
Layer(garment).store(garment,source,change)
assert np.allclose(original(sample),source)
rot=np.array([[0.,0.,-1.],[0.,1.,0.],[1.,0.,0.]])
moved=source@rot+[1,2,3]
assert np.allclose(Layer(garment).apply(sample,moved),moved+change@rot)
assert np.allclose(original(sample),moved)
sample.clear_geometry()
sample.from_pydata(source.tolist(),[],[(2,1,0)])
sample.update()
assert not Layer(garment).compatible
print("Live sculpt rotation and topology guard passed")
print("Live pattern solver passed")
