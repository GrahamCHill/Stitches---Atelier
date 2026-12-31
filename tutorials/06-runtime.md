# 06 · Package and test

1. Select the garment in Blender and open **Game export**. Choose **Unity • FBX** or **Unreal Engine • FBX**. Open the new export folder and read **IMPORT.txt** alongside **atelier.json**.
2. Repeat with **Include runtime cloth** enabled. Compare the folders. The extra files need a [runtime adapter](../runtime/README.md). Check scale, skinning and fasteners in the destination before enabling physics.
3. Independently benchmark the supplied dress in the [live demo](../tools/LIVE.md). From the repository root, after setting up the native kernel and Python dependencies, run the following in PowerShell.

```powershell
python tools/live_gallery.py raylib --outfit DRESS --solo --physics-hz 60 --bench --physics-only --timings run60.txt
python tools/live_gallery.py raylib --outfit DRESS --solo --physics-hz 120 --bench --physics-only --timings run120.txt
```

4. Divide 1000 by the reported mean milliseconds to get average solved poses per second. Count frames slower than 16.67 ms or 8.33 ms respectively. A fast mean can hide a slow landing.
5. Repeat with **--stress** to test the squat, turn and jump. Remove **--solo** to time all four characters together. Remove **--physics-only** to include rendering. Keep the timing files separate.

## Reproduce the four-engine measurements

Run from the repository root with the Godot executable on PATH, the native library built and the Python client dependencies installed. Substitute the paths to your local SDL libraries. Close other renderers and let the script finish each run before starting another benchmark.

```powershell
python tools/media/dress_rates.py benchmark --prefix Local --sdl2 C:/libs/SDL2.dll --sdl3 C:/libs/SDL3.dll
```

The command times both motions on one and four actors at 60 and 120 Hz in four engines. It writes individual logs under **frames** and a combined **artifacts/Dress-physics.csv**. Filter by engine, actor count and target. A 1 in **missed_budget** means that update took longer than the requested interval. Average throughput is 1000 divided by the mean time in milliseconds.

This measures the bundled dress scene. Test your own exported asset separately in the receiving engine. [Return to lessons](README.md)
