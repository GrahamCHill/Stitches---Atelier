# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless overlap audit. Launch with Blender --background --factory-startup."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'blender'),str(root/'blender/examples')]
import stitch, stride
from stitch.contact import Body
from stitch.kimono import fit,draft

def check_frame(w,x,tree):
    faces=w.faces
    material=np.asarray(w.mats)
    assert np.isfinite(x).all()
    cloth=BVHTree.FromPolygons(x.tolist(),faces,all_triangles=True)
    hits=cloth.overlap(tree.tri_tree)
    crossing=[(i,j) for i,j in cloth.overlap(cloth)
              if i<j and set(faces[i]).isdisjoint(faces[j])]
    counts=[sum(i<w.band_start and material[i]==0 for i,_ in hits),
            sum(i<w.band_start and material[i]!=0 for i,_ in hits),
            sum(i>=w.band_start for i,_ in hits),
            sum(j<w.band_start for i,j in crossing),
            sum(i<w.band_start<=j for i,j in crossing),
            sum(i>=w.band_start for i,j in crossing)]
    # Check the closure separately. Open panels can pass a collision test.
    # Cast from in front of the moving obi at 2 mm intervals along its midline.
    local=(x-x[w.start:].mean(axis=0))@w.rotation.T
    panels=[BVHTree.FromPolygons(local.tolist(),w.layers[j],all_triangles=True)
            for j in (0,2)]
    overlap=0
    run=0
    for lateral in range(-140,141,2):
        ray=(lateral/1000,-1,0)
        back,front=[panel.ray_cast(ray,(0,1,0),1.)[0] for panel in panels]
        if back is not None and front is not None and front.y<back.y:
            run+=1
            overlap=max(overlap,(run-1)*2)
        else:
            run=0
    return counts,overlap

def main():
    ctx=bpy.context
    out=root/'frames/kimotion'
    out.mkdir(parents=True,exist_ok=True)
    stitch.register()
    verts,faces,j=stride.load('asian-male','maxmuscle-averageweight',.58,1.81)
    body=stitch.create(ctx,'Rowan',verts,faces,(0,0,0))
    stitch.tools.activate(ctx,body)
    mod=body.modifiers.new('Game topology','DECIMATE')
    mod.ratio=.14
    mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    rig=stride.skeleton(ctx,body,1.81,j)
    stride.pose(rig,j,body,1.81,0,18,85,athletic=True)
    ctx.scene.frame_set(1)
    tree=Body(ctx,body)
    from mathutils import Vector
    bounds=[body.matrix_world@Vector(v) for v in body.bound_box]
    low=min(v.z for v in bounds)
    height=max(v.z for v in bounds)-low
    origin=Vector(((min(v.x for v in bounds)+max(v.x for v in bounds))/2,0,low+.715*height))
    torso=[v.y for v in tree.points if abs(v.z-origin.z)<.06*height and abs(v.x-origin.x)<.08*height]
    origin.y=(min(torso)+max(torso))/2
    data=draft(round(height,5))
    print('Dimensions',height,origin,flush=True)
    sim=fit(data,tree,origin,1.)
    w=sim.wrap
    faces=w.faces
    material=np.array(w.mats)
    np.savez(out/'base.npz',faces=faces,materials=material,body=tree.tris)
    print("READY",len(sim.x),len(faces),flush=True)
    report=[]
    for f in range(1,104):
        if f>1:
            ctx.scene.frame_set(f)
            tree=Body(ctx,body,tree)
            sim.follow(tree)
            sim.advance()
            sim.advance()
        assert not sim.pin.any() and sim.contact
        x=w.positions(sim.weld.reduce(sim.x)).astype("f")+np.asarray(origin,dtype="f")
        counts,overlap=check_frame(w,x,tree)
        if '--compare' in sys.argv:
            with np.load(out/f'{f:03}.npz') as saved:
                assert np.allclose(saved['x'],x,atol=1e-6)
        np.savez(out/f'{f:03}.npz',x=x,body=tree.xyz,counts=counts)
        report.append([f,*counts,overlap])
        print(f,*counts,flush=True)
    np.savetxt(out/'audit.csv',report,fmt='%d',delimiter=',',comments='',
               header='frame,cloth_body,collar_body,obi_body,cloth_self,cloth_obi,obi_self,overlap_mm')
    if np.any(np.asarray(report)[:,1:7]):raise AssertionError("Triangle intersections detected")
    assert min(row[-1] for row in report)>0,"Front opened"
    print("Minimum overlap (mm)",min(row[-1] for row in report))
    print("Kimono audit passed on 103 frames",flush=True)

if __name__=='__main__':main()
