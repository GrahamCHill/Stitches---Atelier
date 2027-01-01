# SPDX-License-Identifier: GPL-3.0-or-later
"""Signed engineering strain of structural fabric springs, before welding."""
import numpy as np

# Blue compression, teal neutral, amber stretch, red high stretch.
PALETTE = np.array(((.08,.28,.98,1),(.04,.57,.49,1),
                    (1.,.62,.06,1),(.96,.07,.055,1)),dtype='f')


def measure(sim, panels):
    """Return strongest signed incident stretch and the most stretched edge."""
    a,b,_,rest,*_ = sim.groups[0]
    lengths = np.linalg.norm(sim.x[a]-sim.x[b],axis=1)
    strain = np.divide(lengths-rest,rest,out=np.zeros_like(lengths),where=rest>1e-9)
    hi = np.zeros(len(sim.x))
    lo = np.zeros_like(hi)
    for ends in (a,b):
        np.maximum.at(hi,ends,strain)
        np.minimum.at(lo,ends,strain)
    peak = int(np.argmax(strain))
    return np.where(hi>=-lo,hi,lo), int(panels[a[peak]]), max(0.,strain[peak]), peak


def colors(values,limit):
    t = np.clip(values/limit,-1.,1.)
    return np.stack([np.interp(t,(-1.,0.,.5,1.),channel)
                     for channel in PALETTE.T],axis=1).astype('f')


def draw(points,faces,rgba):
    import gpu
    from gpu_extras.batch import batch_for_shader
    shader = gpu.shader.from_builtin('SMOOTH_COLOR')
    batch = batch_for_shader(shader,'TRIS',{'pos':points,'color':rgba},indices=faces)
    shader.bind()
    batch.draw(shader)


def surface(editor):
    import gpu
    sim = editor.sim
    values,_,_,_ = measure(sim,editor.panel_ids)
    # Use the displayed, joined positions while retaining separate strain
    # values on either side of a seam. Exclude generated buttons and trims.
    mesh = editor.obj.data
    xyz = np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',xyz.ravel())
    faces = sim.faces
    if hasattr(sim,'wrap'):
        # The kimono facing subdivides and raises edges. Interpolate onto
        # those exact rendered triangles to avoid holes along the neckline.
        wrap = sim.wrap
        base = sim.weld.reduce(values[:,None]).ravel()
        a,b,t = wrap.samples.T
        values = np.r_[base,base[a.astype(int)]*(1-t)+base[b.astype(int)]*t]
        faces = wrap.faces[:wrap.band_start]
        xyz = xyz[:wrap.start]
    elif sim.weld:
        xyz = xyz[sim.weld.index]
    test = gpu.state.depth_test_get()
    write = gpu.state.depth_mask_get()
    try:
        gpu.state.depth_test_set('LESS_EQUAL')
        gpu.state.depth_mask_set(False)
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.multiply_matrix(editor.obj.matrix_world)
            projection = gpu.matrix.get_projection_matrix()
            # Pull the overlay slightly towards the camera to avoid z-fighting.
            projection[2] = projection[2]-projection[3]*.000002
            gpu.matrix.load_projection_matrix(projection)
            draw(xyz,faces,colors(values,editor.strain_limit))
    finally:
        gpu.state.depth_mask_set(write)
        gpu.state.depth_test_set(test)


def pattern(editor,box,label):
    values,panel,peak,i = measure(editor.sim,editor.panel_ids)
    origins = np.asarray([editor.project((0,0),i) for i in range(len(editor.data['pieces']))])
    xy = origins[editor.panel_ids]+editor.scale*editor.flat
    draw(xy.astype('f'),editor.sim.faces,colors(values,editor.strain_limit))
    if peak>.0005:
        # Mark the midpoint even if a stronger compression dominates a vertex.
        a,b = editor.sim.groups[0][:2]
        cx,cy = (xy[a[i]]+xy[b[i]])*.5
        for radius,col in ((7,(.01,.01,.01,1)),(5,(1,1,1,1)),(3,(.8,.04,.02,1))):
            box(cx-radius,cy-radius,2*radius,2*radius,col)
    x = editor.w+14
    box(x,15,344,74,(.012,.023,.036,1))
    white = (.96,.97,1.,1.)
    peak_text = f"Peak stretch {peak:.1%}   /   Piece {panel+1:02}" if peak>.0005 else "No measurable stretch"
    label(x+10,65,peak_text,white,13)
    limit = editor.strain_limit
    for i,text in enumerate((f"−{limit:.0%}","0%",f"+{limit/2:.0%}",f"+{limit:.0%}")):
        box(x+10+i*82,42,13,12,tuple(PALETTE[i]))
        label(x+29+i*82,42,text,white,12)
    label(x+10,23,"H   Hide map      Shift H   Change scale",white,12)

