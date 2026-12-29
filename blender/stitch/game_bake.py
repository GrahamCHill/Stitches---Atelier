# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-destructive clearance bake for Stitch patterns on evaluated avatars."""
from itertools import combinations
import json
import bpy
import numpy as np
from .game_fit import tree, pairs, topology
from .tailor_motion import gusset, solve, pull, hood, neck_edge
from .trim_fit import attachments, untuck
from .refine import silhouette
from .original_trim import original_layout, fit_original

KITS = {
    'HOODIE': ('Drawcords', 'Kangaroo pocket'),
    'JACKET': ('Binding and welts', 'Chest pockets', 'Left tape', 'Zip pull', 'Right tape'),
    'GOWN': ('Neck binding',),
    'TEE': (),
    'CARGO': ('Thigh pockets',),
}


def sample(ev):
    coords = np.empty(3 * len(ev.data.vertices), np.float32)
    ev.data.vertices.foreach_get('co', coords)
    mat = np.array(ev.matrix_world, np.float32)
    return coords.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]


def triangles(mesh):
    return np.array([t.vertices[:] for t in mesh.loop_triangles], dtype=np.int32)


def project_trim(points, original, adjusted, faces, surface):
    # Blend the displacement over the supporting triangle. Keep the animated
    # offset of each button, zip or custom attachment from the simulated cloth.
    indices = np.fromiter((surface.find_nearest(x)[2] for x in points), int)
    ids = faces[indices]
    a, b, c = original[ids].transpose(1, 0, 2)
    ab, ac, ax = b-a, c-a, points-a
    dot = lambda x, y: (x*y).sum(1)
    aa, cc, cross = dot(ab, ab), dot(ac, ac), dot(ab, ac)
    det = np.maximum(aa*cc-cross**2, 1e-16)
    s = (cc*dot(ab, ax) - cross*dot(ac, ax))/det
    t = (aa*dot(ac, ax) - cross*dot(ab, ax))/det
    w = np.clip(np.stack([1-s-t, s, t], 1), 0, 1)
    w /= w.sum(1, keepdims=True)
    return points + (w[:, :, None] * (adjusted-original)[ids]).sum(1)


def correct(p, t, a, body, chain, reshape):
    q = p.astype(float)
    if reshape:
        q = gusset(q, t, a)
    q = solve(q, t, body, a, steps=30)
    cloth = t[a[t, 2].max(1) != 5]
    for lift in (.003, .002, .001, .0036, .0015, .0024, .0005):
        q = pull(q, cloth, a, body, steps=26, lift=lift)
        bv = tree(q, cloth.tolist())
        if not bv.overlap(body) and not pairs(bv, cloth):
            break
    q = q.astype(np.float32)
    if chain is not None:
        hood(q, a, chain)
    # A small residual fold can remain between the two sides of a seam.
    # Accept local edits only if the entire mesh then clears the avatar.
    if chain is None:
        untuck(q, t, body)
    return q


def copy_attributes(mesh):
    ts = list(mesh.loop_triangles)
    uv = mesh.uv_layers.active
    tex = None
    if uv:
        tex = np.array([uv.data[i].uv[:] for t in ts for i in t.loops], np.float32)
    return list(mesh.materials), np.array([t.material_index for t in ts], np.int32), tex


def kit_materials(source):
    base = np.array(source.data.materials[0].diffuse_color[:3] if source.data.materials else (.25,)*3)
    result = []
    for role, color in zip(('Twill', 'Binding', 'Edge', 'Brass', 'Cord', 'Inset'),
                           (base, base*.58, base*1.33, (.68,.39,.14), (.68,.57,.37), (.038,.029,.022))):
        mat = bpy.data.materials.new(source.name + ' ' + role)
        mat.diffuse_color = (*color, 1)
        mat.metallic = .72 if role == 'Brass' else 0
        mat.roughness = .3 if role == 'Brass' else .73
        result.append(mat)
    return result


