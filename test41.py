import bpy,sys,os,zipfile,tempfile
with tempfile.TemporaryDirectory(dir=os.getcwd()) as root:
    zipfile.ZipFile("stitch_studio-4.1.0.zip").extractall(os.path.join(root,'stitch'))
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
    stitch.unregister()
