# SPDX-License-Identifier: GPL-3.0-or-later
"""Topology-preserving runtime cloth, no simulation sampling."""
import json
from pathlib import Path
import bpy
from . import closures as c, anchors


def write(obj,path):
    mod=c.cloth(obj)
    if not mod:raise ValueError('Select a live garment')
    rigid=anchors.metadata(obj)
    pinned={v[0] for item in rigid for v in item["vertices"]}
    mesh=obj.data
    group=obj.vertex_groups.get(obj.get('stitch_pin_source',mod.settings.vertex_group_mass))
    mesh.calc_loop_triangles()
    tris=[tuple(t.vertices) for t in mesh.loop_triangles]
    faces=[tuple(f.vertices) for f in mesh.polygons]
    edges={tuple(sorted((a,b))) for t in tris for a,b in zip(t,t[1:]+t[:1])}
    for f in faces:
        if len(f)==4:edges.add(tuple(sorted((f[1],f[3]))))
    tag=mesh.attributes.get(c.TAG)
    seams=[tuple(e.vertices) for e in mesh.edges if e.is_loose and not (tag and tag.data[e.index].value)]
    links=[]
    kind=obj.get('stitch_motion')
    if kind=='ZIP' or 'stitch_zipped' in obj:
        pairs=c.pairs(obj)
        if obj.get('stitch_reverse'):pairs.reverse()
        links=[(*pair,-1) for pair in pairs]
    else:
        for button in c.row_items(obj):
            if 'stitch_pair' in button:
                links.append((*button['stitch_pair'],button.get('stitch_channel','')))
        links.sort(key=lambda p:(p[2],-mesh.vertices[p[0]].co.z))
        links=[(a,b,i) for i,(a,b,_) in enumerate(links)]
    rows=[f'STC1 {len(mesh.vertices)} {len(tris)} {len(edges)+len(seams)} {len(links)}']
    skin=[]
    arm=obj.find_armature()
    groups={g.index:g.name for g in obj.vertex_groups if arm and g.name in arm.data.bones}
    for v in mesh.vertices:
        w=next((g.weight for g in v.groups if group and g.group==group.index),0)
        if v.index in pinned:w=1.
        x,y,z=v.co
        rows.append(f'{x:.7f} {z:.7f} {-y:.7f} {w:.5f}')
        skin.append([[groups[g.group],round(g.weight,6)] for g in v.groups if g.group in groups])
    for a,b,d in tris:rows.append(f'{a} {b} {d}')
    for a,b in sorted(edges):rows.append(f'{a} {b} {(mesh.vertices[a].co-mesh.vertices[b].co).length:.8f}')
    for a,b in seams:rows.append(f'{a} {b} 0')
    for a,b,k in links:rows.append(f'{a} {b} {k}')
    meta=dict(garment=obj.name,rigid_blender_local=rigid,units='metres',axes='X right, Y up, Z forward',world_from_blender_local=[list(r) for r in obj.matrix_world],
              weights=skin,channels=list(obj.get('stitch_channels',[])),
              uv=[list(mesh.uv_layers.active.data[i].uv) for t in mesh.loop_triangles for i in t.loops] if mesh.uv_layers.active else [])
    path.write_text('\n'.join(rows)+'\n',encoding='ascii')
    path.with_suffix('.skin.json').write_text(json.dumps(meta),encoding='utf8')


class STITCH_OT_live(bpy.types.Operator):
    bl_idname='stitch.export_live'
    bl_label='Export interactive cloth (.stc)'
    def execute(self,ctx):
        folder=ctx.scene.stitch.folder
        try:
            if not folder or (folder.startswith('//') and not bpy.data.filepath):
                raise ValueError('Choose an absolute output directory or save first')
            dest=Path(bpy.path.abspath(folder))
            items=[o for o in ctx.selected_objects if c.cloth(o)]
            if not items:raise ValueError('Select live cloth meshes')
            dest.mkdir(exist_ok=True,parents=True)
            for o in items:
                stem=bpy.path.clean_name(o.name)
                path=dest/(stem+'.stc')
                i=0
                while path.exists() or path.with_suffix('.skin.json').exists():
                    i+=1
                    path=dest/(stem+f'_{i}.stc')
                write(o,path)
            self.report({'INFO'},f'Wrote {len(items)} simulation meshes to {dest}')
        except (OSError,ValueError) as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        return {'FINISHED'}
