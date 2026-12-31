# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch
s.density=22
for cut,*_ in stitch.CUTS:
    s.style=cut
    bpy.ops.stitch.build(action='DRAFT')
    src=ctx.object
    ids=[v.groups[0].group for v in src.data.vertices]
    assert len(set(ids))=={'JACKET':5,'HOODIE':6,'CARGO':4,'TEE':4,'GOWN':4}.get(cut,2),cut
    assert all(len({ids[i] for i in f.vertices})==1 for f in src.data.polygons)
    ref=stitch.sew(ctx,src,reference=True)
    for group in src.vertex_groups:
        verts=[v for v in src.data.vertices if ids[v.index]==group.index]
        target=verts[len(verts)//2]
        target.co.z+=.008
        stitch.sew(ctx,src)
        mesh=ctx.object.data
        assert len(mesh.vertices)==len(ref)
        assert max((v.co-p).length for v,p in zip(mesh.vertices,ref))>.001,(cut,group.name)
        target.co.z-=.008
    print(cut,len(src.vertex_groups))
print("All preset pieces passed")
