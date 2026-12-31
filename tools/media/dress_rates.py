# SPDX-License-Identifier: GPL-3.0-or-later
"""Check paired geometry dumps and encode every state at 60 fps for inspection."""
import argparse
import csv
import math
import os
import sys
import subprocess
from pathlib import Path

root=Path("frames")
out=Path("artifacts")
engines=["Godot","raylib","SDL2","SDL3"]
cases=[(hz,clip,1+steps*hz//20) for hz in (60,120)
       for clip,steps in (("Run",96),("Stress",31))]


def audit():
    with (out/"Dress-verified.csv").open("w",newline="") as file:
        report=csv.writer(file)
        report.writerow(["engine","hz","motion","actor","frame","body_hits","self_hits","min_mm","trim_hits"])
        for hz,clip,count in cases:
            key=f"Sim{hz}{clip}"
            for engine in ["Godot","raylib"]:
                folder=root/(engine+key)
                text=Path(str(folder)+"QA.log").read_text()
                trim=Path(str(folder)+"Trim.log").read_text()
                assert "Verified block geometry" in text and "Verified trim clearance" in trim
                rows=[line.split() for line in text.splitlines() if line.startswith("QA ")]
                assert len(rows)==4*count
                for i in range(4):
                    assert f"Trim checked {i} DRESS {count}" in trim
                    last=None
                    for f in range(count):
                        row=rows[i*count+f]
                        assert row[1:6]==[str(i),"DRESS",str(f),"0","0"] and float(row[6])>0
                        cloth=f"DRESS_{i}_{f:03}.bin"
                        mesh=(folder/cloth).read_bytes()
                        assert mesh!=last, (folder,cloth)
                        last=mesh
                        targets=[engine]
                        if engine=="raylib":
                            pose=f"body_{i}_{f:03}.pose"
                            skin=(folder/pose).read_bytes()
                            for other in engines[2:]:
                                assert mesh==(root/(other+key)/cloth).read_bytes(), (other,key,cloth)
                                assert skin==(root/(other+key)/pose).read_bytes(), (other,key,pose)
                                targets.append(other)
                        for target in targets:
                            report.writerow([target,hz,clip,i,f,0,0,row[6],0])
                print(folder,count*4,"checked",flush=True)


def benchmark(args):
    """Use a fresh process for each measurement so previous actors cannot leak state."""
    root.mkdir(exist_ok=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1")
    for actors,tag in [(1,"One"),(4,"Four")]:
        for hz in [60,120]:
            for engine in engines:
                for motion in ["Run","Stress"]:
                    name=f"{engine}{args.prefix}{tag}{hz}{motion}"
                    path=(root/(name+".txt")).resolve()
                    if engine=="Godot":
                        cmd=[args.godot,"--audio-driver","Dummy","--log-file",str(path.with_suffix(".log")),
                             "--path","godot/live","--resolution","1728x864","res://blocks.tscn","--","--cut","DRESS"]
                    else:
                        cmd=[sys.executable,"tools/live_gallery.py",engine,"--outfit","DRESS"]
                        library=getattr(args,engine.lower(),None)
                        if library:
                            cmd+=["--library",library]
                    cmd+=["--bench","--physics-only","--physics-hz",str(hz),"--timings",str(path)]
                    if actors==1:
                        cmd.append("--solo")
                    if motion=="Stress":
                        cmd.append("--stress")
                    print(name,flush=True)
                    subprocess.run(cmd,env=env,check=True,timeout=180)


def timings(prefix=""):
    results={}
    with (out/"Dress-physics.csv").open("w",newline="") as file:
        report=csv.writer(file)
        report.writerow(["engine","actors","target_hz","motion","frame","physics_ms","missed_budget"])
        for engine in engines:
            for hz,clip,count in cases:
                for actors,tag in [(1,"One"),(4,"Four")]:
                    times=list(map(float,(root/f"{engine}{prefix}{tag}{hz}{clip}.txt").read_text().split()))
                    assert len(times)==count and min(times)>0
                    for i,t in enumerate(times):
                        report.writerow([engine,actors,hz,clip,i,t,int(t>1000/hz)])
                    results[engine,hz,clip,actors]=1000*count/sum(times)
                    print(engine,actors,hz,clip,round(1000*count/sum(times),1),
                          'p95 ms',round(sorted(times)[math.ceil(count*.95)-1],2))
    return results


def render(engine,rates):
    inputs=[]
    filters=[]
    font=r"fontfile='C\:/Windows/Fonts/segoeuib.ttf'" if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else "font='DejaVu Sans Bold'"
    for j,(hz,clip,count) in enumerate(cases):
        folder=root/f"{engine}Sim{hz}{clip}"
        if engine=="Godot":
            assert len(list(folder.glob("DRESS_*.png")))==count
            inputs+=["-framerate","60","-i",folder/"DRESS_%03d.png"]
        else:
            inputs+=["-i",folder/"DRESS.mp4"]
        filters.append(f"[{j}:v]scale=1600:800,setsar=1,format=yuv420p,settb=1/60000,setpts=N*1000,pad=1600:952:0:96:color=0x102837")
        def title(x,y,text,size,color="ffffff"):
            filters.append(f",drawtext={font}:text='{text}':fontsize={size}:fontcolor=0x{color}:x={x}:y={y}")
        motion="WALK  /  RUN" if clip=="Run" else "TURN  /  CROUCH  /  JUMP"
        title(27,15,f"{engine}    /    {hz} Hz    /    {motion}",27)
        title(27,58,("REAL TIME" if hz==60 else "HALF SPEED")+"    •    EVERY SOLVED POSE",18,"a1c8cf")
        title("w-tw-27",14,f"{rates[engine,hz,clip,4]:.1f}  physics FPS   /   4 actors",30,"94e6cf")
        title("w-tw-27",58,f"Solo   {rates[engine,hz,clip,1]:.1f} FPS      •      Mean throughput without drawing",18)
        for i in range(4):
            title(14+800*(i%2),110+400*(i//2),chr(65+i),21,"395561")
        for i in range(6):
            title(f"{133+i*267}-tw/2",914,["FRONT","SIDE","BACK"][i%3],20)
        filters.append(f"[v{j}];")
    filters.append("[v0][v1][v2][v3]concat=n=4:v=1:a=0[video]")
    script=root/(engine+"-rates.ffscript")
    script.write_text("".join(filters),encoding="utf8")
    video=out/(engine+"-cloth.mp4")
    subprocess.run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex_threads","2",
        "-filter_complex_script",script,"-map","[video]","-c:v","libx264","-crf","16","-preset","veryfast",
        "-threads","5","-r","60","-movflags","+faststart",video],check=True)
    info=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
        "stream=nb_frames","-of","csv=p=0",video])
    assert int(info)==sum(count for _,_,count in cases),info


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["audit","timings","render","benchmark"])
    parser.add_argument("--godot",default=os.environ.get("GODOT","godot"))
    parser.add_argument("--sdl2",help="SDL2 library path")
    parser.add_argument("--sdl3",help="SDL3 library path")
    parser.add_argument("--prefix",default="",help="Separate a new timing pass from earlier files")
    args=parser.parse_args()
    mode=args.mode
    out.mkdir(exist_ok=True)
    if mode=="audit":
        audit()
    else:
        if mode=="benchmark":
            benchmark(args)
        rates=timings(args.prefix)
        if mode=="render":
            for engine in engines:
                render(engine,rates)
