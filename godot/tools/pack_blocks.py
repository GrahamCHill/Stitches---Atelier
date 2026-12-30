# SPDX-License-Identifier: GPL-3.0-or-later
"""Pack one fitted rest mesh per block and the corresponding avatar joints."""
import sys
import zlib
from pathlib import Path
import numpy as np
sys.path.insert(0, 'blender')
from stitch.waist import Waist


def jacket(x, g, height):
    from stitch.live_blocks import draft, build, Cloth, Weld
    from stitch.placket import ButtonFront, Placket
    ids = []
    data = draft('JACKET',height)
    geom = build(data,data['spacing'],ids)
    sim = Cloth(geom,None,(0,0,0))
    sim.scale = height/1.81
    sim.weld = Weld(len(sim.x),sim.links,sim.faces)
    sim.zip = ButtonFront(sim.x/sim.scale,ids,sim.scale)
    front = Placket(sim)
    assert np.array_equal(sim.weld.faces,g['faces'][:int(g['base'])])
    fitted = front.positions(x[:front.base].astype(float))
    weights = np.zeros((len(fitted),6))
    z = sim.zip.rest[sim.zip.edges[0][sim.zip.slots],2]
    for indices,sign,fade in front.strips:
        for j in range(6):
            weights[indices,j] = sign*fade*np.interp(fitted[indices,2]/sim.scale-1.81*.715,z,np.eye(6)[j])
    for j,button in enumerate(np.array_split(weights[front.base:],6)):
        button[:,j] = -1.
    return fitted,dict(faces=np.array(front.faces),uv=g['uv']),weights


def pack(index, height):
    root = Path(f'frames/next{index}')
    body = np.load(root/'body0.npy')
    data = bytearray()

    def array(values, dtype='<f4'):
        raw = np.asarray(values, dtype=dtype).tobytes()
        data.extend(len(raw).to_bytes(4, 'little'))
        data.extend(raw)

    def track(x, faces):
        array(faces, '<i4')
        array(x[:, [0, 2, 1]]*[1, 1, -1])

    sys.path.insert(0,'blender/examples')
    from stride import load
    cases = [('asian-male','maxmuscle-averageweight',.58),
             ('african-female','averagemuscle-averageweight',.5),
             ('caucasian-male','averagemuscle-maxweight',.38),
             ('caucasian-female','averagemuscle-maxweight',.44)]
    joints = load(*cases[index], height)[2]
    names = ['pelvis','spine-2','neck'] + [prefix+bone for prefix in ('l-','r-')
             for bone in ('upper-leg','knee','ankle','shoulder','elbow')]
    array([[joints[n].x,joints[n].z,-joints[n].y] for n in names])
    track(body, np.load(root/'faces.npy'))
    for style in ('HOODIE', 'JACKET', 'CARGO', 'DRESS'):
        parts = style in ('JACKET', 'CARGO')
        folder = Path(f'frames/parts{index}') if parts else root
        g = np.load(folder/(style+'.npz'))
        x = np.load(folder/(style+('-display.npy' if parts else '-final.npy')))
        x = x[0]
        assert np.isfinite(x).all()
        if style=='HOODIE':
            from stitch.hood_shape import round_crown
            from mathutils.bvhtree import BVHTree
            tree=BVHTree.FromPolygons(body.tolist(),np.load(root/'faces.npy').tolist(),all_triangles=True)
            hood=g['uv'].reshape(-1,3,2)[:,:,1].mean(axis=1)>.5
            x=round_crown(x,g['faces'],hood,tree,height/1.81)
        if style=='JACKET':
            x,g,button_weights = jacket(x,g,height)
        track(x, g['faces'])
        if style == 'DRESS':
            waist = Waist(x, body, [0,0,.715*height], height/1.81)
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
    array(button_weights)
    output = Path('godot/live')/f'block{index}.dat'
    output.write_bytes(len(data).to_bytes(4, 'little')+zlib.compress(data, 3))


if '--textures-only' not in sys.argv:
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
    finish(obj,dict(draft(cut,1.81),front='BUTTONS',mesh_trim=True))
    im = mat.node_tree.nodes['Atelier print'].image
    im.file_format = 'PNG'
    im.filepath_raw = str(Path('frames',cut+'.png').resolve())
    im.save()
    Path('godot/live',cut+'_block.dat').write_bytes(Path(im.filepath_raw).read_bytes())

# Tileable yarn microstructure. RGB holds two height slopes and fibre variation.
rng = np.random.default_rng(37)
v,u = np.mgrid[:512,:512]*np.pi/256
grain = rng.normal(0,.22,u.shape)
yarn = .31*np.cos(u*74+1.5*np.sin(v*58))+.23*np.cos(v*58)+grain
rgba = np.stack([.5+.36*(np.roll(yarn,1,i)-np.roll(yarn,-1,i)) for i in (1,0)]
                +[.5+.35*yarn,np.ones_like(u)],axis=-1)
im = bpy.data.images.new('Fibre',512,512,alpha=True)
im.colorspace_settings.name = 'Non-Color'
im.pixels.foreach_set(np.clip(rgba,0,1).astype('f').ravel())
im.file_format='PNG'
im.filepath_raw=str(Path('frames/fibre.png').resolve())
im.save()
Path('godot/live/fibre.dat').write_bytes(Path(im.filepath_raw).read_bytes())
