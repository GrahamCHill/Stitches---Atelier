# SPDX-License-Identifier: GPL-3.0-or-later
"""Encode captures from the source root with FFmpeg and libx264.

Use --capture frames/<engine>CCD and repeat with --angles in <engine>DetailCCD
for each native engine. For Godot use --blocks-test instead of --capture,
1728x864 and absolute paths. Also run Godot --details in frames/MacroCCD
and repeat each full capture with --stress into <engine>Stress.
Render blender/examples/tailoring_macros.py once normally and again with -- --game.
"""
import subprocess
from pathlib import Path

media=Path('docs/media')
cuts=['HOODIE','JACKET','CARGO','DRESS']
engines=['Godot','raylib','SDL2','SDL3']


def assemble(engine, stress=False):
    suffix='Stress' if stress else 'CCD'
    label='Stress-' if stress else 'Fitting-'
    files=[]
    for cut in cuts:
        title={'CARGO':'Cargo trousers','JACKET':'Jacket','DRESS':'Sleeved dress','HOODIE':'Hoodie'}[cut]
        folder=Path('frames/Godot'+suffix)
        if engine=="Godot":assert len(list(folder.glob(cut+'_*.png')))==(32 if stress else 97)
        font=r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'"
        if not Path('C:/Windows/Fonts/segoeuib.ttf').exists():
            font="font='DejaVu Sans Bold'"
        filters=['scale=1728:864','pad=1728:1008:0:76:color=0x112a33',
                 'drawbox=x=862:y=76:w=4:h=864:color=0xabbabc:t=fill',
                 'drawbox=x=0:y=506:w=1728:h=4:color=0xabbabc:t=fill']
        def text(x,y,caption,col,size,cond="1"):
            filters.append(f"drawtext={font}:text='{caption}':fontsize={size}:x={x}:y={y}:fontcolor=0x{col}:enable='{cond}'")
        text(42,22,'ATELIER    /    '+engine,'9bdac8',27)
        text('(w-tw)/2',16,title,'ffffff',35)
        phases=[('TURN / SQUAT / JUMP','1')] if stress else [('WALK','lt(n,36)'),('TRANSITION','between(n,36,50)'),('RUN','gte(n,51)')]
        for action,test in phases:
            text('w-tw-40',20,action,'ffcf88',29,test)
        for j in range(2):
            for k in range(3):
                text(f'{144+j*864+k*288}-tw/2',959,['FRONT','SIDE','BACK'][k],'e0eeee',23)
        for x,y,body in [(16,95,'A'),(880,95,'B'),(16,528,'C'),(880,528,'D')]:
            text(x,y,body,'446065',26)
        dest=('Stress-' if stress else '')+f'{engine}-{cut}.mp4'
        files.append("file '"+dest+"'")
        src=['-framerate','20','-i',str(folder/(cut+'_%03d.png'))] if engine=='Godot' else ['-i','frames/'+engine+suffix+'/'+cut+'.mp4']
        subprocess.run(['ffmpeg','-y','-loglevel','error',*src,'-filter_threads','2','-vf',','.join(filters),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','frames/'+dest],check=True)
    lst='frames/'+engine+suffix+'-order.txt'
    Path(lst).write_text('\n'.join(files))
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',lst,'-c','copy','-movflags','+faststart','artifacts/'+label+engine+'.mp4'],check=True)


def encode(inputs,filters,out):
    args=['ffmpeg','-y','-loglevel','error']
    for item in inputs:args+=['-threads','2','-i',str(item)]
    args+=['-filter_complex_threads','3','-filter_complex',filters]
    if out.suffix=='.gif':args+=['-loop','0']
    else:args+=['-frames:v','1','-q:v','2']
    subprocess.run(args+[str(out)],check=True)


def still(files,w,cols,rows,out):
    filters=''.join(f'[{i}]scale={w}:-2:flags=lanczos,format=yuvj444p[s{i}];' for i in range(len(files)))
    for row in range(rows):
        filters+=''.join(f'[s{row*cols+j}]' for j in range(cols))+f'hstack=inputs={cols}[r{row}];'
    filters+=''.join(f'[r{i}]' for i in range(rows))+f'vstack=inputs={rows}'
    encode(files,filters,media/out)


palette='split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle'
still([f'frames/MacroCCD/{c}_000.png' for c in cuts],1080,2,2,'game-trim.jpg')
still([f'artifacts/{c}-game.png' for c in cuts],1080,2,2,'game-studio.jpg')
still([f'artifacts/{c}-tailoring.png' for c in cuts],960,2,2,'tailoring.jpg')
encode(['artifacts/REAR-tailoring.png'],'scale=1280:-2',media/'hood-rear.jpg')
for engine in engines:
    assemble(engine)
    assemble(engine,True)
    # Keep all three camera views and four body types on screen for both clips.
    playlist=Path('frames')/(engine+'-dress-list.txt')
    playlist.write_text(f"file '{engine}-DRESS.mp4'\nfile 'Stress-{engine}-DRESS.mp4'\n")
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',playlist,
                    '-c','copy','-movflags','+faststart',f'artifacts/Drape-{engine}.mp4'],check=True)
    folder=Path(f'frames/{engine}DetailCCD')
    still([folder/f'{c}_{i}.png' for c in cuts for i in range(3)],720,3,4,f'{engine}-fitting.jpg')
    encode([f'artifacts/Fitting-{engine}.mp4'],'fps=10,scale=768:-2:flags=lanczos,'+palette,
           media/f'{engine}-fitting.gif')
# One outfit per quadrant, one complete gait for each avatar.
inputs=[f'frames/Godot-{c}.mp4' for c in cuts]
graph=''.join(f'[{i}]crop=864:432:{864*(i%2)}:{76+432*(i//2)},fps=12,scale=512:256:flags=lanczos[c{i}];'
              for i in range(4))
encode(inputs,graph+'[c0][c1][c2][c3]xstack=inputs=4:layout=0_0|514_0|0_258|514_258:fill=0x253741,'+palette,
       media/'fitting-room.gif')

stress_inputs=[f'frames/Stress-Godot-{c}.mp4' for c in cuts]
encode(stress_inputs,graph+'[c0][c1][c2][c3]xstack=inputs=4:layout=0_0|514_0|0_258|514_258:fill=0x253741,'+palette,
       media/'stress-room.gif')

encode(['artifacts/Drape-Godot.mp4'],'fps=15,scale=960:-2,'+palette,Path('artifacts/Dress-gravity.gif'))
