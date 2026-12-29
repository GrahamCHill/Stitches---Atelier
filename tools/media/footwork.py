"""Encode the Blender footwear_motion.py Cycles sequence with FFmpeg."""
from pathlib import Path
import subprocess,sys
source=Path("frames/footwork")
out=Path("artifacts/motion")
out.mkdir(parents=True,exist_ok=True)
scale=1
if "--godot" in sys.argv:
    scale=2
    sys.argv.remove("--godot")
    source=Path("godot/frames/footwear_final")
    out=out/"godot"
    out.mkdir(exist_ok=True)
styles={"TRAINER":"Court trainer","BOOT":"Lace-up boot","LOAFER":"Penny loafer",
        "SANDAL":"Strap sandal","SLIDE":"Pool slide","SOCKS":"Ribbed sock"}

def run(*args):
    subprocess.run(["ffmpeg","-loglevel","error","-y",*args],check=True)

def text(label,x,y,size,color='fff6e6',extra=''):
    font=r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'" if sys.platform=='win32' else "font='Sans'"
    if isinstance(x,int):x*=scale
    y*=scale
    size*=scale
    return f"drawtext={font}:text='{label}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}{extra}"

for i,(style,title) in enumerate(styles.items(),1):
    if len(sys.argv)>1 and style not in sys.argv: continue
    if not (source/(style+"-034.png")).is_file():raise FileNotFoundError(style+" capture incomplete")
    labels=[text(f"0{i}  /  {title}",42,19,43),text("STITCHES    /    ATELIER",1560,29,25,'95d7cc'),
            text("WALK",890,26,30,'95d7cc',":enable='lt(n,22)'"),
            text("RUN",906,26,30,'95d7cc',":enable='gte(n,22)'")]
    for x,h in [(0,'1.87 m'),(960,'1.61 m')]:
        labels.append(text(h,x+428,595,23,'95d7cc'))
        for cx,view in [(112,'FRONT'),(480,'SIDE'),(848,'BACK')]:
            labels.append(text(view,f"{(cx+x)*scale}-tw/2",1033,22))
    graph=["[0:v]split=7[full][a][b][c][d][e][f]",f"[full]scale={1920*scale}:{480*scale}[top]"]
    for j,letter in enumerate('abcdef'):
        w=640 if j%3==1 else 280
        graph.append(f"[{letter}]crop={w}:460:{j*640+320-w//2}:500[{j}x]")
    graph+=[f"[0x][1x][2x][3x][4x][5x]hstack=6,scale={1920*scale}:{368*scale}[feet]",
            f"[top]pad={1920*scale}:{1080*scale}:0:{88*scale}:0x152829[stage]",
            f"[stage][feet]overlay=0:{640*scale},"+','.join(labels)+",split[walk][run]",
            "[walk]trim=end_frame=22,loop=1:size=22:start=0,setpts=N/(20*TB)[a1]",
            "[run]trim=start_frame=22,loop=2:size=13:start=0,setpts=N/(20*TB)[b1]",
            "[a1][b1]concat=n=2:v=1:a=0,format=yuv420p"]
    run("-framerate","20","-i",str(source/(style+"-%03d.png")),"-filter_complex",";".join(graph),
        "-c:v","libx264","-preset","fast","-crf","16","-movflags","+faststart",str(out/(style+".mp4")))
if len(sys.argv)==1:
    listing=out/'footwear.txt'
    listing.write_text(''.join(f"file '{name}.mp4'\n" for name in styles))
    run('-f','concat','-i',str(listing),'-c','copy','-movflags','+faststart',str(out/'footwear.mp4'))

