# Stitches — Atelier | Live cloth for raylib, SDL2 and SDL3

Run from the repository or extracted archive root with Python 3.11 or newer. The clients load the four rest meshes and fabric maps in `godot/live`. They run a shared Python solver locally without launching Godot or reading recorded poses. SDL needs a desktop OpenGL compatibility context and a matching shared library. Substitute the installed library paths below.

```powershell
python -m pip install -r tools/requirements-live.txt
python tools/live_gallery.py raylib
python tools/live_gallery.py SDL2 --library C:/SDL2/SDL2.dll
python tools/live_gallery.py SDL3 --library C:/SDL3/SDL3.dll
```

Each window cycles through HOODIE, JACKET, CARGO and DRESS. Use `--outfit JACKET` to isolate a cut. Add `--capture frames/run` for MP4 and geometry dumps with FFmpeg on PATH. Add `--angles` to capture three close views of avatar A instead. Use `python tools/live_gallery.py test --capture frames/test` for headless geometry. In a source checkout, audit it with `blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_blocks.py -- frames/test`.

To drive a different animation, instantiate `live_cloth.Actor(index)` from the tools directory, call `reset(cut)` on a cut change and supply `step(cut, seconds, pose)` at 50 ms intervals. The returned arrays contain body vertices, clothing vertices and load centres. Pose is a NumPy array shaped (13,4,4) of global pose times inverse bind transforms in metres, Y up. Use pelvis, spine, neck, then thigh, knee, ankle, shoulder and elbow for each side in fitting-room order. Keep the corresponding rest rig and proportions.

Contact tests project vertices onto nearby moving body and non-neighbour fabric faces. Narrow folds, edge-only crossings and motion beyond the discrete detection band can escape correction. Button seating has a separate rigid contact constraint. The gallery advances one fixed step at a time. Rendering four actors from three angles can run substantially slower than the 20 fps encoded playback.
