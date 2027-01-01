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

from kimono_motion import check_frame
from stitch.relax import propose
from stitch.strain import measure,colors
from stitch.draft_solver import build

def capture(folder,sim,design,body,ctx,tree,origin):
    folder.mkdir(exist_ok=True)
    w=sim.wrap
    ids=[]
    build(design,design['spacing'],ids)
    np.savez(folder/'base.npz',faces=w.faces,materials=w.mats,body=tree.tris)
    report=[]
    flat=np.array(build(design,design['spacing'])[0])/sim.scale
    torso=sim.weld.reduce(flat)
    chest=(abs(torso[:,0])<.22)&(torso[:,2]>.02)&(torso[:,2]<.125)
    hem=(abs(torso[:,0])<.24)&(torso[:,2]<-.465)
    for f in range(1,104):
        if f>1:
            ctx.scene.frame_set(f)
            tree=Body(ctx,body,tree)
            sim.follow(tree)
            sim.advance()
            sim.advance()
        assert not sim.pin.any() and sim.contact and sim.accelerated
        x=w.positions(sim.weld.reduce(sim.x)).astype("f")+np.asarray(origin,dtype="f")
        counts,overlap=check_frame(w,x,tree)
        values,_,peak,_=measure(sim,ids)
        base=sim.weld.reduce(values[:,None]).ravel()
        i,j,t=w.samples.T
        strain=np.r_[base,base[i.astype(int)]*(1-t)+base[j.astype(int)]*t]
        rgba=colors(strain,.50)
        a,b,_,rest,*_=sim.groups[0]
        delta=np.linalg.norm(sim.x[a]-sim.x[b],axis=1)/rest-1
        local=((sim.x[a]+sim.x[b])*.5-w.offset*sim.scale)@w.rotation.T/sim.scale
        shoulder=delta[(local[:,2]>.115)&(abs(local[:,0])<.27)]
        obi=(x[w.start:]-np.asarray(origin))@w.rotation.T
        width,depth=np.ptp(obi[:,:2],axis=0)
        shape=(x[:w.base]-np.asarray(origin))@w.rotation.T
        chest_width=np.ptp(shape[chest,0])
        hem_width=np.ptp(shape[hem,0])
        report.append([f,*counts,overlap,*np.round([100*max(shoulder),100*np.percentile(shoulder,95),peak*100,1000*width,1000*depth,1000*chest_width,1000*hem_width,100*np.percentile(delta,95)],2)])
        np.savez(folder/f'{f:03}.npz',x=x,body=tree.xyz,rgba=rgba)
        if f%10==1 or any(counts):print(folder.name,*report[-1],flush=True)
    np.savetxt(folder/'audit.csv',report,fmt=['%d']*8+['%.2f']*8,delimiter=',',comments='',
               header='frame,cloth_body,collar_body,obi_body,cloth_self,cloth_obi,obi_self,overlap_mm,shoulder_peak_pct,shoulder_p95_pct,garment_peak_pct,obi_width_mm,obi_depth_mm,chest_span_mm,hem_span_mm,garment_p95_pct')
    return np.array(report)

def main():
    ctx=bpy.context
    transition='--transition' in sys.argv
    out=root/'frames'/('transition' if transition else 'relax')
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
    revised=propose(data,sim)
    after=fit(revised,tree,origin,1.)
    if transition:
        # Compare identical panel coordinates and avatar poses. Only disable
        # the new dynamics on the baseline. No saved mesh is an input.
        data=revised
        sim=fit(data,tree,origin,1.)
        sim.dynamic_relax=False
        assert after.dynamic_relax
        from stitch.preview import lib
        assert lib and hasattr(lib,'preview_stretch'),"Rebuild the native preview"
    else:
        # Preserve the earlier shoulder comparison and its original settings.
        after.dynamic_relax=False
    results=[]
    for label,model,cut in [('after',after,revised),('before',sim,data)]:
        ctx.scene.frame_set(1)
        results.append(capture(out/label,model,cut,body,ctx,tree,origin))
    for report in results:
        assert not report[:,1:7].any() and report[:,7].min()>0
    if transition:
        assert np.all(results[0][50:64,10]<results[1][50:64,10])
        assert results[0][50:64,10].max()<25
        assert results[0][:,7].min()>100
        for column in (11,13,14):
            assert results[0][:,column].mean()<=1.02*results[1][:,column].mean()
    else:
        assert np.all(results[0][:,8]<results[1][:,8])
    print("All 206 poses passed",flush=True)

if __name__=="__main__":main()
