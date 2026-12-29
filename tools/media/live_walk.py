"""Encode the exact 35 sampled Godot walk and run frames from three views."""
from pathlib import Path
import subprocess
source=Path("godot/frames/live_walk")
out=Path("artifacts/motion/live")
out.mkdir(parents=True,exist_ok=True)
def run(*args):
    subprocess.run(["ffmpeg","-loglevel","error","-y",*args],check=True)
clips=[]
for j,label in enumerate(["FRONT","SIDE","BACK"]):
    pattern=source/f"view{j}_%03d.jpg"
    if not (source/f"view{j}_034.jpg").exists():raise RuntimeError("Incomplete capture")
    font=r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'" if __import__('sys').platform=='win32' else "font='Sans'"
    def text(content,x,y,size,color='f6f1e8',condition="1"):
        return f"drawtext={font}:text='{content}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}:enable='{condition}'"
    labels=[text("STITCHES    /    ATELIER",126,116,58), text(label,'(w-tw)/2',116,58,'94dace'),
            text("WALK",'w-tw-126',116,58,'94dace','lt(n,22)'),
            text("RUN",'w-tw-126',116,58,'94dace','gte(n,22)')]
    for i,title in enumerate(['Hoodie','Zip jacket','Cargo trousers','Sleeved dress']):
        labels.append(text(title,f'{480+i*960}-tw/2',2000,54))
    graph=','.join(labels)+",split[w][r];[w]trim=end_frame=22,loop=2:size=22:start=0,setpts=N/(20*TB)[a];[r]trim=start_frame=22,loop=4:size=13:start=0,setpts=N/(20*TB)[b];[a][b]concat=n=2:v=1:a=0,format=yuv420p"
    dest=out/(label.lower()+'.mp4')
    run('-framerate','20','-i',str(pattern),'-filter_complex',graph,'-c:v','libx264','-crf','16','-preset','veryfast','-movflags','+faststart',str(dest))
    clips.append(dest)
listing=out/'views.txt'
listing.write_text(''.join(f"file '{p.name}'\n" for p in clips))
run('-f','concat','-i',str(listing),'-c','copy','-movflags','+faststart',str(out/'all-views.mp4'))
run('-i',str(out/'all-views.mp4'),'-vf',"select='lt(mod(n,131),22)+between(mod(n,131),66,78)',setpts=N/(20*TB),fps=12,scale=896:-2,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=5",'-loop','0',str(out/'preview.gif'))

