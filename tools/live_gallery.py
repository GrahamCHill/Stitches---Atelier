# SPDX-License-Identifier: GPL-3.0-or-later
"""Live raylib and SDL clients. The only inputs are rest data and the clock."""
import argparse
import ctypes as ct
from pathlib import Path
import subprocess
import time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import bound_trim
import native_gallery as gfx
from live_cloth import Actor
from cloth_contacts import regression


def submit(actors,cut,tick,out=None,draw_frame=True):
    def advance(pair):
        i,actor=pair
        if cut==1 and not actor.stress:
            actor.buttons[3:]=[not (32<=tick<60),not (23<=tick<70),not (14<=tick<80)]
        body,x,centers=actor.step(cut,tick/actor.hz,actor.stress_pose(tick*20/actor.hz) if actor.stress else None,dt=1/actor.hz)
        if out:
            body.astype('<f4').tofile(out/f'body_{i}_{tick:03}.pose')
            with (out/f'{gfx.cuts[cut]}_{i}_{tick:03}.bin').open('wb') as file:
                file.write(x.astype('<f4').tobytes())
                file.write(centers.astype('<f4').tobytes())
        if not draw_frame:return []
        bases=[(-3.43+4.11*(i%2)+1.36*j,2.05*(1-i//2)+.043,0) for j in range(3)]
        if len(actors)==1:bases=[(-1.36+1.36*j,1.17,0) for j in range(3)]
        commands=[]
        for k,batch in enumerate(actor.batches[cut]):
            for data in batch.views(body if k==0 else x,bases,scale=.86 if actor.stress else 1.):
                commands.append((cut if k==1 else -1,data))
        return commands
    return [pool.submit(advance,pair) for pair in enumerate(actors)]


pool=ThreadPoolExecutor(max_workers=4)


def present(engine,pipe):
    if isinstance(engine,gfx.Ray):
        r=engine.r
        r.EndMode3D()
        if pipe:
            im=r.LoadImageFromScreen()
            r.ImageFormat(r.ffi.addressof(im),r.PIXELFORMAT_UNCOMPRESSED_R8G8B8A8)
            pipe.write(r.ffi.buffer(im.data,gfx.W*gfx.H*4))
            r.UnloadImage(im)
        r.EndDrawing()
        return not r.WindowShouldClose()
    g=engine.gl
    if pipe:
        rgba=g.glReadPixels(0,0,gfx.W,gfx.H,g.GL_RGBA,g.GL_UNSIGNED_BYTE)
        pipe.write(np.frombuffer(rgba,dtype='u1').reshape(gfx.H,-1)[::-1].tobytes())
    engine.call('GL_SwapWindow',[ct.c_void_p],None,engine.win)
    event=ct.create_string_buffer(256)
    returns=ct.c_int if engine.version==2 else ct.c_bool
    while engine.call('PollEvent',[ct.c_void_p],returns,ct.byref(event)):
        if ct.c_uint32.from_buffer(event).value==0x100:return False
    return True


def render_clock(engine,actors,limit,log):
    """Present at the requested rate while preserving each 50 ms cloth step."""
    count=32 if actors[0].stress else 97
    pending=submit(actors,3,0)
    batches=[f.result() for f in pending]
    tick=0
    records=[]
    before=start=time.perf_counter()
    deadline=start
    while True:
        if tick+1<count and before-start >= .05*(tick+1):
            batches=[f.result() for f in pending]
            tick+=1
        if pending is not None and (not records or records[-1][0]!=tick):
            pending=submit(actors,3,tick+1) if tick+1<count else None
        engine.start()
        for batch in batches:
            for style,data in batch:engine.draw(style,*data)
        if not present(engine,None):return
        if limit:
            deadline+=1/limit
            delay=deadline-time.perf_counter()
            if delay>.001:time.sleep(delay-.0006)
            while time.perf_counter()<deadline:pass
            if delay < -1/limit:deadline=time.perf_counter()
        now=time.perf_counter()
        records.append((tick,(now-before)*1000))
        before=now
        if tick==count-1 and now-start>=count*.05:break
    np.savetxt(log,records,fmt=['%d','%.6f'],delimiter=',')
    print('Render cap',limit,'frames',len(records),'fps',len(records)/(now-start),'physics',count/(now-start))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backend',choices=['raylib','SDL2','SDL3','test'])
    parser.add_argument('--library',help='SDL shared library')
    parser.add_argument('--capture',type=Path,help='Output directory for audit data and MP4')
    parser.add_argument('--outfit',choices=gfx.cuts)
    parser.add_argument('--angles',action='store_true',help='Capture three close views of body A')
    parser.add_argument('--bench',action='store_true')
    parser.add_argument('--timings',type=Path,help='Write measured frame intervals in ms for --bench --outfit')
    parser.add_argument('--render-fps',type=int,choices=[0,60,120],help='Benchmark separate display clock, 0 means uncapped')
    parser.add_argument('--solo',action='store_true')
    parser.add_argument('--stress',action='store_true',help='Fast turn, deep squat and jump')
    parser.add_argument('--physics-hz',type=int,choices=(20,60,120),default=20)
    parser.add_argument('--physics-only',action='store_true',help='Time pose plus solve without mesh uploads or drawing')
    opts=parser.parse_args()
    if (opts.physics_hz!=20 or opts.physics_only) and (opts.outfit!='DRESS' or opts.render_fps is not None):
        parser.error('Use --outfit DRESS without --render-fps for physics tests')
    if opts.physics_only and not opts.timings:parser.error('--physics-only requires --timings')
    if opts.angles and (not opts.capture or opts.backend=='test'):
        parser.error('--angles requires --capture and a renderer')
    if opts.timings and (not opts.bench or not opts.outfit or opts.capture):
        parser.error('--timings needs --bench --outfit and no capture')
    if opts.render_fps is not None and (not opts.timings or opts.outfit!='DRESS' or opts.backend=='test'):
        parser.error('--render-fps needs a renderer, --timings, --bench and --outfit DRESS')
    gfx.W,gfx.H=1600,800
    out=opts.capture
    regression()
    actors=[Actor(i) for i in range(1 if opts.solo else 4)]
    for i,actor in enumerate(actors):
        actor.stress=opts.stress
        actor.hz=opts.physics_hz
        actor.details=bound_trim.load(i)
        actor.batches=[[bound_trim.Batch(actor,i,c,k) for k in range(3)] for c in range(4)]
    if out:out.mkdir(exist_ok=True,parents=True)
    engine=None
    if opts.backend=='raylib':engine=gfx.Ray(bool(out or opts.bench))
    elif opts.backend!='test':engine=gfx.SDL(int(opts.backend[-1]),opts.library,bool(out or opts.bench))
    if opts.render_fps is not None and isinstance(engine,gfx.SDL):
        # A synchronized GL swap would silently impose the desktop refresh rate.
        result=engine.call('GL_SetSwapInterval',[ct.c_int],ct.c_int if engine.version==2 else ct.c_bool,0)
        print('Swap interval disabled',result==0 if engine.version==2 else bool(result))
    try:
        while True:
            for cut,style in enumerate(gfx.cuts):
                if opts.outfit and style!=opts.outfit:continue
                for actor in actors:actor.reset(cut)
                if opts.angles:
                    actor=actors[0]
                    body,x,_=actor.step(cut,0.)
                    origin=np.array([0,[1.55,1.35,.76,1.13][cut],0],dtype='f')
                    views=[list(batch.views(body if k==0 else x,[(0,2.07,0)]*3,origin))
                           for k,batch in enumerate(actor.batches[cut])]
                    for j in range(3):
                        engine.start()
                        for k,data in enumerate(views):
                            engine.draw(cut if k==1 else -1,*data[j])
                        engine.finish(out/f'{style}_{j}.png')
                    continue
                pipe=None
                if out and engine:
                    pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
                        '-s',f'{gfx.W}x{gfx.H}','-r',str(opts.physics_hz),'-i','-','-threads','3','-preset','veryfast',
                        '-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(out/(style+'.mp4'))],stdin=subprocess.PIPE)
                try:
                    if opts.timings:
                        warm=[f.result() for f in submit(actors,cut,0,None,engine is not None)]
                        if engine:
                            engine.start()
                            for batch in warm:
                                for style_id,data in batch:engine.draw(style_id,*data)
                            if not present(engine,None):return
                        for actor in actors:actor.reset(cut)
                    if opts.render_fps is not None:
                        render_clock(engine,actors,opts.render_fps,opts.timings)
                        continue
                    start=before=time.perf_counter()
                    times=[]
                    count=1+(31 if opts.stress else 96)*opts.physics_hz//20
                    draw=engine is not None and not opts.physics_only
                    pending=submit(actors,cut,0,out,draw)
                    for tick in range(count):
                        # Dynamic arrays belong to this frame. The following
                        # step can run concurrently with the graphics calls.
                        batches=[f.result() for f in pending]
                        if tick+1<count:
                            pending=submit(actors,cut,tick+1,out,draw)
                        if draw:
                            engine.start()
                            for commands in batches:
                                for style_id,data in commands:engine.draw(style_id,*data)
                            if not present(engine,pipe.stdin if pipe else None):return
                        now=time.perf_counter()
                        times.append((now-before)*1000)
                        before=now
                        if not out and not opts.bench:time.sleep(max(0,start+(tick+1)/opts.physics_hz-now))
                    if opts.timings:np.savetxt(opts.timings,times,fmt='%.6f')
                    sample=times if opts.timings else times[2:]
                    print('Benchmark',len(actors),style,'mean ms',np.mean(sample),'p95',np.percentile(sample,95))
                    print(opts.backend,style,tick+1,'steps',round(time.perf_counter()-start,2),
                          'seconds, contacts',sum(a.contacts.hits for a in actors),flush=True)
                finally:
                    if pipe:
                        pipe.stdin.close()
                        if pipe.wait():raise RuntimeError('Video encoding failed')
            if out or opts.bench or not engine:break
    finally:
        if engine:engine.close()


if __name__=='__main__':main()
