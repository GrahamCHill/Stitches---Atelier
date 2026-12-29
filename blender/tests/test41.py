import bpy,sys,os,zipfile,tempfile
with tempfile.TemporaryDirectory(dir=os.getcwd()) as root:
    from pathlib import Path
    archive, = Path.cwd().glob("stitch_studio-*.zip")
    with zipfile.ZipFile(archive) as package:
        package.extractall(os.path.join(root,'stitch'))
    sys.path.insert(0,root)
    import stitch
    stitch.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i,name in enumerate(('SOCKS','KIMONO','SURCOAT','CUIRASS','PAULDRONS','BRACERS','GREAVES')):
        bpy.context.scene.cursor.location.x=(i-3)*1.5
        assert bpy.ops.stitch.costume(style=name)=={'FINISHED'}
        pieces=bpy.context.object.children
        print(name,len(pieces))
        assert pieces and all(p.data.uv_layers.active and not p.data.validate() for p in pieces)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Costume41.blend'))
    import bmesh
    for style,_ in stitch.footwear.STYLES:
        assert bpy.ops.stitch.footwear(style=style,foot='PAIR')=={'FINISHED'}
        pair=bpy.context.selected_objects
        assert {o['foot_side'] for o in pair}=={'L','R'}
        for shoe in pair:
            assert shoe.data.uv_layers.active and not shoe.data.validate()
            bm=bmesh.new()
            bm.from_mesh(shoe.data)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            assert min(f.calc_area() for f in bm.faces)>1e-12
            bm.free()
        print(style, 'paired shoes OK')
    stitch.unregister()
