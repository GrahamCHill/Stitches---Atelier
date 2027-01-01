# SPDX-License-Identifier: GPL-3.0-or-later
"""Run with blender -b --factory-startup -P blender/examples/benchmark_studio.py."""
import inspect
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stitch.draft_solver import build, Cloth


def measure(operation):
    samples=[]
    for iteration in range(14):
        start=perf_counter()
        operation(iteration)
        if iteration>=2:
            samples.append((perf_counter()-start)*1000)
    return median(samples)


pieces=[dict(points=[[-.18,-.23],[.18,-.23],[.18,.23],[-.18,.23]],
             handles={},depth=.13,angle=0,warp=.95,weft=.7,lines=[],offset=[i*.5,0])
        for i in range(6)]
data=dict(pieces=pieces,seams=[[[0,1],[1,3],True]])
options={'cache':{}} if 'cache' in inspect.signature(build).parameters else {}


def edit(i):
    pieces[0]['points'][0][0]=-.18+i*.0001
    Cloth(build(data,.023,**options),None,(0,0,0))


print(f"One panel edit and solver setup: {measure(edit):.2f} ms median")
geom=build(data,.023)
sim=Cloth(geom,None,(0,0,0))
print(f"{len(geom[0])} vertices, self-contact on, no avatar")
print(f"Cloth step: {measure(lambda _:sim.advance()):.2f} ms median")