def unpack_uv(tex):
    tex = tex.copy()
    starts = np.r_[np.where((tex[::6, 0] == 0) & (tex[::6, 1] == 0))[0]*6, len(tex)]
    for j, (start, end) in enumerate(zip(starts, starts[1:])):
        tex[start:end, 0] = (j+.01+.98*tex[start:end, 0])/(len(starts)-1)
    return tex


def build_track(ctx, name, track, faces, data, start):
    mats, indices, tex = data
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(track[0].tolist(), [], faces.tolist())
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', indices)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    if tex is not None:
        mesh.uv_layers.new().data.foreach_set('uv', tex.ravel())
    ob = bpy.data.objects.new(name, mesh)
    ctx.collection.objects.link(ob)
    if len(track) > 1:
        ob.shape_key_add(name='Basis')
        for f, coords in enumerate(track[1:], start+1):
            key = ob.shape_key_add(name=f'Sample {f}', from_mix=False)
            key.data.foreach_set('co', coords.ravel())
            for j in range(f-1, min(f+2, start+len(track))):
                key.value = float(f == j)
                key.keyframe_insert('value', frame=j)
        for layer in mesh.shape_keys.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'
    return ob


def bake(ctx, source, mode, animate, reshape):
    cut = source.get('cut')
    guard = source.modifiers.get('Fit | Clearance')
    if cut not in KITS or not guard or not guard.target:
        raise ValueError('Select a fitted Stitch hoodie, jacket, dress, tee or cargo pattern')
    avatar = guard.target
    layout = source.data.attributes.get('stitch_layout')
    if not layout:
        raise ValueError('Pattern coordinates missing on source')
    a = np.array([v.vector[:] for v in layout.data])
    t = triangles(source.data)
    chain = neck_edge(t, a) if cut == 'HOODIE' else None
    sc = ctx.scene
    previous = sc.frame_current
    frames = range(sc.frame_start, sc.frame_end+1) if animate else [previous]
    if not frames:
        raise ValueError('Empty scene range')
    original_trim = [o for o in source.children_recursive if o.type == 'MESH'
                     and not o.hide_render and not o.get('stitch_render_surface')] if mode == 'KEEP' else []
    signatures = {}
    originals = {}
    names = [source.name] + ([o.name for o in original_trim] if mode == 'KEEP'
                             else list(KITS[cut]) if mode == 'KIT' else [])
    tracks = [[] for name in names]
    surfaces = [t]
    attributes = [copy_attributes(source.data)]
    checks = {}
    ctx.window_manager.progress_begin(0, len(frames))
    try:
        for step, f in enumerate(frames):
            sc.frame_set(f)
            dg = ctx.evaluated_depsgraph_get()
            av = avatar.evaluated_get(dg)
            body = tree(sample(av), triangles(av.data).tolist())
            garment = source.evaluated_get(dg)
            # Sample positions by the original pattern indices. A trailing
            # Triangulate modifier can flip diagonals with pose. Its face
            # list is never used, so test the pattern before triangulation.
            sig = (len(garment.data.vertices), topology(source.data))
            if source.modifiers and source.modifiers[-1].type != 'TRIANGULATE':
                sig += (topology(garment.data),)
            if signatures.setdefault(source, sig) != sig or sig[0] < len(a):
                raise ValueError(f'Source changed topology on frame {f}')
            p = sample(garment)[:len(a)]
            q = correct(p, t, a, body, chain, reshape)
            if reshape:
                q = silhouette(q, t, a, cut, body)
            arrays = [q]
            if original_trim:
                bv = tree(p, t.tolist())
                for child in original_trim:
                    ev = child.evaluated_get(dg)
                    sig = topology(ev.data)
                    if signatures.setdefault(child, sig) != sig:
                        raise ValueError(f'{child.name} changed topology on frame {f}')
                    if not step:
                        # Preserve the original tessellation, UV loop order and slots.
                        same = topology(child.data) == sig
                        mesh = child.data if same else ev.data
                        faces = triangles(mesh)
                        surfaces.append(faces)
                        attributes.append(copy_attributes(mesh))
                        originals[child] = original_layout(source, child, cut, faces) if same else None
                    layout_info = originals[child]
                    if layout_info is not None:
                        try:
                            arrays.append(fit_original(cut, *layout_info, q, t, a))
                            continue
                        except (IndexError, ValueError):
                            # A new panel size can fall outside a swept attachment's chart.
                            pass
                    arrays.append(project_trim(sample(ev), p, q, t, bv))
            if mode == 'KIT' and KITS[cut]:
                for idx, panel in enumerate(attachments(cut, q, t, a), 1):
                    xyz, faces, matids, tex = panel.result()
                    if not step:
                        surfaces.append(faces)
                        attributes.append((None, matids, unpack_uv(tex)))
                    elif not np.array_equal(surfaces[idx], faces):
                        raise ValueError('Trim changed topology')
                    arrays.append(xyz)
            bvs = {avatar.name: body}
            row = {}
            for name, xyz, faces, track in zip(names, arrays, surfaces, tracks, strict=True):
                pts = xyz.astype(np.float32)
                if not np.isfinite(pts).all():
                    raise ValueError(f'Invalid geometry on frame {f}')
                track.append(pts)
                bv = bvs[name] = tree(pts, faces.tolist())
                row[name] = len(pairs(bv, faces))
            for x, y in combinations(bvs, 2):
                row[x+' / '+y] = len(bvs[x].overlap(bvs[y]))
            checks[f] = row
            ctx.window_manager.progress_update(step+1)
    finally:
        sc.frame_set(previous)
        ctx.window_manager.progress_end()
    kit = kit_materials(source) if mode == 'KIT' and KITS[cut] else []
    copies = []
    for name, track, tri, (mats, matids, tex) in zip(names, tracks, surfaces, attributes):
        ob = build_track(ctx, name+' • fitted game', track, tri, (kit if mats is None else mats, matids, tex), frames[0])
        if copies:
            ob.parent = copies[0]
        copies.append(ob)
    report = bpy.data.texts.new('Stitch clearance.json')
    report.write(json.dumps(checks, indent=2))
    copies[0]['stitch_clearance'] = report.name
    for obj in ctx.selected_objects:
        obj.select_set(False)
    for obj in copies:
        obj.select_set(True)
    ctx.view_layer.objects.active = copies[0]
    sc.frame_set(previous)
    return report.name, sum(any(row.values()) for row in checks.values())


