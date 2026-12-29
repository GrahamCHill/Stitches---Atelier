"""Build and exercise both release archives outside the source tree."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import tomllib
import zipfile

repo = Path(__file__).resolve().parent
out = repo / "artifacts"
out.mkdir(exist_ok=True)


def run(*args, marker=None):
    result = subprocess.run(args, cwd=work, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", timeout=180)
    print(result.stdout, flush=True)
    result.check_returncode()
    if "ERROR:" in result.stdout or (marker and marker not in result.stdout):
        raise RuntimeError(f"Failed verification: {args}")


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    blender = os.getenv("BLENDER", "blender")
    godot = os.getenv("GODOT", "godot")
    src = work / "extension"
    shutil.copytree(repo / "stitch", src, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy(repo / "LICENSE", src)
    run(blender, "--command", "extension", "build", "--source-dir", src)
    version = tomllib.loads((src / "blender_manifest.toml").read_text(encoding="utf-8"))["version"]
    addon = work / f"stitch_studio-{version}.zip"
    run(blender, "--command", "extension", "validate", addon)
    shutil.copy(repo / "test41.py", work)
    run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", "test41.py")
    if not (work / "Costume41.blend").is_file():
        raise RuntimeError("Missing wardrobe scene")
    demo = work / f"Stitch-Godot-{version}.zip"
    with zipfile.ZipFile(demo, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((repo / "Live41").iterdir()):
            if f.suffix in {".gd", ".gdshader", ".dat", ".tscn", ".godot", ".md"} and f.is_file():
                z.write(f, f.name)
        z.write(repo / "LICENSE", "LICENSE")
    with zipfile.ZipFile(demo) as z:
        z.extractall(work / "demo")
    base = [godot, "--headless", "--path", work / "demo"]
    run(*base, "--script", "res://test_driver.gd", marker="Skinned test particles")
    run(*base, "--", "--verify", marker="Verified 360 cloth steps")
    shutil.copy2(addon, out / f"Stitch-Blender-{version}.zip")
    shutil.copy2(demo, out)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"version={version}", file=output)
