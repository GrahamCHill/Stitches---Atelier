from pathlib import Path
prefix = Path('blender/examples/gallery.py').read_text(encoding='utf-8-sig').split("label('S T")[0]
exec(prefix)
cam.data.ortho_scale = 6.8
scene.render.resolution_x=1800
scene.render.resolution_y=990
scene.cycles.samples=4
label('S T I T C H E S   /   A T E L I E R      2 . 0',0,1.59,.17)
cuts=['HOODIE','TEE','JACKET','GOWN','CARGO','CROP','HANG','FOLD']
titles=['Hoodie','Oversized tee','Open jacket','Sleeved dress','Cargo trousers','V-neck crop','Hung tee','Folded tee']
colors=[(.18,.32,.67),(.07,.42,.38),(.46,.19,.09),(.51,.15,.28),(.23,.32,.14),(.63,.24,.11),(.07,.42,.38),(.07,.42,.38)]
for k,cut in enumerate(cuts):
    scene.stitch.style = 'TEE' if k>5 else cut
    scene.stitch.density = 40
    scene.stitch.angle = .92 if k<4 else 0
    for action in ('DRAFT','SEW','GAME'):
        bpy.ops.stitch.build(action=action)
    obj = ctx.object
    if k>5:
        bpy.ops.stitch.tool(action=cut)
        obj.hide_render = True
        obj.hide_set(True)
        obj = ctx.object
    obj.name = titles[k]
    obj.modifiers.new("Preview smoothing",'SUBSURF').render_levels=1
    obj.modifiers.new("Fabric edge",'SOLIDIFY').thickness=.002
    obj.rotation_euler = (1.22 if k==7 else .12,0,.18 if k!=4 else .48)
    x = (k%4-1.5)*1.66
    z = .76 if k<4 else -.91
    scale = [1.26,1.32,1.35,1.18,1.12,1.68,1.16,2.15][k]
    obj.scale = (scale,)*3
    ctx.view_layer.update()
    coords = [obj.matrix_world.to_3x3() @ v.co for v in obj.data.vertices]
    obj.location = (x,-sum(v.y for v in coords)/len(coords),z-(max(v.z for v in coords)+min(v.z for v in coords))/2)
    mat = bpy.data.materials.new(titles[k])
    mat.diffuse_color = (*colors[k],1)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mat.diffuse_color
    obj.data.materials[0] = mat
    label(titles[k],x,.015 if k<4 else -1.68,.156)
for area in ctx.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays = False
        area.spaces.active.shading.color_type = 'MATERIAL'
ctx.preferences.filepaths.save_version=0
scene.render.filepath='//Stitch-2.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Stitch-2.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
