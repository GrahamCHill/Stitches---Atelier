"""Encode README captures from the repository root using FFmpeg."""
from pathlib import Path
import subprocess

media = Path("docs/media")
gallery = Path("godot/frames/gallery")


def encode(source, dest, *args, filters):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-i", str(source),
                    "-vf", filters, *(['-loop', '0'] if dest.endswith('.gif')
                    else ['-frames:v', '1', '-q:v', '2']), str(media / dest)], check=True)


def animation(width):
    return (f"fps=12,scale={width}:-2:flags=lanczos,split[a][b];"
            "[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")


encode(gallery / "view0_%03d.jpg", "live-cloth.gif", "-framerate", "20", filters=animation(800))
encode(gallery / "view1_015.jpg", "jump.jpg", filters="scale=960:-2")
encode(gallery / "view2_058.jpg", "crouch.jpg", filters="scale=960:-2")
encode("frames/atelier/look%03d.png", "closures.gif", "-framerate", "15",
       "-start_number", "1", filters=animation(800))
