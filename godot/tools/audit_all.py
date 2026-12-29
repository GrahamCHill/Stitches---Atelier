"""Record the current Godot solver run, then replay each outfit in background Blender."""
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
output = root / "godot/frames/live41"
app = root / "godot/live"
trace = subprocess.run(
    [os.getenv("GODOT", "godot"), "--headless", "--path", str(app), "--", "--verify", "--trace"],
    check=True, capture_output=True, text=True, timeout=180,
)
print(trace.stdout, trace.stderr, flush=True)
if "Verified 360 cloth steps" not in trace.stdout or "ERROR:" in trace.stderr:
    raise RuntimeError("Incomplete Godot trace")

jobs = {}
for tag in ("HOODIE", "JACKET", "CARGO", "GOWN"):
    jobs[tag] = subprocess.Popen(
        [os.getenv("BLENDER", "blender"), "-b", "--factory-startup", "--python-exit-code", "1",
         "-P", str(root / "godot/tools/check_motion.py")],
        env=dict(os.environ, CHECK_TAG=tag),
    )
codes = [job.wait() for job in jobs.values()]
combined = {}
for tag in jobs:
    report = json.loads((output / f"intersections{tag}.json").read_text())
    if [r["step"] for r in report[tag]["frames"]] != list(range(360)):
        raise RuntimeError(f"Incomplete check for {tag}")
    combined.update(report)
(output / "intersections.json").write_text(json.dumps(combined, indent=1))
sys.exit(int(any(codes)))
