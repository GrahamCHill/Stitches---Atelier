"""Build and exercise both release archives outside the source tree."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from build_workspace import build_workspace

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("target", nargs="?", choices=("all", "blender", "godot", "native"), default="all")
target = parser.parse_args().target
repo = Path(__file__).resolve().parent
out = repo / "artifacts"
out.mkdir(exist_ok=True)


def include_kernel(archive, prefix):
    archive.write(repo / "build_workspace.py", "tools/build_workspace.py")
    for name in ("atelier.cpp", "bridge.h", "edge_contact.h", "edge_gpu.h", "drape.h", "deform.h", "build_kernel.py"):
        archive.write(repo / "tools" / name, "tools/" + name)
    for name in ("atelier.dll", "atelier.so"):
        binary = repo / "godot/live" / name
        if binary.exists():
            archive.write(binary, prefix + name)


def run(*args, marker=None, timeout=180):
    result = subprocess.run(args, cwd=work, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace", timeout=timeout)
    print(result.stdout, flush=True)
    result.check_returncode()
    if "ERROR:" in result.stdout or (marker and marker not in result.stdout):
        raise RuntimeError(f"Failed verification: {args}")


with build_workspace() as tmp:
    work = Path(tmp)
    blender = os.getenv("BLENDER", "blender")
    godot = os.getenv("GODOT", "godot")
    manifest = repo / "blender/stitch/blender_manifest.toml"
    version = tomllib.loads(manifest.read_text(encoding="utf-8"))["version"]
    if target in ("all", "blender"):
        src = work / "extension"
        shutil.copytree(repo / "blender/stitch", src, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "pattern_preview.dll", "pattern_preview.so"))
        run(sys.executable, repo / "blender/build_preview.py", src)
        shutil.copy(repo / "LICENSE", src)
        run(blender, "--command", "extension", "build", "--source-dir", src)
        addon = work / f"stitch_studio-{version}.zip"
        run(blender, "--command", "extension", "validate", addon)
        shutil.copy(repo / "blender/tests/test41.py", work)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", "test41.py")
        if not (work / "Costume41.blend").is_file():
            raise RuntimeError("Missing wardrobe scene")
        with zipfile.ZipFile(addon) as package:
            package.extractall(work / "blender/stitch")
        tests = work / "blender/tests"
        tests.mkdir()
        exchange = shutil.copy(repo / "blender/tests/test_exchange.py", tests)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", exchange,
            marker="Rigid attachments and garment exchange passed")
        studio = shutil.copy(repo / "blender/tests/test_studio.py", tests)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", studio,
            marker="Live pattern solver passed")
        board = shutil.copy(repo / "blender/tests/test_board.py", tests)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", board,
            marker="Pattern board passed")
        seating = shutil.copy(repo / "blender/tests/test_button_seating.py", tests)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", seating,
            marker="Button seating and edge registration passed")
        for name, marker in [("test_regions.py", "Partial cloth passed"),
                             ("test_panels.py", "All preset pieces passed"),
                             ("test_live_cut.py", "Live cuts passed"),
                             ("test_wraps.py", "Scarves, ribbons and pins passed")]:
            script = shutil.copy(repo / "blender/tests" / name, tests)
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", script,
                marker=marker)
        examples = work / "blender/examples"
        examples.mkdir()
        shutil.copytree(repo / "blender/assets", work / "blender/assets")
        shutil.copy(repo / "blender/examples/stride.py", examples)
        measured = shutil.copy(repo / "blender/tests/test_measured_hood.py", tests)
        run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", measured,
            marker="Measured hood edit passed")
        for name, passed in [("footwear_motion.py", "Generated lower-body rig passed"),
                             ("motion_demo.py", "Checked 85 closure frames")]:
            script = shutil.copy(repo / "blender/examples" / name, examples)
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", script,
                "--", "--check", marker=passed)
    if target in ("all", "godot"):
        demo = work / f"Stitches-Atelier-Godot-{version}.zip"
        with zipfile.ZipFile(demo, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted((repo / "godot/live").iterdir()):
                if f.suffix in {".gd", ".gdshader", ".dat", ".tscn", ".godot", ".md"} and f.is_file():
                    z.write(f, f.name)
            z.write(repo / "LICENSE-MIT", "LICENSE")
            z.write(repo / "godot/live/atelier.gdextension", "atelier.gdextension")
            include_kernel(z, "")
        with zipfile.ZipFile(demo) as z:
            assert z.read("LICENSE") == (repo / "LICENSE-MIT").read_bytes()
            z.extractall(work / "demo")
        base = [godot, "--headless", "--path", work / "demo"]
        run(*base, "res://blocks.tscn", "--", "--blocks-test", work / "samples", marker="Checked DRESS", timeout=600)
        run(*base, "res://blocks.tscn", "--", "--blocks-test", work / "bound", "--challenge",
            marker="Checked DRESS", timeout=600)
        run(*base, "res://blocks.tscn", "--", "--blocks-test", work / "stress", "--stress",
            marker="Checked DRESS", timeout=600)
        if len(list((work / "stress").glob("*.bin"))) != 512:
            raise RuntimeError("Incomplete stress motion")
        if len(list((work / "bound").glob("*.bin"))) != 512:
            raise RuntimeError("Incomplete Skeleton3D input test")
        if len(list((work / "samples").glob("*.bin"))) != 1552:
            raise RuntimeError("Incomplete garment matrix")
        run(*base, "--script", "res://test_contact.gd", marker="Swept contact passed including edge-only crossing" if os.name=="nt" else "Forced contact tests passed")
        run(*base, "--script", "res://test_driver.gd", marker="Skinned test particles")
        run(*base, "--", "--verify", marker="Verified 360 cloth steps")
        run(*base, "--", "--verify-shoes", "--trace", marker="Verified 840 footwear frames")
        run(*base, "--", "--stride", "--verify", marker="Verified 140 live outfit poses")
        if target == "all":
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", repo / "godot/tools/check_blocks.py", "--", work / "samples",
                marker="Verified block geometry", timeout=900)
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", repo / "godot/tools/check_trim.py", "--", work / "samples",
                marker="Verified trim clearance", timeout=900)
            for script, passed in (("check_blocks.py", "Verified block geometry"),
                                   ("check_trim.py", "Verified trim clearance")):
                run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                    "-P", repo / "godot/tools" / script, "--", work / "stress", "--challenge",
                    marker=passed, timeout=900)
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", repo / "godot/tools/check_blocks.py", "--", work / "bound", "--challenge",
                marker="Verified block geometry", timeout=900)
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", repo / "godot/tools/check_stride.py", "--", "--package", "--body",
                marker="Verified 140 outfit poses without crossings")
            run(blender, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", repo / "godot/tools/check_shoes.py", "--", "--trace", "--package",
                marker="840 shoe frames {}")
    if target in ("all", "blender"):
        shutil.copy2(addon, out / f"Stitches-Atelier-Blender-{version}.zip")
    if target in ("all", "godot"):
        shutil.copy2(demo, out)
    if target in ("all", "native"):
        native = work / f"Stitches-Atelier-Native-{version}.zip"
        with zipfile.ZipFile(native, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(repo / "LICENSE-MIT", "LICENSE")
            include_kernel(z, "godot/live/")
            z.write(repo / "tools/LIVE.md", "README.md")
            for folder in (repo / "runtime", repo / "runtime/examples"):
                for src in sorted(folder.iterdir()):
                    if src.is_file() and (src.suffix in {".c", ".rs", ".cpp", ".hpp", ".stc", ".gd", ".tscn", ".godot", ".cs", ".h"} or
                                          src.name in {"CMakeLists.txt", "README.md", "buttons.skin.json", "zip.skin.json"}):
                        z.write(src, src.relative_to(repo))
            for name in ("live_gallery.py", "native_gallery.py", "live_cloth.py", "test_drape.py",
                         "kernel.py", "bound_trim.py", "game_trim.py", "cloth_contacts.py", "requirements-live.txt"):
                src = repo / "tools" / name
                if src.suffix == ".py":
                    compile(src.read_bytes(), name, "exec")
                z.write(src, src.relative_to(repo))
            for name in ("trim0", "trim1", "trim2", "trim3", "block0", "block1", "block2", "block3", "HOODIE_block",
                         "JACKET_block", "CARGO_block", "DRESS_block"):
                src = repo / "godot/live" / (name + ".dat")
                z.write(src, src.relative_to(repo))
        with zipfile.ZipFile(native) as package:
            assert package.read("LICENSE") == (repo / "LICENSE-MIT").read_bytes()
        shutil.copy2(native, out)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"version={version}", file=output)
