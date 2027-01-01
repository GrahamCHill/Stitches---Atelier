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
out=root/'frames/kimono'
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
    s.spacing=28
    ctx.view_layer.update()
    live=[]
    cls=stitch.studio.STITCH_OT_studio
    original=cls.center
    def center(op):
        if not live:live.append(op)
        original(op)
    cls.center=center
    print(bpy.ops.stitch.studio('INVOKE_DEFAULT'),flush=True)
    yield .7
    op=live[0]
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    import numpy as np
    def shot(i):
        bpy.ops.screen.screenshot_area(filepath=str(out/f'view{i:03}.png'))
    def tool(t):
        op.mouse=Vector(((stitch.studio.TOOLS.index(t)+.5)*op.w/8,op.h-55))
        op.click()
    def click(i,q):
        op.mouse=op.project(q,i)
        op.click()
    def press(key,shift=False):
        from types import SimpleNamespace
        op.run(ctx,SimpleNamespace(type=key,value='PRESS',mouse_x=ctx.region.x,mouse_y=ctx.region.y,shift=shift,ctrl=False))
    def brush(x,z):
        op.mouse=location_3d_to_region_2d(ctx.region,op.rv,op.obj.location+Vector((x,-.2,z)))
        op.brush()
    def angle(a,dist=2.34,z=1.21):
        op.rv.view_distance=dist
        op.rv.view_rotation=Quaternion((0,0,1),a)@Quaternion((1,0,0),math.pi/2)
        op.center()
        op.rv.view_location.z=z
    angle(0)
    op.zoom=.73
    yield .22
    shot(0)
    # The first two panels are reflected. Keep the same edge numbers
    # in the instructions by converting them back after reflection.
    def edge(slot,k):
        return (len(op.data['pieces'][slot]['points'])-2-k)%len(op.data['pieces'][slot]['points']) if slot<2 else k
    def tint():
        mesh=op.obj.data
        if len(mesh.materials)<2:
            mat=bpy.data.materials.new('Underlap')
            mat.diffuse_color=(.055,.106,.255,1)
            mesh.materials.append(mat)
            mesh.materials[0].diffuse_color=(.028,.32,.34,1)
        # Illustration colours only. Track panel IDs through welded UV corners.
        ids=[]
        for i in range(len(op.data['pieces'])):
            ids.extend([i]*len(op.panel_cache[i][1][0]))
        ids=np.array(ids)
        a=op.sim.weld.corners if op.sim.weld else np.asarray(op.sim.faces).ravel()
        panel=ids[a].reshape(-1,3)[:,0]
        mat=np.where(panel==0,1,0).astype(np.int32)
        mesh.polygons.foreach_set("material_index",mat)
        mesh.update()
    for i in range(4):
        tool('Draw')
        yield .14
        outline=[(.237,-.49),(.222,-.054),(.36,-.289),(.503,-.068),(.235,.224),(.091,.26)]
        outline+=[(0,.242),(0,-.49)] if i%2 else [(-.114,-.066),(-.114,-.49)]
        if i<2:outline=[(-x,z) for x,z in reversed(outline)]
        for k,q in enumerate(outline):
            click(i,q)
            if k==7:
                yield .14
                shot(1+i*2)
        press("RET")
        if i in (0,2):
            tool('Move')
            click(i,(0,0))
            op.drag=None
            assert op.slot==i
            for _ in range(5 if i==0 else 1):press('D',True)
        tint()
        yield .15
        shot(2+i*2)
    print('Depths',[piece['depth'] for piece in op.data['pieces']],flush=True)
    for k,a in enumerate([.24,.57,.95,1.22,.95,.57,.24,0]):
        angle(a)
        yield .11
        shot(9+k)
    tool('Sew')
    pairs=[(1,6,3,6)]+[(i,k,i+1,k) for i in (0,2) for k in (4,3,1,0)]
    for j,(a,b,c,d) in enumerate(pairs):
        def mid(s,i):
            path=stitch.studio.curve(op.data['pieces'][s],i)
            return path[0].lerp(path[-1],.5)
        b,d=edge(a,b),edge(c,d)
        click(a,mid(a,b))
        assert op.first==[a,b],(op.first,a,b)
        op.mouse=op.project(mid(c,d),c)
        if j in (0,1,5):
            yield .14
            shot(17+j*2)
        op.click()
        assert op.data['seams'][-1][:2]==[[a,b],[c,d]]
        tint()
        yield .14
        shot(18+j*2)
    tool('Grab')
    yield .14
    shot(35)
    press('P')
    for _ in range(3):press('RIGHT_BRACKET')
    for x in (-.076,.076):brush(x,-.076)
    yield .14
    shot(36)
    tool('Grab')
    for i in range(60):
        op.advance(ctx)
        if i<12 or i%5==0:
            yield .06
            shot(40+i)
    print('DRAPE',op.sim.accelerated,max(np.linalg.norm(op.sim.x[a]-op.sim.x[b]) for a,b in op.sim.links),flush=True)
    assert len(op.data['seams'])==9
    press('J')
    tint()
    yield .15
    shot(100)
    angle(0,1.50,1.25)
    press('P')
    for _ in range(5):press('LEFT_BRACKET')
    for x,z in [(-.07,-.073),(.082,-.073),(-.145,.198),(.145,.198)]:brush(x,z)
    print('PINS',np.count_nonzero(op.sim.pin),flush=True)
    yield .15
    shot(101)
    tool('Grab')
    for i in range(28):
        op.advance(ctx)
        angle(.69*math.sin(2*math.pi*i/27),1.53,1.25)
        yield .06
        shot(102+i)
    angle(0)
    yield .15
    shot(130)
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
