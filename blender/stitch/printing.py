# SPDX-License-Identifier: GPL-3.0-or-later
"""Print a loaded image or a geometric emblem into the pattern UV atlas."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform


def pixels(image):
    w,h = image.size
    if not w or not h or image.channels!=4:
        raise ValueError("Load an RGBA image before stamping")
    buf = np.empty(w*h*4,dtype=np.float32)
    image.pixels.foreach_get(buf)
    return buf.reshape(h,w,4)


def print_at(obj,origin,direction,settings,rows):
    mesh = obj.data
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                [list(f.vertices) for f in mesh.polygons],all_triangles=True)
    hit,normal,index,_ = tree.ray_cast(origin,direction)
    if hit is None:
        raise ValueError("Click the fabric to print")
    f = mesh.polygons[index]
    coords = [mesh.vertices[i].co for i in f.vertices]
    uv = [mesh.uv_layers.active.data[i].uv.to_3d() for i in f.loop_indices]
    center = barycentric_transform(hit,*coords,*uv)
    # Use the physical lengths of the tile axes to preserve image aspect.
    axes = [barycentric_transform(center+v,*uv,*coords)-hit for v in
            (Vector((1,0,0)),Vector((0,1,0)))]
    if min(v.length for v in axes)<1e-6:
        raise ValueError("Select a non-degenerate UV triangle")
    size = 2048
    tile_x,tile_y = int(center.x*2),int(center.y*rows)
    y,x = np.mgrid[tile_y*size//rows:(tile_y+1)*size//rows,
                   tile_x*size//2:(tile_x+1)*size//2]
    u = ((x+.5)/size-center.x)*axes[0].length/settings.print_width
    v = ((y+.5)/size-center.y)*axes[1].length/settings.print_width
    if axes[0].cross(axes[1]).dot(direction)>0:
        u = -u
    c,s = math.cos(settings.print_angle),math.sin(settings.print_angle)
    u,v = c*u+s*v,c*v-s*u
    if settings.print_image:
        src = pixels(settings.print_image)
        h,w = src.shape[:2]
        v *= w/h
        rgba = src[np.clip(((v+.5)*h).astype(int),0,h-1),
                   np.clip(((u+.5)*w).astype(int),0,w-1)]
        color = rgba[:,:,:3]
        alpha = rgba[:,:,3]*((abs(u)<.5)&(abs(v)<.5))
    else:
        # Twin peaks, a sun and two baseline strokes.
        sun = (u-.23)**2+(v-.21)**2<.078**2
        ridge = np.maximum(.275-1.32*abs(u+.095),.12-1.25*abs(u-.175))
        alpha = sun | ((v>-.16)&(abs(v-ridge)<.045)) | (
            (abs(u)<.46)&(abs(v+.222)<.018)) | ((abs(u)<.28)&(abs(v+.293)<.012))
        color = np.array(settings.print_color)
    mat = obj.active_material
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not shader:
        raise ValueError("Use a Principled fabric material")
    node = nodes.get("Atelier print")
    if node is None:
        node = nodes.new('ShaderNodeTexImage')
        node.name = "Atelier print"
        node.location = (shader.location.x-340,shader.location.y)
        mat.node_tree.links.new(node.outputs['Color'],shader.inputs['Base Color'])
        nodes.active = node
    if node.image:
        canvas = pixels(node.image)
    else:
        canvas = np.empty((size,size,4),dtype=np.float32)
        canvas[:] = tuple(mat.diffuse_color)
        node.image = bpy.data.images.new("Atelier print",size,size,alpha=True)
    a = (alpha*settings.print_opacity)[:,:,None]
    canvas[y,x,:3] = canvas[y,x,:3]*(1-a)+a*color
    node.image.pixels.foreach_set(canvas.ravel())
    node.image.update()
    node.image.pack()
    return node.image
