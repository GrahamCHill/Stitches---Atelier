"""Encode three simultaneous angles after Godot -- --capture --gallery --all-views."""
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[2]
gallery = root / "godot/frames/gallery"
out = root / "artifacts/motion"
out.mkdir(parents=True, exist_ok=True)
inputs = []
for i, name in enumerate(("front", "side", "back")):
    filenames = [gallery / f"view{i}_{frame:03}.jpg" for frame in range(120)]
    if not all(f.is_file() for f in filenames):
        raise FileNotFoundError(f"Missing {name} frames")
    source = ["-framerate", "20", "-i", str(gallery / f"view{i}_%03d.jpg")]
    inputs.extend(source)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *source,
                    "-frames:v", "120", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "16", "-movflags", "+faststart", str(out / f"{name}.mp4")], check=True)

# Preserve the whole viewport so the jump and the floor markers stay visible.
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs,
                "-filter_complex", "[0:v][1:v][2:v]vstack=inputs=3,fps=12,scale=560:-2:flags=lanczos,"
                "split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                "-loop", "0", str(out / "three-views.gif")], check=True)

# Two additional views of the same landing for the project gallery.
for view, label in enumerate(("front", "side", "back")):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i",
                    str(gallery / f"view{view}_022.jpg"), "-vf", "scale=960:-2", "-q:v", "2",
                    str(root / f"docs/media/landing-{label}.jpg")], check=True)
