# SPDX-License-Identifier: GPL-3.0-or-later
"""Run after blender -b -P blender/examples/motion_demo.py -- --buttons."""
from pathlib import Path
import subprocess

root = Path("frames/button-detail")
states = [list(map(float, (root / f"state{i:03}.txt").read_text().split()))
          for i in range(1, 86)]
assert all(len(row) == 6 for row in states)
counts = [sum(v >= 99.99 for v in row) for row in states]
assert counts[0] == counts[-1] == 0 and counts[43] == 6

# Both views sample the same rendered frame. Let the detail camera lead each
# change slightly so that a button stays in view through its full travel.
starts = [i for i in range(1, len(states)) if states[i] != states[i-1]]
mid = counts.index(6)
close = [i for i in starts if i <= mid]
release = [i for i in starts if i > mid]


def glide(indices):
    return f"clip((n-{indices[0]+1})/{indices[-1]-indices[0]-1},0,1)"


pan = f"764*(1-{glide(close)}+{glide(release)})+6"
font = (r"fontfile='C\:/Windows/Fonts/seguisb.ttf'" if Path("C:/Windows/Fonts/seguisb.ttf").exists()
        else "font='DejaVu Sans Bold'")
graph = [
    "[0:v]hqdn3d=2:2:6:6,split[body][panel];",
    "[body]scale=448:560:flags=lanczos[left];",
    f"[panel]crop=448:490:288:'{pan}',scale=512:560:flags=lanczos[right];",
    "[left][right]hstack,pad=960:624:0:0:color=0x10222a",
    ",drawbox=x=446:y=0:w=4:h=560:color=0x10222a:t=fill",
]


def caption(text, x, color="f5f2e9", when="1"):
    graph.append(f",drawtext={font}:text='{text}':fontsize=23:x={x}:y=580:"
                 f"fontcolor=0x{color}:enable='{when}'")


for value in range(7):
    indices = [i for i, c in enumerate(counts) if c == value]
    test = "+".join(f"eq(n,{i})" for i in indices)
    caption(f"{value} of 6 fastened", 25, when=test)
for i in range(6):
    active = [j for j, count in enumerate(counts) if count > i]
    box = f",drawbox=x={224+i*32}:y=588:w=25:h=7:t=fill"
    graph.append(box + ":color=0x405660")
    graph.append(box + f":color=0xedc792:enable='between(n,{active[0]},{active[-1]})'")
caption("Button detail", 475)
for label, start, stop in [
    ("Open", 0, close[0]-1),
    ("Fastening", close[0], close[-1]-1),
    ("Closed", close[-1], release[0]-1),
    ("Releasing", release[0], release[-1]-1),
    ("Open", release[-1], 84),
]:
    caption(label, "w-tw-26", "edc792", f"between(n,{start},{stop})")
graph.append(",scale=800:520:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];"
             "[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle[out]")
script = root / "buttons.ffscript"
script.write_text("".join(graph), encoding="utf8")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25/2",
                "-start_number", "1", "-i", root / "look%03d.png",
                "-filter_complex_script", script, "-map", "[out]", "-loop", "0",
                "docs/media/buttons.gif"], check=True)
