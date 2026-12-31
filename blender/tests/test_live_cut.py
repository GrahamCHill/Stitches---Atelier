# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys,bpy,bmesh
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
s=ctx.scene.stitch
s.density=20
for style,*_ in stitch.CUTS:
    s.style=style
    bpy.ops.stitch.live_cut(action='FLAT')
    src=ctx.object
    obj=src['atelier_preview']
    count=len(obj.data.vertices)
    def borders(mesh):
        b=bmesh.new()
        b.from_mesh(mesh)
        n=sum(e.is_boundary for e in b.edges)
        b.free()
        return n
    edges=borders(obj.data)
    graph=ctx.evaluated_depsgraph_get()
    initial=obj.evaluated_get(graph).data
    print(style,len(initial.vertices),count,flush=True)
    assert len(initial.vertices)==count
    bpy.ops.object.mode_set(mode='EDIT')
    bm=bmesh.from_edit_mesh(src.data)
    tag=bm.edges.layers.int['cut_seam']
    edge=next(e for e in bm.edges if e[tag])
    bmesh.ops.subdivide_edges(bm,edges=[edge],cuts=1)
    v=next(v for v in bm.verts if not v.is_boundary)
    before=v.co.copy()
    bmesh.update_edit_mesh(src.data)
    ctx.view_layer.update()
    original=[v.co.copy() for v in obj.evaluated_get(graph).data.vertices]
    v.co.z+=.005
    bmesh.update_edit_mesh(src.data)
    ctx.view_layer.update()
    current=obj.evaluated_get(graph).data.vertices
    assert len(current)==count+1
    assert max((v.co-old).length for v,old in zip(current,original))>.004
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.stitch.live_cut(action='SEW')
    obj=ctx.object
    assert obj.modifiers['Drape'].settings.vertex_group_mass=='Anchors'
    assert any(v.groups for v in obj.data.vertices)
    print('joined',len(obj.data.vertices),borders(obj.data),edges,flush=True)
    assert len(obj.data.vertices)==count+1
    assert edges==borders(obj.data)
# Pair two equal-length portions of a cut, subdividing just one side.
s.style='JACKET'
bpy.ops.stitch.live_cut(action='FLAT')
src=ctx.object
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_mode(type='EDGE')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(src.data)
bm.verts.ensure_lookup_table()
n,rows=map(int,src['draft'][:2])
start=src['front_copy']
for j in range(3):
    for a,b in [(j*(n+1)+n//2,(j+1)*(n+1)+n//2),(start+j,start+j+1)]:
        edge=bm.edges.get((bm.verts[a],bm.verts[b]))
        edge.select_set(True)
bmesh.update_edit_mesh(src.data)
bpy.ops.stitch.cut_seam()
bmesh.ops.subdivide_edges(bm,edges=[edge],cuts=1)
bmesh.update_edit_mesh(src.data)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.stitch.live_cut(action='SEW')
assert len(ctx.object.data.vertices)<len(src['atelier_preview'].data.vertices)
print('Paired placket passed')
for kind in ('CURTAIN','CUSHION','THROW'):
    ctx.scene.frame_set(1)
    bpy.ops.stitch.interior(kind=kind,width=.68,height=.55,depth=.15,spacing=.03,folds=4)
    src=ctx.object
    bpy.ops.stitch.live_cut(action='SEW')
    obj=ctx.object
    cloth=obj.modifiers['Drape']
    print(kind,cloth.settings.vertex_group_mass,list(obj.vertex_groups.keys()),borders(obj.data),flush=True)
    if kind=='CUSHION':
        assert cloth.settings.use_pressure and borders(obj.data)==0
    elif kind=='THROW':
        assert not cloth.settings.vertex_group_mass and borders(obj.data)>0
    else:
        assert cloth.settings.vertex_group_mass=='Rod' and borders(obj.data)>0
    import math
    for i in range(1,9):
        ctx.scene.frame_set(i)
        mesh=obj.evaluated_get(ctx.evaluated_depsgraph_get()).data
        if kind=='CUSHION':
            shell=bmesh.new()
            shell.from_mesh(mesh)
            assert shell.calc_volume(signed=True)>.012
            shell.free()
        assert all(math.isfinite(v.co.length) and v.co.length<2. for v in mesh.vertices)
    bpy.ops.stitch.live_cut(action='EDIT')
    assert ctx.object==src and not src.hide_get()
    print(kind,'passed')
# Draw an independent triangular panel, place it, then edit its topology.
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_mode(type='VERT')
bpy.ops.mesh.select_all(action='DESELECT')
bm=bmesh.from_edit_mesh(src.data)
triangle=bm.faces.new([bm.verts.new(co) for co in [(1,0,0),(1.1,0,0),(1.1,0,.1)]])
triangle.select_set(True)
bmesh.update_edit_mesh(src.data)
ctx.scene.cursor.location=(0,0,.5)
bpy.ops.stitch.place_panel()
assert src.vertex_groups.get('Panel')
bmesh.ops.subdivide_edges(bm,edges=list(triangle.edges),cuts=1)
bmesh.update_edit_mesh(src.data)
ctx.view_layer.update()
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.stitch.live_cut(action='SEW')
assert max(v.co.z for v in ctx.object.data.vertices)>.55
print('Live cuts passed')