class STITCH_OT_clearance(bpy.types.Operator):
    bl_idname = 'stitch.bake_clearance'
    bl_label = 'Bake corrected game copy'
    bl_description = 'Sample a fitted pattern against the whole avatar and check the new triangles. Isolate the selected result to inspect it'
    bl_options = {'REGISTER', 'UNDO'}

    animate: bpy.props.BoolProperty(name='Bake scene range', default=False)
    reshape: bpy.props.BoolProperty(name='Shape gussets, collar, hood and hem', default=True)
    trim: bpy.props.EnumProperty(name='Trim on copy', items=[
        ('KEEP', 'Follow original trim', 'Refit original sewn islands and preserve their topology. Other trim follows the fabric displacement'),
        ('KIT', 'Stock game panels', 'Replace trim on the copy with preset panels. The jacket has a closed zipper'),
        ('NONE', 'Garment only', 'Leave all trim on the original')])

    def invoke(self, ctx, event):
        return ctx.window_manager.invoke_props_dialog(self, width=385)

    def execute(self, ctx):
        try:
            if not ctx.object or ctx.object.type != 'MESH':
                raise ValueError('Select a fitted Stitch garment')
            name, count = bake(ctx, ctx.object, self.trim, self.animate, self.reshape)
        except (ValueError, RuntimeError, IndexError, StopIteration, TypeError) as error:
            self.report({'ERROR'}, str(error) or 'Unsupported pattern layout')
            return {'CANCELLED'}
        self.report({'WARNING'} if count else {'INFO'}, f'{count} sampled frames with contacts. See {name}. Isolate the selected copy to inspect.')
        return {'FINISHED'}
