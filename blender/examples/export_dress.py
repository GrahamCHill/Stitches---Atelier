# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in factory-startup Blender from the project root to test both FBX presets."""
import io
import json
import sys
import tempfile
import zlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stitch


def read(stream, dtype='i'):
    return np.frombuffer(stream.read(int.from_bytes(stream.read(4),'little')),dtype=dtype)


def material(name,color):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.)
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
    return mat


def surface(name, points, faces):
    verts=points[:,[0,2,1]]*[1,-1,1]
    obj=stitch.create(bpy.context,name,verts.tolist(),faces.tolist(),(0,0,0))
    for face in obj.data.polygons: face.use_smooth=True
    return obj


stitch.register()
base=Path('godot/live')
block=io.BytesIO(zlib.decompress((base/'block0.dat').read_bytes()[4:]))
trim=io.BytesIO((base/'trim0.dat').read_bytes())
read(block)
read(block)
read(block)
for cut in ('HOODIE','JACKET','CARGO','DRESS'):
    faces=read(block).reshape(-1,3)
    x=read(block,'f').reshape(-1,3)
    if cut=='DRESS':
        for _ in range(3):read(block)
    ids=read(block)
    uv=read(block,'f').reshape(-1,2)
    reverse=read(block).reshape(-1,3)[:,::-1]
    read(block)
    anchors,params,tri,colors=[read(trim,t).reshape(-1,3) for t in ('i','f','i','f')]

dress=surface('Atelier_Dress',x,faces)
layer=dress.data.uv_layers.new()
layer.data.foreach_set('uv',np.ascontiguousarray(uv[reverse].ravel()))
mat=material('Rose',(.45,.025,.072))
dress.data.materials.append(mat)
a,b,c=x[anchors].transpose(1,0,2)
n=np.cross(b-a,c-a)
u,v,h=params.T[:,:,None]
detail=surface('Belt_and_trim',a+(b-a)*u+(c-a)*v+n*h/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-10),tri)
palette,indices=np.unique(colors,axis=0,return_inverse=True)
for color in palette:
    detail.data.materials.append(material("Trim",color**2.2))
detail.data.polygons.foreach_set('material_index',np.ascontiguousarray(indices.ravel()[tri[:,0]],dtype='i'))
detail.parent=dress
settings=bpy.context.scene.stitch
out=Path('artifacts')
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    settings.folder=tmp
    image=folder/'Rose.png'
    image.write_bytes((base/'DRESS_block.dat').read_bytes())
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(image))
    mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    for fmt,label in [('UNITY','Unity'),('UNREAL','Unreal')]:
        stitch.cascadeur.restore(bpy.context,[dress],dress)
        settings.engine_format=fmt
        assert bpy.ops.stitch.engine_export()=={'FINISHED'}
        package,=(folder/label).iterdir()
        manifest=json.loads((package/'atelier.json').read_text())
        model=package/manifest['model']
        before=set(bpy.data.objects)
        assert bpy.ops.import_scene.fbx(filepath=str(model))=={'FINISHED'}
        added=set(bpy.data.objects)-before
        assert sorted(len(o.data.polygons) for o in added if o.type=='MESH')==sorted([len(faces),len(tri)])
        with ZipFile(out/(label+'-Dress.zip'),'w',ZIP_DEFLATED) as z:
            for p in package.rglob('*'):
                if p.is_file():z.write(p,p.relative_to(package))
        print(label,'dress and attached trim verified',len(faces),len(tri))

