# SPDX-License-Identifier: GPL-3.0-or-later
"""Load reusable packed stamps, including filled SVG paths."""
from pathlib import Path
import bpy
import numpy as np
from bpy_extras.io_utils import ImportHelper


def svg_image(ctx, path, size=1024):
    if b'<!ENTITY' in path.read_bytes().upper():
        raise ValueError("Export a plain SVG without XML entities")
    scene = bpy.data.scenes.new("Atelier stamp import")
    collections = set(bpy.data.collections)
    materials = set(bpy.data.materials)
    curves = set(bpy.data.curves)
    triangles = []
    try:
        with ctx.temp_override(scene=scene,view_layer=scene.view_layers[0]):
            if bpy.ops.import_curve.svg(filepath=str(path)) != {'FINISHED'}:
                raise ValueError("SVG import failed")
            ctx.view_layer.update()
            for obj in scene.objects:
                if obj.type!='CURVE':
                    continue
                mesh = obj.to_mesh()
                try:
                    mesh.calc_loop_triangles()
                    xy = np.array([(obj.matrix_world @ v.co)[:2] for v in mesh.vertices])
                    for tri in mesh.loop_triangles:
                        mat = mesh.materials[tri.material_index] if mesh.materials else None
                        color = tuple(mat.diffuse_color) if mat else (0.,0.,0.,1.)
                        triangles.append((xy[list(tri.vertices)],color))
                finally:
                    obj.to_mesh_clear()
    finally:
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(scene)
        for pool,old in ((bpy.data.collections,collections),(bpy.data.curves,curves),
                         (bpy.data.materials,materials)):
            for block in set(pool)-old:
                if not block.users:
                    pool.remove(block)
    if not triangles:
        raise ValueError("No filled shapes found. Convert strokes and text to paths.")
    points = np.concatenate([t for t,_ in triangles])
    low = points.min(0)
    scale = size/max(np.ptp(points,axis=0).max(),1e-9)
    width,height = np.maximum(1,np.ceil(np.ptp(points,axis=0)*scale).astype(int))
    canvas = np.zeros((height,width,4),dtype='f')
    for tri,color in triangles:
        tri = (tri-low)*scale
        a,b = np.maximum(0,np.floor(tri.min(0)).astype(int))
        c,d = np.minimum([width,height],np.ceil(tri.max(0)).astype(int))
        if a>=c or b>=d:
            continue
        y,x = np.ogrid[b:d,a:c]
        inside = np.ones((d-b,c-a),dtype=bool)
        for p,q in zip(tri,np.roll(tri,-1,axis=0)):
            side = (q[0]-p[0])*(y+.5-p[1])-(q[1]-p[1])*(x+.5-p[0])
            u,v = tri[1:]-tri[0]
            inside &= side*(u[0]*v[1]-u[1]*v[0]) >= 0
        canvas[b:d,a:c][inside] = color
    image = bpy.data.images.new(path.stem,width=int(width),height=int(height),alpha=True)
    image.pixels.foreach_set(canvas.ravel())
    image.update()
    return image


class STITCH_OT_stamp_file(bpy.types.Operator, ImportHelper):
    bl_idname = 'stitch.stamp_file'
    bl_label = 'Load stamp artwork'
    bl_options = {'REGISTER','UNDO'}
    filename_ext = ''
    filter_glob: bpy.props.StringProperty(default="*.png;*.svg;*.jpg;*.jpeg;*.webp;*.tif;*.tiff;*.bmp;*.tga",options={'HIDDEN'})

    def execute(self,ctx):
        path = Path(bpy.path.abspath(self.filepath))
        try:
            image = svg_image(ctx,path) if path.suffix.lower()=='.svg' else bpy.data.images.load(str(path),check_existing=False)
            if not image.size[0]:
                raise ValueError("Cannot decode image")
            image.pack()
            ctx.scene.stitch.print_image = image
        except (RuntimeError,ValueError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}
