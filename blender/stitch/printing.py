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
    if not w or not h:
        raise ValueError("Load a valid image before stamping")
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
    if f.material_index!=0:
        raise ValueError("Choose a fabric panel, away from the hardware or pocket binding")
    coords = [mesh.vertices[i].co for i in f.vertices]
    uv = [mesh.uv_layers.active.data[i].uv.to_3d() for i in f.loop_indices]
    center = barycentric_transform(hit,*coords,*uv)
    # Use the physical lengths of the tile axes to preserve image aspect.
    axes = [barycentric_transform(center+v,*uv,*coords)-hit for v in
            (Vector((1,0,0)),Vector((0,1,0)))]
    if min(v.length for v in axes)<1e-6:
        raise ValueError("Select a non-degenerate UV triangle")
    mat = obj.data.materials[0]
    node = mat.node_tree.nodes.get("Atelier print") if mat.use_nodes else None
    size = node.image.size[0] if node and node.image else 2048
    tile_x,tile_y = int(center.x*2),int(center.y*rows)
    # Restrict work to the rotated artwork footprint on this UV island.
    aspect = settings.print_image.size[1]/max(settings.print_image.size[0],1) if settings.print_image else 1.
    radius = .51*settings.print_width*math.hypot(1,aspect)
    def bounds(pos,axis,tile,div):
        delta = radius/axis.length
        return slice(max(int(size*(pos-delta)),tile*size//div),
                     min(math.ceil(size*(pos+delta)),(tile+1)*size//div))
    ys = bounds(center.y,axes[1],tile_y,rows)
    xs = bounds(center.x,axes[0],tile_x,2)
    y,x = np.ogrid[ys,xs]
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
        # Filter premultiplied colours so transparent edges keep their hue.
        px = np.clip((u+.5)*w-.5,0,w-1)
        py = np.clip((v+.5)*h-.5,0,h-1)
        ix,iy = px.astype(int),py.astype(int)
        fx,fy = px-ix,py-iy
        if settings.print_image.alpha_mode!='PREMUL':
            src[:,:,:3] *= src[:,:,3:]
        rgba = np.zeros((*px.shape,4),dtype='f')
        for dx,wx in ((0,1-fx),(1,fx)):
            for dy,wy in ((0,1-fy),(1,fy)):
                rgba += src[np.minimum(iy+dy,h-1),np.minimum(ix+dx,w-1)]*(wx*wy)[:,:,None]
        color = rgba[:,:,:3]/np.maximum(rgba[:,:,3:],1e-7)
        alpha = rgba[:,:,3]*((abs(u)<.5)&(abs(v)<.5))
    else:
        # Twin peaks, a sun and two baseline strokes.
        sun = (u-.23)**2+(v-.21)**2<.078**2
        ridge = np.maximum(.275-1.32*abs(u+.095),.12-1.25*abs(u-.175))
        alpha = sun | ((v>-.16)&(abs(v-ridge)<.045)) | (
            (abs(u)<.46)&(abs(v+.222)<.018)) | ((abs(u)<.28)&(abs(v+.293)<.012))
        color = np.array(settings.print_color)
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
