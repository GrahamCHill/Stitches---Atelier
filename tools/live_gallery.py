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


def draw(engine,actors,cut,tick,out=None,draw_frame=True):
    if draw_frame:engine.start()
    def advance(pair):
        i,actor=pair
        if cut==1 and not actor.stress:
            actor.buttons[3:]=[not (32<=tick<60),not (23<=tick<70),not (14<=tick<80)]
        body,x,centers=actor.step(cut,tick*.05,actor.stress_pose(tick) if actor.stress else None)
        if out:
            if cut==0 or not (out/f'body_{i}_{tick:03}.pose').exists():
                body.astype('<f4').tofile(out/f'body_{i}_{tick:03}.pose')
            with (out/f'{gfx.cuts[cut]}_{i}_{tick:03}.bin').open('wb') as file:
                file.write(x.astype('<f4').tobytes())
                file.write(centers.astype('<f4').tobytes())
        if not draw_frame:return []
        bases=[(-3.43+4.11*(i%2)+1.36*j,2.05*(1-i//2)+.043,0) for j in range(3)]
        if len(actors)==1:bases=[(-1.36+1.36*j,1.17,0) for j in range(3)]
        commands=[]
        for k,batch in enumerate(actor.batches[cut]):
            for base,data in zip(bases,batch.views(body if k==0 else x,bases)):
                if actor.stress:
                    data[0][:]=(data[0]-base)*.86+base
                commands.append((cut if k==1 else -1,data))
        return commands
    for commands in pool.map(advance,enumerate(actors)):
        for style,data in commands:engine.draw(style,*data)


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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backend',choices=['raylib','SDL2','SDL3','test'])
    parser.add_argument('--library',help='SDL shared library')
    parser.add_argument('--capture',type=Path,help='Output directory for audit data and MP4')
    parser.add_argument('--outfit',choices=gfx.cuts)
    parser.add_argument('--angles',action='store_true',help='Capture three close views of body A')
    parser.add_argument('--bench',action='store_true')
    parser.add_argument('--solo',action='store_true')
    parser.add_argument('--stress',action='store_true',help='Fast turn, deep squat and jump')
    opts=parser.parse_args()
    if opts.angles and (not opts.capture or opts.backend=='test'):
        parser.error('--angles requires --capture and a renderer')
    gfx.W,gfx.H=1600,800
    out=opts.capture
    regression()
    actors=[Actor(i) for i in range(1 if opts.solo else 4)]
    for i,actor in enumerate(actors):
        actor.stress=opts.stress
        actor.details=bound_trim.load(i)
        actor.batches=[[bound_trim.Batch(actor,i,c,k) for k in range(3)] for c in range(4)]
    if out:out.mkdir(exist_ok=True,parents=True)
    engine=None
    if opts.backend=='raylib':engine=gfx.Ray(bool(out or opts.bench))
    elif opts.backend!='test':engine=gfx.SDL(int(opts.backend[-1]),opts.library,bool(out or opts.bench))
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
                        '-s',f'{gfx.W}x{gfx.H}','-r','20','-i','-','-threads','3','-preset','veryfast',
                        '-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(out/(style+'.mp4'))],stdin=subprocess.PIPE)
                try:
                    start=time.perf_counter()
                    times=[]
                    for tick in range(32 if opts.stress else 97):
                        before=time.perf_counter()
                        draw(engine,actors,cut,tick,out,engine is not None)
                        if engine and not present(engine,pipe.stdin if pipe else None):return
                        if tick>1:times.append((time.perf_counter()-before)*1000)
                        if not out and not opts.bench:time.sleep(max(0,start+.05*(tick+1)-time.perf_counter()))
                    print('Benchmark',len(actors),style,'mean ms',np.mean(times),'p95',np.percentile(times,95))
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
