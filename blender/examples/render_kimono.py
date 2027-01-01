# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the audited kimono_motion.py frames in Blender Workbench."""
import bpy,math,sys,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'frames'/('sculpt-motion' if '--sculpt' in sys.argv else 'kimotion')
if not bpy.app.background:raise RuntimeError("Use Blender background mode")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.light='STUDIO'
sc.display.shading.color_type='MATERIAL'
sc.display.shading.show_cavity=True
sc.display.shading.cavity_type='WORLD'
sc.display.shading.show_object_outline=False
sc.world=bpy.data.worlds.new('Background')
sc.world.color=(.68,.72,.76)
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1200
sc.render.resolution_y=640
sc.render.resolution_percentage=100
cam=bpy.data.cameras.new('Orthographic')
cam.type='ORTHO'
cam.ortho_scale=3.96
obj=bpy.data.objects.new('Camera',cam)
sc.collection.objects.link(obj)
obj.location=(0,-6,.94)
obj.rotation_euler.x=math.pi/2
sc.camera=obj
base=np.load(root/'base.npz')
meshes={}
for key,faces in [('body',base['body']),('x',base['faces'])]:
    mesh=bpy.data.meshes.new(key)
    points=np.load(root/'001.npz')[key]
    mesh.from_pydata(points.tolist(),[],faces.tolist())
    mesh.update()
    for rgb in [(.045,.112,.214),(.028,.045,.103),(.92,.53,.15),(.53,.074,.046),(.56,.395,.264),(.032,.042,.064)]:
        m=bpy.data.materials.new('Atelier')
        m.diffuse_color=(*rgb,1)
        mesh.materials.append(m)
    for i,p in enumerate(mesh.polygons):
        p.material_index=int(base['materials'][i]) if key=='x' else (5 if p.center.z<1.03 and abs(p.center.x)<.32 else 4)
        p.use_smooth=True
    meshes[key]=mesh
    for i in range(3):
        ob=bpy.data.objects.new(key,mesh)
        sc.collection.objects.link(ob)
        ob.location.x=(i-1)*1.3
        ob.rotation_euler.z=i*math.pi/2
for f in range(18,104):
    frame=np.load(root/f'{f:03}.npz')
    for k,m in meshes.items():
        m.vertices.foreach_set('co',frame[k].astype('f').ravel())
        m.update()
    sc.render.filepath=str(root/f'img{f:03}.png')
    bpy.ops.render.render(write_still=True)
