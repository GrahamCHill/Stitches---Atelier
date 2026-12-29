"""Blender 5.1, Fit37-cache.blend. Smoke-test the installed archive on the actual patterns."""
import bpy, os, sys, json, numpy as np, tempfile, zipfile
from pathlib import Path
with tempfile.TemporaryDirectory(dir=os.getcwd()) as root:
    with zipfile.ZipFile('stitch_studio-4.0.0.zip') as z:
        z.extractall(Path(root)/'stitch_studio')
    sys.path.insert(0,root)
    import stitch_studio
    stitch_studio.register()
    ctx=bpy.context
    sc=ctx.scene
    groups=json.load(open('frames/game/groups.json'))
    bodies={name:len(sc.objects[name].data.polygons) for _,name,_,_ in groups.values()}
    sc.frame_start,sc.frame_end=62,64
    sc.frame_set(63)
    for cut,(source,body,parts,_) in groups.items():
        ob=sc.objects[source]
        ctx.view_layer.objects.active=ob
        assert bpy.ops.stitch.bake_clearance(trim='KEEP',animate=True)=={'FINISHED'}
        copy=ctx.object
        assert copy!=ob and len(copy.children)==len(parts) and sc.frame_current==63
        assert all(len(o.data.shape_keys.key_blocks)==3 for o in [copy,*copy.children])
        assert len(copy.data.vertices)==len(ob.data.vertices)
        assert len(copy.data.polygons)==len(ob.data.loop_triangles)
        assert np.array_equal([p.vertices[:] for p in copy.data.polygons],[p.vertices[:] for p in ob.data.loop_triangles])
        for child in ob.children:
            if child.type!='MESH':continue
            game=next(c for c in copy.children if c.name.startswith(child.name+' • fitted game'))
            assert len(game.data.vertices)==len(child.data.vertices)
            assert np.array_equal([p.vertices[:] for p in game.data.polygons],[p.vertices[:] for p in child.data.loop_triangles])
            assert list(game.data.materials)==list(child.data.materials)
            assert np.array_equal([p.material_index for p in game.data.polygons],[p.material_index for p in child.data.loop_triangles])
        report=json.loads(bpy.data.texts[copy['stitch_clearance']].as_string())
        print(cut, {k:sum(v.values()) for k,v in report.items()},flush=True)
        assert len(report)==3
        print('REMAINDER', {k:v for k,v in report['63'].items() if v},flush=True)
        assert not any(any(row.values()) for row in report.values())
        assert bpy.ops.stitch.audit_game()=={'FINISHED'}
    ob=sc.objects[groups['JACKET'][0]]
    ctx.view_layer.objects.active=ob
    assert bpy.ops.stitch.bake_clearance(trim='KEEP',animate=False)=={'FINISHED'}
    assert len(ctx.object.children)==len(groups['JACKET'][2])
    assert all(not sc.objects[name].hide_render and len(sc.objects[name].data.polygons)==n for name,n in bodies.items())
    stitch_studio.unregister()
    print('BAKE TEST COMPLETED')



