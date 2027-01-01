# SPDX-License-Identifier: GPL-3.0-or-later
"""Run only in a fresh Blender UI from the repository root. See tutorial 12."""
import sys
if "--factory-startup" not in sys.argv or "--enable-event-simulate" not in sys.argv:
    raise RuntimeError("Launch a dedicated factory-startup Blender for this benchmark")
import bpy,math,traceback,os
from pathlib import Path
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'blender'))
import stitch
ctx=bpy.context
out=root/'frames/planehood'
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
    stride.pose(rig,j,body,1.81,0,18,180)
    ctx.scene.frame_set(1)
    stitch.tools.activate(ctx,body)
    s.spacing=int(os.getenv('STITCH_SPACING','42'))
    ctx.view_layer.update()
    live=[]
    cls=stitch.studio.STITCH_OT_studio
    import time
    times,draws,clock=[],[],[]
    advance,paint=cls.advance,cls.paint
    def measure(self,context):
        t=time.perf_counter()
        active=self.animate and context.scene.frame_current<context.scene.frame_end
        advance(self,context)
        if active:
            assert self.sim.contact and self.sim.accelerated and np.isfinite(self.sim.x).all()
            clock.append(time.perf_counter())
            times.append((clock[-1]-t)*1000)
    def post(self):
        paint(self)
        if self.frame>1 and getattr(self,'previous_frame',0)!=self.frame:
            self.previous_frame=self.frame
            draws.append(time.perf_counter())
    cls.advance,cls.paint=measure,post
    original=cls.center
    def center(op):
        if not live:live.append(op)
        original(op)
    cls.center=center
    print(bpy.ops.stitch.studio('INVOKE_DEFAULT'),flush=True)
    yield .7
    op=live[0]
    import gpu
    print('triangular',op.tree.rigid_topology,flush=True)
    print('GPU',gpu.platform.renderer_get(),flush=True)
    print('ORIGIN',op.obj.location,flush=True)
    import numpy as np
    capture='--capture' in sys.argv
    def shot(i):
        if capture:bpy.ops.screen.screenshot_area(filepath=str(out/f'view{i:03}.png'))
    def tool(t):
        op.mouse=Vector(((stitch.studio.TOOLS.index(t)+.5)*op.w/8,op.h-55))
        op.click()
    def click(i,q):
        op.mouse=op.project(q,i)
        op.click()
    def press(key,shift=False):
        from types import SimpleNamespace
        op.run(ctx,SimpleNamespace(type=key,value='PRESS',mouse_x=ctx.region.x,mouse_y=ctx.region.y,shift=shift,ctrl=False))
    op.rv.view_distance=2.19
    op.zoom=.92
    op.center()
    op.rv.view_location.z=1.30
    yield .2
    shot(0)
    sleeve=[(.22,-.037),(.456,-.214),(.575,-.094),(.234,.230)]
    hood=[(-.15,-.202),(.01,-.10),(.135,-.12),(.154,.096),(.11,.175),(.015,.208),(-.165,.185),(-.157,.105),(-.130,-.06)]
    # Alternate front/back so the two sheets sit on opposite sides of the rig.
    for i in range(8):
        tool("Draw")
        yield .12
        if i<2:
            pts=[(-.226,-.393),(.226,-.393),(.22,-.037),(.234,.230),(.098,.26),(0,.155 if i==0 else .239),(-.098,.26),(-.234,.23),(-.22,-.037)]
        elif i<6:
            pts=[(x-.4,y) for x,y in sleeve] if i<4 else [(.4-x,y) for x,y in reversed(sleeve)]
        else:pts=hood
        for k,q in enumerate(pts):
            click(i,q)
            if k==len(pts)-1:
                yield .13
                shot(1+i*2)
        press("RET")
        if i>=6:
            press("V")
            for k in range(4):press("UP_ARROW",True)
            for k in range(5):press("D",True)
        elif i>=2:
            for k in range(4):press("RIGHT_ARROW" if i<4 else "LEFT_ARROW",True)
        yield .15
        shot(2+i*2)
    op.rv.view_rotation=Quaternion((0,0,1),.42)@Quaternion((1,0,0),math.pi/2)
    op.center()
    tool("Sew")
    pairs=[(0,k,1,k,False) for k in [1,8,3,6]]
    pairs += [(i,2,i+2,3,True) for i in (0,1)]+[(i,7,i+4,3,True) for i in (0,1)]
    pairs += [(i,k,i+1,k,False) for i in (2,4) for k in (0,2)]
    pairs += [(6,k,7,k,False) for k in (2,3,4,5)]
    pairs += [(0,4,7,0,True),(0,5,6,0,False),(1,4,7,1,False),(1,5,6,1,True)]
    assert len(pairs)==20
    for j,(a,b,c,d,flip) in enumerate(pairs):
        def mid(s,i):
            path=stitch.studio.curve(op.data['pieces'][s],i)
            return path[0].lerp(path[-1],.5)
        click(a,mid(a,b))
        assert op.first==[a,b],(op.first,a,b)
        op.mouse=op.project(mid(c,d),c)
        op.flip=op.direction([c,d])!=flip
        if j in (0,4,12,16):
            yield .13
            shot(17+j*2)
        op.click()
        assert op.data['seams'][-1]==[[a,b],[c,d],flip]
        if j%2:
            yield .15
            shot(18+j*2)
    tool("Grab")
    op.rv.view_rotation=Quaternion((1,0,0),math.pi/2)
    op.center()
    print("START",len(op.sim.x),len(op.tree.tris),flush=True)
    for i in range(56):
        op.advance(ctx)
        if i<12 or i%5==0:
            yield .08
            shot(60+i)
    print('DRAPE',op.sim.accelerated,max(np.linalg.norm(op.sim.x[a]-op.sim.x[b]) for a,b in op.sim.links),flush=True)
    press('J')
    yield .15
    shot(120)
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    press('P')
    op.radius=.066
    for x,y,z in [(-.17,-.07,.205),(.17,-.07,.205),(-.065,-.12,.488),(.065,-.12,.488)]:
        op.mouse=location_3d_to_region_2d(ctx.region,op.rv,op.obj.location+Vector((x,y,z)))
        op.brush()
    yield .15
    shot(121)
    print('Pin count',np.count_nonzero(op.sim.pin),flush=True)
    tool('Grab')
    op.rv.view_distance=2.95
    op.center()
    op.rv.view_location.z=.99
    ctx.scene.frame_end=181
    ctx.scene.render.fps=60
    print("WELDED",len(op.obj.data.vertices),flush=True)
    if capture:
        op.animate=True
        op.note="Animated avatar   /   Self-contact"
        for i in range(72):
            op.advance(ctx)
            op.rv.view_rotation=Quaternion((0,0,1),.78*math.sin(i*math.pi/71))@Quaternion((1,0,0),math.pi/2)
            op.center()
            op.rv.view_location.z=.99
            yield .08
            shot(130+i)
    else:
        start=time.perf_counter()
        press('A')
        while ctx.scene.frame_current<181:
            if time.perf_counter()-start>40:raise RuntimeError('Playback stalled')
            yield .04
        op.play=False
        yield .25
        print('TIMES',len(times),len(draws),flush=True)
        assert len(times)==180
        print('All updates mean/p95 ms',np.mean(times),np.percentile(times,95),flush=True)
        print('All frames FPS',(len(draws)-1)/(draws[-1]-draws[0]),flush=True)
        print('physics ms',np.percentile(times[10:],[50,95,99]),np.mean(times[10:]),'fps',1000/np.mean(times[10:]),flush=True)
        print('DRAW FPS',(len(draws)-11)/(draws[-1]-draws[10]),'draw ms',np.percentile(np.diff(draws[10:])*1000,[50,95]),flush=True)
        print('CLOCK FPS',170/(clock[-1]-clock[9]),flush=True)
    print("DONE",flush=True)

    ctx.window.event_simulate(type="ESC",value="PRESS")
    ctx.window.event_simulate(type="ESC",value="RELEASE")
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
