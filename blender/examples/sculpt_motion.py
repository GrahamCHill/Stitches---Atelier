# SPDX-License-Identifier: GPL-3.0-or-later
"""Run only in a fresh Blender UI from the repository root. See tutorial 13."""
import sys
if "--factory-startup" not in sys.argv or "--enable-event-simulate" not in sys.argv:
    raise RuntimeError("Launch a dedicated factory-startup Blender for this recording")
import bpy,math,traceback
from pathlib import Path
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender'))
import stitch
ctx=bpy.context
out=root/'frames/sculpt-motion'
out.mkdir(exist_ok=True,parents=True)
ctx.preferences.view.show_splash=False
def steps():
    ctx.window.event_simulate(type='ESC',value='PRESS')
    ctx.window.event_simulate(type='ESC',value='RELEASE')
    yield .6
    stitch.atelier.STITCH_PT_atelier.bl_options={'DEFAULT_CLOSED'}
    stitch.register()
    if '--light' in sys.argv:
        ctx.preferences.system.viewport_aa='OFF'
        ctx.space_data.show_gizmo=False
        bpy.ops.screen.screen_full_area(use_hide_panels=True)
        yield .6
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    ctx.preferences.view.show_splash=False
    s=ctx.scene.stitch
    sys.path.insert(0,str(root/'blender/examples'))
    import stride
    verts,faces,j=stride.load('asian-male','maxmuscle-averageweight',.58,1.81)
    body=stitch.create(ctx,'Rowan',verts,faces,(0,0,0))
    for color in [(.49,.44,.37),(.043,.061,.09),(.12,.16,.175)]:
        mat=bpy.data.materials.new('Mannequin')
        mat.diffuse_color=(*color,1)
        body.data.materials.append(mat)
    for f in body.data.polygons:
        f.use_smooth=True
        f.material_index=1 if f.center.z<1.02 and abs(f.center.x)<.32 else 0
    s.body=body


    stitch.tools.activate(ctx,body)
    mod=body.modifiers.new('Game topology','DECIMATE')
    mod.ratio=.14
    mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    rig=stride.skeleton(ctx,body,1.81,j)
    stride.pose(rig,j,body,1.81,0,18,85,athletic=True)
    ctx.scene.frame_set(1)
    stitch.tools.activate(ctx,body)
    s.spacing=28
    ctx.view_layer.update()
    live=[]
    cls=stitch.studio.STITCH_OT_studio
    original_center=cls.center
    def center(op):
        if not live:live.append(op)
        original_center(op)
    cls.center=center
    print(bpy.ops.stitch.studio('INVOKE_DEFAULT',block='KIMONO'),flush=True)
    yield .7
    op=live[0]
    assert op.sim.wrap
    print('KIMONO',len(op.obj.data.vertices),len(op.obj.data.polygons),flush=True)
    import numpy as np
    from stitch.live_sculpt import coordinates,original
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from types import SimpleNamespace
    from kimono_motion import check_frame
    obj=op.obj
    mesh=obj.data
    op.rv.view_distance=1.81
    op.center()
    op.rv.view_location.z=1.28
    ctx.space_data.show_gizmo=False
    ctx.scene.render.fps=20
    def shoot(i):
        bpy.ops.screen.screenshot_area(filepath=str(out/f'brush{i:03}.png'))
    def event(key,pos=(0,0),value='PRESS'):
        op.run(ctx,SimpleNamespace(type=key,value=value,mouse_x=ctx.region.x+int(pos[0]),
               mouse_y=ctx.region.y+int(pos[1]),shift=False,ctrl=False))
    def mouse(x,z):
        return location_3d_to_region_2d(ctx.region,op.rv,obj.location+Vector((x,-.2,z)))
    clean=coordinates(mesh)
    yield .35
    shoot(0)
    event('S')
    event('LEFT_BRACKET')
    event('LEFT_BRACKET')
    event('MOUSEMOVE',mouse(.102,.074),'NOTHING')
    yield .22
    shoot(1)
    index=2
    for sign in [1,-1]:
        for start,end in [((.094,.075),(.203,.17)),((.137,.04),(.234,.123)),
                          ((.225,.035),(.284,.065))]:
            for i in range(13):
                x,z=np.array(start)+(np.array(end)-start)*i/12
                pos=mouse(sign*x,z)
                event('MOUSEMOVE' if i else 'LEFTMOUSE',pos,'NOTHING' if i else 'PRESS')
                if i%3==0:
                    yield .09
                    shoot(index)
                    index+=1
            event('LEFTMOUSE',pos,'RELEASE')
    edited=coordinates(mesh)
    magnitude=np.linalg.norm(edited-clean,axis=1)
    print("SCULPT",index,np.count_nonzero(magnitude>1e-6),magnitude.max(),flush=True)
    assert magnitude.max()>.005
    def leave():
        for val in ('PRESS','RELEASE'):ctx.window.event_simulate(type="ESC",value=val)
    leave()
    yield .45
    stitch.tools.activate(ctx,obj)
    assert bpy.ops.stitch.live_sculpt(action='START')=={'FINISHED'}
    assert ctx.mode=='SCULPT' and ctx.object==obj
    yield .25
    assert bpy.ops.stitch.live_sculpt(action='SAVE')=={'FINISHED'}
    assert np.allclose(coordinates(mesh),edited,atol=1e-6)
    live.clear()
    assert bpy.ops.stitch.studio('INVOKE_DEFAULT',block='FREE')=={'RUNNING_MODAL'}
    yield .35
    op=live[0]
    print('Reopen max error',np.abs(coordinates(mesh)-edited).max(),flush=True)
    assert op.obj==obj and np.allclose(coordinates(mesh),edited,atol=1e-5)
    print('Native save and reopen passed',flush=True)
    from stitch.kimono import fit
    control=fit(op.data,op.tree,op.obj.location,1.)
    assert np.any(op.sim.sculpt_rest.margin)
    assert not np.allclose(op.sim.groups[0][3],control.groups[0][3])
    print('Rest lengths and contact offsets changed',flush=True)
    op.animate=True
    w=op.sim.wrap
    np.savez(out/'base.npz',faces=w.faces,materials=w.mats,body=op.tree.tris)
    report=[]
    for f in range(1,104):
        if f>1:
            op.advance(ctx)
            control.follow(op.tree)
            control.advance()
            control.advance()
        assert not op.sim.pin.any() and op.sim.contact
        delta=np.linalg.norm(op.sim.x-control.x,axis=1)
        assert delta.max()>.0001,f
        x=coordinates(mesh).astype('f')+np.asarray(obj.location,dtype='f')
        counts,overlap=check_frame(w,x,op.tree)
        report.append([f,*counts,overlap,int(np.sum(delta>1e-6)),round(delta.max()*1000000)])
        np.savez(out/f'{f:03}.npz',x=x,body=op.tree.xyz)
        if f%10==0:print("frame",f,flush=True)
        if any(counts):print("HIT",f,counts,flush=True)
    np.savetxt(out/'audit.csv',report,fmt='%d',delimiter=',',comments='',
               header='frame,cloth_body,collar_body,obi_body,cloth_self,cloth_obi,obi_self,overlap_mm,changed_particles,max_difference_um')
    assert not np.asarray(report)[:,1:7].any()
    assert min(r[7] for r in report)>0
    print('Sculpt audit passed on 103 frames',flush=True)
    leave()
    yield .2
gen=steps()
def tick():
    global area
    try:
        area=next(a for a in ctx.window.screen.areas if a.type=='VIEW_3D')
        with ctx.temp_override(area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
            t=next(gen)
            area.tag_redraw()
            return t
    except StopIteration:pass
    except Exception:traceback.print_exc()
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick,first_interval=1.0)
