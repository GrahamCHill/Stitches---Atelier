# SPDX-License-Identifier: GPL-3.0-or-later
"""Render the two audited simulations on matching cameras."""
import bpy, sys, math
import numpy as np
from pathlib import Path

if not bpy.app.background:raise RuntimeError("Use a factory background session")
root=Path(__file__).resolve().parents[2]/'frames'/('transition' if '--transition' in sys.argv else 'relax')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading
sh.light='STUDIO'
sh.studio_light='paint.sl'
sh.color_type='VERTEX'
sh.show_specular_highlight=False
sh.show_object_outline=False
sh.show_cavity=False
sc.display.render_aa='5'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.73,.77,.795)
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1260
sc.render.resolution_y=774
sc.render.resolution_percentage=100
cam=bpy.data.cameras.new('Comparison')
cam.type='ORTHO'
cam.ortho_scale=6.64
ob=bpy.data.objects.new('Camera',cam)
sc.collection.objects.link(ob)
ob.location=(0,-6,.94)
ob.rotation_euler.x=math.pi/2
sc.camera=ob
meshes={}
for row,folder in enumerate(['before','after']):
    base=np.load(root/folder/'base.npz')
    sample=np.load(root/folder/'001.npz')
    for key in ('body','x'):
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(sample[key].tolist(),[],base['body' if key=='body' else 'faces'].tolist())
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        colors=mesh.color_attributes.new(name='Stretch',type='FLOAT_COLOR',domain='POINT')
        mesh.color_attributes.active_color=colors
        rgba=np.tile(np.array([.36,.31,.266,1.],'f'),(len(mesh.vertices),1))
        if key=='body':
            x,y,z=sample[key].T
            rgba[(z<1.03)&(abs(x)<.32)]=[.023,.037,.052,1.]
        else:
            rgba[:]=[.21,.048,.029,1]
            for j in (0,3,5,7,10):
                start=len(sample['rgba'])+j*64
                rgba[start:start+64]=[.78,.38,.095,1]
        colors.data.foreach_set('color',rgba.ravel())
        meshes[row,key]=(mesh,colors,rgba)
        for view in range(3):
            o=bpy.data.objects.new(folder+' '+key,mesh)
            sc.collection.objects.link(o)
            o.location=((view-1)*2.16,0,(.5-row)*2.04)
            o.rotation_euler.z=view*math.pi/2

for f in range(18,19 if '--proof' in sys.argv else 104):
    for row,folder in enumerate(['before','after']):
        frame=np.load(root/folder/f'{f:03}.npz')
        for key in ('body','x'):
            mesh,colors,rgba=meshes[row,key]
            mesh.vertices.foreach_set('co',frame[key].astype('f').ravel())
            if key=='x':
                rgb=frame['rgba']
                rgba[:len(rgb),:3]=rgb[:,:3]**1.8
                colors.data.foreach_set('color',rgba.ravel())
            mesh.update()
    sc.render.filepath=str(root/f'compare{f:03}.png')
    bpy.ops.render.render(write_still=True)

