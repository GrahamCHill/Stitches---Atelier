# SPDX-License-Identifier: GPL-3.0-or-later
"""Pack 97-sample fixed-topology block tracks from the Blender audit cache."""
import sys
import zlib
from pathlib import Path
import numpy as np
sys.path.insert(0, 'blender')
from stitch.waist import Waist


def pack(index, height):
    root = Path(f'frames/next{index}')
    body = np.stack([np.load(root/f'body{i}.npy') for i in range(97)])
    data = bytearray()

    def array(values, dtype='<f4'):
        raw = np.asarray(values, dtype=dtype).tobytes()
        data.extend(len(raw).to_bytes(4, 'little'))
        data.extend(raw)

    def track(x, faces):
        array(faces, '<i4')
        array(x[:, :, [0, 2, 1]]*[1, 1, -1])

    track(body, np.load(root/'faces.npy'))
    for style in ('HOODIE', 'JACKET', 'CARGO', 'DRESS'):
        parts = style in ('JACKET', 'CARGO')
        folder = Path(f'frames/parts{index}') if parts else root
        g = np.load(folder/(style+'.npz'))
        x = np.load(folder/(style+('-display.npy' if parts else '-final.npy')))
        assert len(x) == len(body) and np.isfinite(x).all()
        track(x, g['faces'])
        if style == 'DRESS':
            waist = Waist(x[0], body[0], [0,0,.715*height], height/1.81)
            array(waist.ids, '<i4')
            array(waist.anchors, '<i4')
            array(waist.weights)
        # UV seams require a split render buffer. Keep physics indices intact.
        corners = g['faces'].reshape(-1)
        uv = np.zeros((len(corners),2))
        uv[:len(g['uv'])] = g['uv']
        needs_color = len(g['uv'])
        unique, reverse = np.unique(np.column_stack([corners,uv]),axis=0,return_inverse=True)
        array(unique[:,0], '<i4')
        array(unique[:,1:])
        array(reverse.reshape(-1,3)[:,::-1], '<i4')
        array([g['faces'].reshape(-1)[:needs_color].max()+1], '<i4')
    output = Path('godot/live')/f'block{index}.dat'
    output.write_bytes(len(data).to_bytes(4, 'little')+zlib.compress(data, 3))


for i, h in enumerate((1.81, 1.68, 1.87, 1.60)):
    pack(i, h)


import bpy
from stitch.block_finish import PALETTE, finish
from stitch.live_blocks import draft
for cut,color in PALETTE.items():
    obj = bpy.data.objects.new(cut, bpy.data.meshes.new(cut))
    mat = bpy.data.materials.new(cut)
    mat.diffuse_color = (*color,1)
    obj.data.materials.append(mat)
    finish(obj,draft(cut,1.81))
    im = mat.node_tree.nodes['Atelier print'].image
    im.file_format = 'PNG'
    im.filepath_raw = str(Path('frames',cut+'.png').resolve())
    im.save()
    Path('godot/live',cut+'_block.dat').write_bytes(Path(im.filepath_raw).read_bytes())
