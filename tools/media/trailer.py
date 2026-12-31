# SPDX-License-Identifier: GPL-3.0-or-later
"""Compose the silent README trailer from renders and actual Blender captures."""
from pathlib import Path
import subprocess

media=Path("docs/media")
font=r"fontfile='C\:/Windows/Fonts/seguisb.ttf'" if Path("C:/Windows/Fonts/seguisb.ttf").exists() else "font='DejaVu Sans Bold'"
display=r"fontfile='C\:/Windows/Fonts/georgia.ttf'" if Path("C:/Windows/Fonts/georgia.ttf").exists() else "font='DejaVu Serif'"


def title(label,x,y,size,color="f5eee3",face=font):
    return f",drawtext={face}:text='{label}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}"


def run(*args):
    subprocess.run(["ffmpeg","-loglevel","error","-y",*args],check=True)


ink="10252b"
gold="e5b076"
card="scale=712:520:force_original_aspect_ratio=increase,crop=712:520,pad=1280:520:568:0:color=0x"+ink
card+=title("S T I T C H E S",59,102,36,gold)+title("Atelier",52,164,126,face=display)
card+=",drawbox=x=62:y=329:w=437:h=1:color=0x537077:t=fill"
card+=title("Clothing design for Blender",60,361,28)
for y in range(4,520,16):
    card+=f",drawbox=x=550:y={y}:w=2:h=8:color=0x9e876b:t=fill"
run("-i",media/"neckline.jpg","-vf",card,"-frames:v","1","-q:v","2",media/"cover.jpg")
scenes=[
    ("cover.jpg",2.5,1,"",""),
    ("blender-hoodie.gif",9,3,"01    /    PATTERN","Draw and sew a hoodie on a character"),
    ("buttons.gif",6.8,1,"02    /    FASTENERS","Close each button independently"),
    ("bow-ribbon.png",3.5,1,"03    /    ACCESSORIES","Shape a bow and finish the ribbon ends"),
    ("fitting-room.gif",4.8,1,"04    /    MOTION","Check the fit from three angles in Godot"),
    ("game-studio.jpg",3.2,1,"05    /    DETAIL","Inspect the game meshes under studio lighting"),
    ("cover.jpg",2,1,"","")]
args,graph=[],[]
for i,(file,seconds,speed,chapter,line) in enumerate(scenes):
    if file.endswith(("jpg","png")):args+=["-loop","1","-framerate","25","-t",str(seconds)]
    args+=["-i",media/file]
    width=1280 if not line or file=="fitting-room.gif" else 900
    height=720 if not line else 600
    f=(f"[{i}:v]setpts=(PTS-STARTPTS)/{speed},fps=25,tpad=stop_mode=clone:stop_duration=1,"
       f"trim=duration={seconds},scale={width}:{height}:force_original_aspect_ratio=decrease,"
       f"setsar=1,pad=1280:720:(ow-iw)/2:({height}-ih)/2:color=0x{ink}")
    if line:
        f+=title(chapter,53,646,24,gold)+title(line,358,640,32)
    f+=f",fade=in:d=0.16,fade=out:st={seconds-.20}:d=0.2,format=yuv420p[v{i}];"
    graph.append(f)
graph.append("".join(f"[v{i}]" for i in range(len(scenes)))+f"concat=n={len(scenes)}:v=1:a=0[out]")
run(*args,"-filter_complex_threads","2","-filter_complex","".join(graph),"-map","[out]",
    "-c:v","libx264","-threads","5","-crf","19","-preset","fast","-movflags","+faststart",media/"trailer.mp4")
