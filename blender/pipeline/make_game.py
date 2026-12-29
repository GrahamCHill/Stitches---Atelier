"""Assemble the exact tested triangle indices with per-frame morph targets."""
import os,json,bpy,numpy as np
from mathutils import Matrix
sc=bpy.context.scene
ctx=bpy.context
ctx.preferences.filepaths.save_version=0
sc.frame_start=17
sc.frame_end=102
sc.frame_set(17)
groups=json.load(open('frames/game/groups.json'))
names={}
for cut,(base,body,parts,shoes) in groups.items():
    names[base]=cut
    for index,x in enumerate(parts):names[x]=cut+'_'+str(index+1)+'_'+x.split(' • ')[-1].split('.')[0].replace(' ','_')
    if cut!='TEE':
        names[body]=cut+'_Model'
        for index,x in enumerate(shoes):names[x]=cut+'_Shoe'+str(index)
def material(old):
    m=bpy.data.materials.new(old.name+' Game')
    m.diffuse_color=old.diffuse_color
    m.roughness=.76
    return m
with np.load('frames/game/export17.npz') as data:
    objects={}
    mapping={}
    for name,tag in names.items():
        src=sc.objects[name]
        orig=src.data
        tris=list(orig.loop_triangles)
        if tag.endswith('_Model'):
            mask=np.load('frames/game/'+name+'.npy')
            tris=[t for t,keep in zip(tris,mask) if keep]
        ids,indices=np.unique(np.array([tr.vertices[:] for tr in tris]),return_inverse=True)
        mapping[name]=ids
        mesh=bpy.data.meshes.new(tag)
        mesh.from_pydata(data[name][ids].tolist(),[],indices.reshape(-1,3).tolist())
        mesh.update()
        for mat in orig.materials:
            if mat:mesh.materials.append(material(mat))
        mesh.polygons.foreach_set('material_index',np.array([tr.material_index for tr in tris],np.int32))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(tris),bool))
        if orig.uv_layers.active:
            uv=orig.uv_layers.active.data
            mesh.uv_layers.new().data.foreach_set('uv',np.array([uv[i].uv[:] for t in tris for i in t.loops],np.float32).ravel())
        obj=bpy.data.objects.new(tag,mesh)
        src.users_collection[0].objects.link(obj)
        obj['game_track']=name
        obj.shape_key_add(name='Basis')
        objects[name]=obj
for obj in list(sc.objects):
    if obj.type in {'ARMATURE','MESH'} and not obj.get('game_track'):
        bpy.data.objects.remove(obj,do_unlink=True)
for frame in range(18,20 if '--test' in __import__('sys').argv else 103):
    with np.load('frames/game/export%d.npz'%frame) as data:
        for name,obj in objects.items():
            key=obj.shape_key_add(name='Pose_%03d'%frame,from_mix=False)
            key.data.foreach_set('co',data[name][mapping[name]].ravel())
            for f in range(frame-1,frame+2):
                key.value=float(f==frame)
                key.keyframe_insert('value',frame=f)
for obj in objects.values():
    for layer in obj.data.shape_keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
sc.frame_set(18)
sc.render.filepath='//frames/game38_'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('frames/testgame.blend' if '--test' in __import__('sys').argv else 'Game38.blend'),compress=True)

