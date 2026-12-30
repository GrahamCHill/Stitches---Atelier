import bpy,sys,io,zlib
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path[:0]=['blender','blender/examples']
import stitch
from stitch.live_blocks import draft
from stitch.block_finish import finish,PALETTE
from stitch.printing import print_at
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
sc.render.engine='CYCLES'
sc.cycles.samples=28
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.render.resolution_x=1800
sc.render.resolution_y=1200
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.world=bpy.data.worlds.new('Warm studio')
sc.world.color=(.087,.08,.07)
try:
 pref=ctx.preferences.addons['cycles'].preferences
 pref.compute_device_type='OPTIX'
 pref.get_devices()
 for dev in pref.devices:dev.use=dev.type=='OPTIX'
 if any(dev.use for dev in pref.devices):sc.cycles.device='GPU'
except Exception:pass
def aim(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=sc.camera=ctx.object
cam.data.type='ORTHO'
for loc,power,size,col in [((-.78,-.32,1.86),22,.62,(1,.92,.82)),((.9,-1,1.6),11,.85,(.84,.91,1)),((.48,.46,2.2),25,.55,(1,.83,.65))]:
 bpy.ops.object.light_add(type='AREA',location=loc)
 lamp=ctx.object
 aim(lamp,(0,0,1.2))
 lamp.data.energy=power
 lamp.data.color=col
 lamp.data.shape='DISK'
 lamp.data.size=size
def material(name,color,metal=0,rough=.75):
 m=bpy.data.materials.new(name)
 m.diffuse_color=(*color,1)
 m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF")
 bs.inputs['Base Color'].default_value=(*color,1)
 bs.inputs['Metallic'].default_value=metal
 bs.inputs['Roughness'].default_value=rough
 return m
game="--game" in sys.argv
if game:
 packed=io.BytesIO(Path("godot/live/trim0.dat").read_bytes())
 def game_trim(points,metal):
  def array(t):
   return np.frombuffer(packed.read(int.from_bytes(packed.read(4),"little")),t).reshape(-1,3)
  indices,params,triangles,colors=array("i"),array("f"),array("i"),array("f")
  a,b,c=points[indices].transpose(1,0,2)
  n=np.cross(b-a,c-a)
  u,v,h=params.T[:,:,None]
  verts=a+(b-a)*u+(c-a)*v+n*h/np.maximum(1e-10,np.linalg.norm(n,axis=1,keepdims=True))
  ob=stitch.create(ctx,"Runtime trim",verts.tolist(),triangles.tolist(),(0,0,0))
  palette,ids=np.unique(colors,axis=0,return_inverse=True)
  for color in palette:
   brass=color[0]>.84 and color[1]<.68 and color[2]<.36
   ob.data.materials.append(metal if brass else fabric("Trim",color**2.2))
  ob.data.polygons.foreach_set("material_index",np.ascontiguousarray(ids.ravel()[triangles[:,0]],dtype="i"))
  for face in ob.data.polygons:face.use_smooth=True
  return [ob]
raw=io.BytesIO(zlib.decompress(Path('godot/live/block0.dat').read_bytes()[4:]))
def read(t='i'):return np.frombuffer(raw.read(int.from_bytes(raw.read(4),'little')),dtype=t)
read()
for cut in ['BODY','HOODIE','JACKET','CARGO','DRESS']:
 f=read().reshape(-1,3)
 x=read('f').reshape(-1,3)[:,[0,2,1]]*[1,-1,1]
 o=stitch.create(ctx,cut,x.tolist(),f.tolist(),(0,0,0))
 m=o.data
 for face in m.polygons:face.use_smooth=True
 if cut=='BODY':
  m.materials.append(material('Ceramic',(.11,.082,.067)))
  continue
 if cut=='DRESS':
  for _ in range(3):read()
 ids,uv,rev,base=read(),read('f').reshape(-1,2),read().reshape(-1,3)[:,::-1],int(read()[0])
 layer=m.uv_layers.new()
 layer.data.foreach_set('uv',np.ascontiguousarray(uv[rev].ravel()))
 if not game:
  sub=o.modifiers.new('Studio smoothing','SUBSURF')
  sub.render_levels=2
 from macro_trim import trim,fabric
 if not game and len(sys.argv)>1 and '--' in sys.argv and cut not in sys.argv[sys.argv.index('--')+1:]:
  o.hide_render=True
  continue
 mat=fabric(cut,dict(HOODIE=(.021,.044,.076),JACKET=(.26,.061,.019),CARGO=(.12,.15,.072),DRESS=(.275,.025,.055))[cut])
 m.materials.append(mat)
 metal=material('Antique brass',(.53,.294,.105),.86,.29)
 if cut in ['JACKET','CARGO']:
  m.materials.append(metal if cut=='JACKET' else fabric('Gusset',(.08,.098,.044),620))
  for face in m.polygons:
   if min(face.vertices)>=base:face.material_index=1
 details=game_trim(x,metal) if game else trim(o,cut,metal)
 ctx.view_layer.update()
 if game and sys.argv[sys.argv.index('--game')+1:] and cut not in sys.argv[sys.argv.index('--game')+1:]:
  o.hide_render=True
  for item in details:item.hide_render=True
  continue
 for label,at,loc,width in [
    ('HOODIE',(0,-.145,1.407),(.30,-1.25,1.71),.350),
    ('REAR',(0,.08,1.652),(.43,1.52,1.97),.635),
    ('JACKET',(.039,-.16,1.303),(-.64,-1.25,1.83),.272),
    ('CARGO',(.242,.0,.739),(1.67,-.49,1.36),.286),
    ('DRESS',(0,-.129,1.125),(.45,-1.35,1.43),.242)]:
  if cut!=('HOODIE' if label=='REAR' else label):continue
  cam.location=loc
  aim(cam,at)
  cam.data.ortho_scale=width
  sc.render.filepath=str(Path('artifacts',label+('-game.png' if game else '-tailoring.png')).resolve())
  bpy.ops.render.render(write_still=True)
 o.hide_render=True
 for item in details:item.hide_render=True
