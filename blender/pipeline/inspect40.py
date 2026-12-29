"""Record undeformed local vertices and connected islands of the source accessories."""
import os,sys,json,bpy,numpy as np
sys.path.insert(0, os.path.abspath("blender"))
from stitch.original_trim import split_mesh
from stitch.game_fit import pairs,tree
from pathlib import Path
sample=Path('frames/game')
folder=sample/'original'
folder.mkdir(exist_ok=True)
scene=bpy.context.scene
scene.frame_set(17)
groups=json.loads((sample/'groups.json').read_text())
for cut,(_,_,parts,_) in groups.items():
    for k,label in enumerate(parts):
        mesh=scene.objects[label].data
        v=np.array([p.co[:] for p in mesh.vertices])
        t=np.array([p.vertices[:] for p in mesh.loop_triangles],dtype=np.int32)
        np.save(folder/f'{cut}{k}.npy',v)
        print(label,len(v),'vertices',len(split_mesh(t,len(v))),'islands',
              len(pairs(tree(v,t.tolist()),t)),'original local intersections')
