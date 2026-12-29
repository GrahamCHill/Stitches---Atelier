import bpy, os, sys, math
sys.path.insert(0, os.path.abspath("blender"))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx = bpy.context
scene = ctx.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.use_denoising = True
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
world = scene.world = bpy.data.worlds.new("Studio")
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (.035,.047,.068,1)
bpy.ops.object.camera_add(location=(0,-6,0), rotation=(math.pi/2,0,0))
cam = scene.camera = ctx.object
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 4.4
for pos, power in [((-2,-3,4),430),((3,-2,1),180),((0,2,3),520)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light = ctx.object
    light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy = power
    light.data.size = 3
font = bpy.data.fonts.load('C:/Windows/Fonts/segoeui.ttf')
font.pack()
def label(name,x,z,size):
    bpy.ops.object.text_add(location=(x,0,z),rotation=(math.pi/2,0,0))
    t = ctx.object.data
    t.font = font
    t.body = name
    t.align_x = 'CENTER'
    t.size = size

label('S T I T C H E S    /    A T E L I E R      +      1 . 1',0,1.42,.13)
colors = [(.12,.38,.47),(.8,.29,.19),(.49,.21,.39),(.19,.3,.59),
          (.08,.49,.42),(.68,.35,.12),(.37,.29,.67),(.68,.16,.24)]
for index,k in enumerate([0,1,2,5,3,4,6,7]):
    cut,name,_ = stitch.CUTS[k]
    scene.stitch.style = cut
    scene.stitch.density = 32
    for action in ('DRAFT','SEW','GAME'):
        bpy.ops.stitch.build(action=action)
    obj = ctx.object
    obj.name = name
    obj.rotation_euler = (.24,0,.34)
    x = (index%4-1.5)*1.04
    z = .65 if index<4 else -.78
    obj.location = (x,0,z-(max(v.co.z for v in obj.data.vertices)+min(v.co.z for v in obj.data.vertices))/2)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colors[k],1)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*colors[k],1)
    obj.data.materials[0] = mat
    label(name,x,.06 if index<4 else -1.49,.112)
for area in ctx.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays = False
        area.spaces.active.shading.color_type = 'MATERIAL'
ctx.preferences.filepaths.save_version = 0
scene.render.filepath = '//Stitch.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Stitch.blend'),relative_remap=False)
bpy.ops.render.render(write_still=True)
