# SPDX-License-Identifier: GPL-3.0-or-later
"""Attach measured frame times to matching captures. Run from the repo root.

Use --timings frames/<engine>RealRun.txt and repeat with --stress into
<engine>RealStress.txt. Capture into frames/<engine>PerfRun and PerfStress.
Render and readback are separate passes so encoding never biases the FPS.
"""
import csv
from pathlib import Path
import subprocess

root=Path("frames")
out=Path("artifacts")
out.mkdir(exist_ok=True)
engines=["Godot","raylib","SDL2","SDL3"]


def render(engine, report):
    inputs=[]
    filters=[]
    times=[]
    for j,(clip,count) in enumerate([("Run",97),("Stress",32)]):
        folder=root/(engine+"Perf"+clip)
        intervals=list(map(float,(root/(engine+"Real"+clip+".txt")).read_text().split()))
        assert len(intervals)==count and min(intervals)>0
        times.extend(intervals)
        for i,ms in enumerate(intervals):
            report.writerow([engine,clip,i,f"{ms:.6f}",f"{1000/ms:.3f}",int(ms>50)])
        if engine=="Godot":
            assert len(list(folder.glob("DRESS_*.png")))==count
            inputs+=["-framerate","20","-i",folder/"DRESS_%03d.png"]
        else:
            inputs+=["-i",folder/"DRESS.mp4"]
        filters.append(f"[{j}:v]scale=1728:864,setsar=1,format=yuv420p[v{j}];")
    filters.append("[v0][v1]concat=n=2:v=1:a=0,pad=1728:1032:0:96:color=0x102837")
    for x,y,w,h in [(862,96,4,864),(0,526,1728,4)]:
        filters.append(f",drawbox=x={x}:y={y}:w={w}:h={h}:color=0xb4c3c7:t=fill")
    font=r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'" if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else "font='DejaVu Sans Bold'"
    def title(x,y,txt,size,color="e8f0f3",enable="1"):
        filters.append(f",drawtext={font}:text='{txt}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}:enable='{enable}'")
    title(34,12,engine+"    /    DRESS",30,"91e6d0")
    title(34,54,"4 CHARACTERS     •     3 CAMERAS",20)
    for a,b,name in [(0,35,"Walk"),(36,50,"Transition"),(51,96,"Run"),(97,128,"Turn   /   squat   /   jump")]:
        title("(w-tw)/2",8,name,32,enable=f"between(n,{a},{b})")
    average=1000*len(times)/sum(times)
    title("(w-tw)/2",54,f"BENCHMARK REPLAY    •    {average:.1f} FPS AVG",20,"9bc3cb")
    for i,delta in enumerate(times):
        title("w-tw-34",9,f"{1000/delta:.1f} FPS",34,
              "ffce88" if delta>50 else "91e6d0",f"eq(n,{i})")
        title("w-tw-34",53,f"{delta:.1f} ms     /     FRAME  {i+1:03d}",21,enable=f"eq(n,{i})")
    for i in range(4):
        title(18+864*(i%2),107+432*(i//2),chr(65+i),25,"395561")
    for j in range(6):
        title(f"{144+j*288}-tw/2",979,["FRONT","SIDE","BACK"][j%3],23)
    # Preserve every frame. Use the recorded intervals as VFR display durations.
    def timeline(values,offset):
        if len(values)==1:return str(offset)
        m=len(values)//2
        split=values[m][0]
        left=timeline(values[:m],offset)
        right=timeline(values[m:],offset+sum(t for i,t in values[:m]))
        return f"if(lt(N,{split}),{left},{right})"
    pts=timeline(list(enumerate(round(t*1000) for t in times)),0)
    filters.append(f",settb=1/1000000,setpts='{pts}'[video]")
    script=root/(engine+"-fps.ffscript")
    script.write_text("".join(filters),encoding="utf8")
    subprocess.run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex_threads","2",
        "-filter_complex_script",script,"-map","[video]","-c:v","libx264","-crf","15","-preset","veryfast",
        "-threads","4","-fps_mode","vfr","-enc_time_base","1:1000000","-movflags","+faststart",
        out/(engine+"-FPS.mp4")],check=True)
    print(engine,round(average,2),flush=True)


if __name__=="__main__":
    with (out/"Dress-FPS.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["engine","clip","frame","milliseconds","fps","over_50ms"])
        for engine in engines:render(engine,writer)
