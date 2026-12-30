# SPDX-License-Identifier: GPL-3.0-or-later
"""Live raylib and SDL clients. The only inputs are rest data and the clock."""
import argparse
import ctypes as ct
from pathlib import Path
import subprocess
import time
import numpy as np
import native_gallery as gfx
from live_cloth import Actor
from cloth_contacts import regression


def draw(engine,actors,cut,tick,out=None,draw_frame=True):
    if draw_frame:engine.start()
    for i,actor in enumerate(actors):
        if cut==1:
            actor.buttons[3:]=[not (32<=tick<60),not (23<=tick<70),not (14<=tick<80)]
        body,x,centers=actor.step(cut,tick*.05)
        if out:
            if cut==0 or not (out/f'body_{i}_{tick:03}.pose').exists():
                body.astype('<f4').tofile(out/f'body_{i}_{tick:03}.pose')
            with (out/f'{gfx.cuts[cut]}_{i}_{tick:03}.bin').open('wb') as file:
                file.write(x.astype('<f4').tobytes())
                file.write(centers.astype('<f4').tobytes())
        if not draw_frame:continue
        for kind,xyz in ((0,body),(cut+1,x)):
            for j,angle in enumerate((0,np.pi/2,np.pi)):
                base=(-3.43+4.11*(i%2)+1.36*j,2.05*(1-i//2)+.043,0)
                data=gfx.draw_data(actor.meshes[kind],xyz,i,cut,not kind,angle,base)
                engine.draw(kind-1,*data)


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
    opts=parser.parse_args()
    if opts.angles and (not opts.capture or opts.backend=='test'):
        parser.error('--angles requires --capture and a renderer')
    gfx.W,gfx.H=1600,800
    out=opts.capture
    regression()
    actors=[Actor(i) for i in range(4)]
    if out:out.mkdir(exist_ok=True,parents=True)
    engine=None
    if opts.backend=='raylib':engine=gfx.Ray(bool(out))
    elif opts.backend!='test':engine=gfx.SDL(int(opts.backend[-1]),opts.library,bool(out))
    try:
        while True:
            for cut,style in enumerate(gfx.cuts):
                if opts.outfit and style!=opts.outfit:continue
                for actor in actors:actor.reset(cut)
                if opts.angles:
                    actor=actors[0]
                    body,x,_=actor.step(cut,0.)
                    origin=np.array([0,[1.55,1.35,.76,1.13][cut],0],dtype='f')
                    for j,angle in enumerate((0,np.pi/2,np.pi)):
                        engine.start()
                        for kind,xyz in ((0,body),(cut+1,x)):
                            data=gfx.draw_data(actor.meshes[kind],(xyz-origin)*(8.8/1.12),0,cut,
                                               not kind,angle,(0,2.07,0))
                            engine.draw(kind-1,*data)
                        engine.finish(out/f'{style}_{j}.png')
                    continue
                pipe=None
                if out and engine:
                    pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
                        '-s',f'{gfx.W}x{gfx.H}','-r','20','-i','-','-threads','3','-preset','veryfast',
                        '-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(out/(style+'.mp4'))],stdin=subprocess.PIPE)
                try:
                    start=time.perf_counter()
                    for tick in range(97):
                        draw(engine,actors,cut,tick,out,engine is not None)
                        if engine and not present(engine,pipe.stdin if pipe else None):return
                        if not out:time.sleep(max(0,start+.05*(tick+1)-time.perf_counter()))
                    print(opts.backend,style,'97 steps',round(time.perf_counter()-start,2),
                          'seconds, contacts',sum(a.contacts.hits for a in actors),flush=True)
                finally:
                    if pipe:
                        pipe.stdin.close()
                        if pipe.wait():raise RuntimeError('Video encoding failed')
            if out or not engine:break
    finally:
        if engine:engine.close()


if __name__=='__main__':main()
