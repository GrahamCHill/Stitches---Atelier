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
import glob
original={}
for file in glob.glob('frames/game/top*.npz'):
    with np.load(file) as topo:original[str(topo['name'])]=topo['tri']
panels=dict(np.load('frames/game/faces39.npz'))
materials=dict(np.load('frames/game/mats39.npz'))
uvs=dict(np.load('frames/game/uv39.npz'))
tints={k:np.array(v) for k,v in dict(HOODIE=(.055,.13,.10),JACKET=(.37,.157,.062),CARGO=(.165,.175,.104),GOWN=(.30,.027,.047)).items()}
with np.load('frames/game/final39/17.npz') as data:
    objects={}
    mapping={}
    for name,tag in names.items():
        src=sc.objects[name]
        orig=src.data
        tris=list(orig.loop_triangles)
        ids=np.arange(len(data[name]))
        mapping[name]=ids
        mesh=bpy.data.meshes.new(tag)
        if name in panels:
            indices=panels[name]
            base=tints[tag.split('_')[0]]
            for role,tone in zip(['Twill','Binding','Topstitch','Brass','Cord','Inset'],
                    [base,base*.58,base*1.33,(.68,.39,.14),(.68,.57,.37),(.038,.029,.022)]):
                mat=bpy.data.materials.new(tag+' '+role)
                mat.diffuse_color=(*tone,1)
                mat.metallic=.72 if role=='Brass' else 0
                mat.roughness=.3 if role=='Brass' else .73
                mesh.materials.append(mat)
            matids=materials[name]
            tex=uvs[name].copy()
            # Atlas the separate grids into strips by contiguous face islands.
            starts=np.r_[0,np.where((tex[::6,0]==0)&(tex[::6,1]==0))[0][1:]*6,len(tex)]
            for j,(start,end) in enumerate(zip(starts,starts[1:])):
                tex[start:end,0]=(j+.01+.98*tex[start:end,0])/(len(starts)-1)
        else:
            indices=np.array([tr.vertices[:] for tr in tris])
            assert np.array_equal(indices,original[name])
            for mat in orig.materials:
                if mat:mesh.materials.append(material(mat))
            matids=np.array([tr.material_index for tr in tris],np.int32)
            tex=None
            if orig.uv_layers.active:
                uv=orig.uv_layers.active.data
                tex=np.array([uv[i].uv[:] for t in tris for i in t.loops],np.float32)
        mesh.from_pydata(data[name][ids].tolist(),[],indices.tolist())
        mesh.update()
        mesh.polygons.foreach_set('material_index',matids)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(indices),bool))
        if tex is not None:mesh.uv_layers.new().data.foreach_set('uv',tex.ravel())
        obj=bpy.data.objects.new(tag,mesh)
        src.users_collection[0].objects.link(obj)
        obj['game_track']=name
        obj.shape_key_add(name='Basis')
        objects[name]=obj
for obj in list(sc.objects):
    if obj.type in {'ARMATURE','MESH'} and not obj.get('game_track'):
        bpy.data.objects.remove(obj,do_unlink=True)
for frame in range(18,20 if '--test' in __import__('sys').argv else 103):
    with np.load('frames/game/final39/%d.npz'%frame) as data:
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
sc.frame_set(33)
sc.render.filepath='//frames/game39_'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('frames/testgame.blend' if '--test' in __import__('sys').argv else 'Game39.blend'),compress=True)



