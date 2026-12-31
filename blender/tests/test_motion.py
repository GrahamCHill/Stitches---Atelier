import bpy,sys,os,json,struct,tempfile
sys.path.insert(0, os.path.abspath("blender"))
import stitch
stitch.register()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Motion.blend'))
ctx=bpy.context
sc=ctx.scene
roots=[o for o in sc.objects if o.get('stitch_motion')]
assert len(roots)==2
for f in range(1,86):
    sc.frame_set(f)
    if f in (8,26,44,81):
        for o in roots:
            vs=o.evaluated_get(ctx.evaluated_depsgraph_get()).data.vertices
            rows=stitch.closures.pairs(o) if o.get('stitch_motion')=='ZIP' else [b['stitch_pair'] for b in stitch.closures.row_items(o)]
            gaps=[(vs[a].co-vs[b].co).length for a,b in rows]
            if o.get('stitch_motion')=='BUTTON':
                gaps=[vs[b].co.x-vs[a].co.x for a,b in rows]
                if f==44:
                    assert max(gaps)<-.020,gaps
                    assert all(vs[b].co.y-vs[a].co.y>.003 for a,b in rows)
            elif f==44: assert max(gaps)<.001
            if f in (8,81): assert min(gaps)>.06
            if f==26: assert min(gaps)<.001 and max(gaps)>.06
print("Reopened playback passed",flush=True)
sc.frame_set(1)
for o in sc.objects:
    o.select_set(o in roots or o.name.startswith('A-pose'))
s=sc.stitch
s.engine_separate=False
s.engine_clip=True
s.engine_step=4
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as folder:
    s.folder=folder
    for fmt in ['GLB','FBX','OBJ']:
        s.engine_format=fmt
        assert bpy.ops.stitch.engine_export()=={'FINISHED'}
        path=next(Path(folder).glob('*.'+fmt.lower()))
        print(fmt,path.stat().st_size,flush=True)
        if fmt=='GLB':
            raw=path.read_bytes()
            doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
            assert len(doc['animations'])==1 and len(doc['animations'][0]['channels'])>=11
            assert any(c['target']['path']=='weights' for a in doc['animations'] for c in a['channels'])
        if fmt!='OBJ' and '--save' in sys.argv:
            import shutil
            shutil.copyfile(path,'Runway.'+fmt.lower())
    for fmt,op in [('fbx',bpy.ops.import_scene.fbx),('glb',bpy.ops.import_scene.gltf)]:
        path=next(Path(folder).glob('*.'+fmt))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps=15
        op(filepath=str(path))
        moving=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data]
        assert len(moving)==11,len(moving)
        pull=next(o for o in moving if 'pull' in o.name)
        def height(frame):
            bpy.context.scene.frame_set(frame)
            p=pull.evaluated_get(bpy.context.evaluated_depsgraph_get())
            return (p.matrix_world@p.data.vertices[0].co).z
        heights=[height(i) for i in (5,44,84)]
        print(fmt,heights,flush=True)
        assert heights[1]>max(heights[0],heights[2])+.45
