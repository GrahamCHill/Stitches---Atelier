# Stitches — Atelier | Live cloth for raylib, SDL2 and SDL3

For the [C11 library and Rust caller](../runtime/README.md#native) or C++17 examples that load individual STC garments, see [raylib and SDL](../runtime/README.md#filled-garment-examples).

Run from the repository or extracted archive root with Python 3.11 or newer. The clients load the four rest meshes and fabric maps in `godot/live`. They run a shared Python solver locally without launching Godot or reading recorded poses. SDL needs a desktop OpenGL compatibility context and a matching shared library. Substitute the installed library paths below.

```powershell
python -m pip install -r tools/requirements-live.txt
python tools/live_gallery.py raylib
python tools/live_gallery.py SDL2 --library C:/SDL2/SDL2.dll
python tools/live_gallery.py SDL3 --library C:/SDL3/SDL3.dll
```

Each window cycles through HOODIE, JACKET, CARGO and DRESS. Use `--outfit JACKET` to isolate a cut. Add `--capture frames/run` for MP4 and geometry dumps with FFmpeg on PATH. Add `--angles` to capture three close views of avatar A instead. Use `python tools/live_gallery.py test --capture frames/test` for headless geometry. In a source checkout, audit it with `blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_blocks.py -- frames/test`.

To drive a different animation, instantiate `live_cloth.Actor(index)` from the tools directory, call `reset(cut)` on a cut change and supply `step(cut, seconds, pose)` at 50 ms intervals. The returned arrays contain body vertices, clothing vertices and load centres. Pose is a NumPy array shaped (13,4,4) of global pose times inverse bind transforms in metres, Y up. Use pelvis, spine, neck, then thigh, knee, ankle, shoulder and elbow for each side in fitting-room order. Keep the corresponding rest rig and proportions.

The fitted bodice and waist support a freely simulated skirt in the DRESS example. The kernel integrates gravity and wind at 160 Hz. Contact uses interpolated character triangles, two-sided non-neighbour cloth constraints and swept edges. Free vertices retain positions and velocities between frames. After a teleport use `actor.reset(3)` to initialize the skirt at the new location. Run `python tools/test_drape.py` with the current kernel to exercise gravity, moving surfaces, self-contact and independence from pose targets. The slower discrete fallback has fewer constraints and can clip during fast movements.

The shared C++ kernel accelerates skinning, distance constraints, vertex-face continuous collision detection, button seating and three-view shading. It sweeps against moving body and non-neighbour cloth faces. It also sweeps cloth edges against moving body edges and disjoint cloth edges. Grazing contacts, degenerate geometry or initial overlaps can escape the finite solver iterations. The trim follows the underlying garment triangles. To run the timing test without encoding or sleeping, add `--bench`. For a single actor, add `--solo`.

### Display and physics benchmarks

The Windows x64 kernel tries the system OpenCL GPU for swept edge candidate selection. A separating axis must hold at both ends of the substep. The CPU checks remaining pairs in their original order. If OpenCL is unavailable, a queue fails or the candidate list overflows, the full CPU search runs instead. Set `ATELIER_CPU_ONLY=1` before launch to force CPU operation. First use may compile the OpenCL program.

For a timed run with one newly solved mesh per rendered frame, append `--outfit DRESS --bench --timings frames/raylibRealRun.txt` to the raylib command. Repeat with `--stress` and a different output path. For independent presentation, add `--render-fps 0`, `--render-fps 60` or `--render-fps 120`. Zero removes the display cap. All three modes retain 20 simulation updates per second and eight physics substeps per update. Each output line contains the zero-based pose number and the presentation interval in milliseconds. Repeated numbers are redraws of the current solution. Create the output directory before starting. Use the same flags with SDL2 or SDL3.

### High-rate dress simulation

Use `--outfit DRESS --physics-hz 60` or `--outfit DRESS --physics-hz 120` with raylib, SDL2 or SDL3. Each tick skins the current pose and solves a fresh surface. The 20 Hz default takes eight internal steps, 60 Hz takes three and 120 Hz takes two. Drag scales with elapsed time and each step keeps nine constraint passes and the same contact tests in the native library. These settings target the dress in the Python live gallery. Other cuts use the original clock.

For solver timings append `--bench --physics-only --timings run.txt`. Add `--solo` for body A and `--stress` for the turn, squat and jump. The measurements include posing, skinning, belt fitting, worker synchronization and cloth. They exclude drawing, trim mesh expansion, encoding and sleep. Without `--physics-only` timings include rendering. Do not combine either high rate with `--render-fps`.

To record for verification replace the timing flags with `--capture frames/raylibSim60Run`. Choose a separate directory per rate and motion. Run both Blender checkers with matching flags.

```sh
blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_blocks.py -- frames/raylibSim60Run DRESS --physics-hz 60
blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_trim.py -- frames/raylibSim60Run --cut DRESS --physics-hz 60
```

Add `--challenge` to both checkers for stress captures. Use 289 and 94 poses per actor for 60 Hz, 577 and 187 for 120 Hz, counting the starting pose. The target rate is an integration setting. Check measured throughput and the slowest intervals before choosing a budget.

### Building the kernel

The Windows x64 archive contains atelier.dll. Rebuild with `python tools/build_kernel.py` using Godot 4.5.1 to generate the extension header and the Visual Studio x64 C++ tools or a Linux x86-64 C++17 compiler. The same library works in both projects. Without the library the Python client runs a slower discrete contact fallback. Regenerate trim with `python tools/game_trim.py` after changing any rest geometry.

## Stress motion

Use `--stress` for 32 poses that combine an 83° turn in each direction, a 96° knee bend, a jump and raised arms. For example, use `python tools/live_gallery.py raylib --stress --capture frames/raylibStress`. Pass the output folder followed by `--challenge` to both `godot/tools/check_blocks.py` and `godot/tools/check_trim.py` in Blender. The first script checks the moving cloth and cargo loads. The second checks attached trim against the body and the full belt against the dress.

## License

The game engine integrations are MIT-licensed. Retain the MIT notice from the package. You choose the license for your original generated assets. Third-party content retains its own terms.
