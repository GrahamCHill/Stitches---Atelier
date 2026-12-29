"""Export the six footwear pairs, sport kits and sampled bone transforms for Godot."""
from pathlib import Path
import sys,struct
import numpy as np
import bpy
from mathutils import Matrix, Vector
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'blender'),str(root/'blender/examples')]
import stride,stitch
bpy.ops.wm.read_factory_settings(use_empty=True)
stitch.register()
ctx=bpy.context
sc=ctx.scene
cases=[('asian-male','maxmuscle-averageweight',.84,1.87),
       ('african-female','averagemuscle-maxweight',.52,1.61)]
colors=[((.73,.65,.47),(.023,.16,.131)),((.38,.115,.034),(.093,.032,.016)),
        ((.255,.037,.046),(.059,.011,.011)),((.42,.175,.052),(.2,.064,.018)),
        ((.04,.06,.082),(.046,.247,.34)),((.042,.22,.134),(.82,.65,.35))]
frames=list(range(9,31))+list(range(58,71))
C=Matrix.Rotation(-np.pi/2,4,'X')
def integer(n):file.write(struct.pack('<I',n))
def block(a,d='<f4'):
    b=np.array(a,dtype=d).tobytes()
    integer(len(b))
    file.write(b)
def write_mesh(points,normals,weights,groups):
    block([(x,z,-y) for x,y,z in points])
    block([(x,z,-y) for x,y,z in normals])
    block(weights)
    integer(len(groups))
    for color,faces in groups:
        block(color)
        block(faces,'<i4')
def export(i,case):
    name,build,strength,h=case
    points,faces,j=stride.load(name,build,strength,h)
    body=stitch.create(ctx,name,points,faces,(0,0,0))
    rig=stride.skeleton(ctx,body,h,j)
    stride.pose(rig,j,body,h,0,9,70,athletic=True)
    for v in body.data.vertices:
        x,y,z=v.co/h
        if not .15<z<.545 or abs(x)>.155:continue
        for g in body.vertex_groups:g.remove([v.index])
        side='l-' if x>0 else 'r-'
        leg=stride.smooth((.54-z)/.17)*stride.smooth(abs(x)*30+max(0,.47-z)*19)
        shin=stride.smooth((j[side+'knee'].z/h-z)/.145+.5)
        for key,w in [('pelvis',1-leg),(side+'upper-leg',leg*(1-shin)),(side+'knee',leg*shin)]:
            if w>0:body.vertex_groups[key].add([v.index],w,'REPLACE')
    sc.stitch.body=body
    bones=list(rig.pose.bones)
    integer(len(bones))
    for f in frames:
        sc.frame_set(f)
        for bone in bones:
            m=C@bone.matrix@bone.bone.matrix_local.inverted()@C.inverted()
            block([list(r) for r in m][:3])
    def weights(ob):
        ids={g.index:rig.pose.bones.find(g.name) for g in ob.vertex_groups}
        arr=[]
        for v in ob.data.vertices:
            pairs=sorted([(g.weight,ids[g.group]) for g in v.groups if g.weight>0],reverse=True)[:4]
            total=sum(w for w,b in pairs)
            arr.append([x for w,b in pairs for x in (b,w/total)]+[0]*(8-2*len(pairs)))
        return arr
    mesh=body.data
    mesh.calc_loop_triangles()
    normals=[v.normal.copy() for v in mesh.vertices]
    tris=[list(reversed(t.vertices)) for t in mesh.loop_triangles]
    skin=weights(body)
    write_mesh(points,normals,skin,[([(.46,.265,.17),(.26,.128,.08)][i],tris)])
    # Continuous athletic suit, from mid calf to neck, cut along the body topology.
    groups=[[],[],[],[]]
    for tri in tris:
        x,y,z=sum((points[k] for k in tri),Vector())/(3*h)
        if .202<z<.837 and (abs(x)<.16 or z>.66):
            index=0 if z<.54 else 1
            if .202<z<.22 or .525<z<.55 or .818<z:index=2
            if .726<z<.748 or (.55<z<.816 and abs(x)>.087):index=3
            groups[index].append(tri)
    ids=sorted(set(k for g in groups for t in g for k in t))
    lookup={k:j for j,k in enumerate(ids)}
    palette=[(.019,.032,.05),[(.018,.142,.13),(.45,.079,.03)][i],(.009,.018,.027),(.84,.68,.42)]
    write_mesh([points[k]+normals[k]*.004 for k in ids],[normals[k] for k in ids],[skin[k] for k in ids],
               [(c,[[lookup[k] for k in t] for t in g]) for c,g in zip(palette,groups)])
    for k,(style,label) in enumerate(stitch.footwear.STYLES):
        bpy.ops.stitch.footwear(style=style,upper=colors[k][0],accent=colors[k][1])
        for shoe in sorted(ctx.selected_objects,key=lambda o:o['foot_side']):
            mesh=shoe.data
            mesh.calc_loop_triangles()
            groups=[]
            for slot,mat in enumerate(mesh.materials):
                g=[tuple(reversed(t.vertices)) for t in mesh.loop_triangles if t.material_index==slot]
                if g:groups.append((mat.diffuse_color[:3],g))
            write_mesh([v.co for v in mesh.vertices],[v.normal for v in mesh.vertices],weights(shoe),groups)
with (root/'godot/live/footwear.dat').open('wb') as file:
    for i,case in enumerate(cases):export(i,case)


