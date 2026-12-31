# Stitches — Atelier | Interactive cloth

This source kit runs constraints at playback time. Load zip.stc or buttons.stc to try it. Export more meshes through Stitches — Atelier → Game export → Export interactive cloth. For safety use your own trusted files. The renderer samples display a simulation mesh. Blender materials, rendered teeth, pocket trim and button meshes are separate art assets.

## Godot 4

Open project.godot. The sample scene displays a solid unlit mesh. Move the pointer left and right to open and close it. Set source to res://buttons.stc for the button example. Disable demo on the MeshInstance3D to set zip from 0 to 1 or change individual buttons[i]. For headless checks run Godot with --headless --path runtime --script test.gd from the repository root. Include *.stc in the non-resource file export filter. Use cloth.gd with your character by updating pose in local coordinates before the physics tick. Set spheres to an array of Vector4 centers and radii. This GDScript implementation rebuilds the mesh each tick and targets small simulation meshes.

## Native

Optionally assign avatar_rig in Godot to a matching Skeleton3D. Include the companion .skin.json in the export and align the garment in the skeleton's rest space. The script blends per-bone transforms by name. Assign one Node3D to fasteners for the slider, or one per button in channel order. The helper updates their positions. The included test uses a single moving bone. Detailed multi-bone collision and custom hardware rotation remain project-specific.

The interactive STC solver is C11. The SDL2, SDL3 and raylib examples use the same library through the [C++17 adapter](stitch.hpp). The renderer SDKs are optional. To build only the C library and its test from this directory, run

```sh
cmake -S . -B build-c -DSTITCH_CPP=OFF
cmake --build build-c --config Release
ctest --test-dir build-c -C Release --output-on-failure
```

Include [stitch.h](stitch.h) and link **stitch_native**, or compile [stitch.c](stitch.c) directly with your project. Link libm where required. Use one owned handle per garment. Inputs and positions use local metres with Y up. Keep pointer access and stepping on the same thread for each handle.

```c
#include "stitch.h"
#include <stddef.h>

int main(void) {
    st_cloth *cloth = st_open("buttons.stc");
    if (!cloth) return 1;
    for (int frame = 0; frame < 120; ++frame) {
        for (int i = 0; i < st_link_count(cloth); ++i)
            st_buttons(cloth)[i] = frame >= 60;
        if (!st_step(cloth, 1.f/60, frame/119.f, NULL, NULL, 0)) break;
        /* Read st_positions(cloth) and st_triangles(cloth) before the next step. */
    }
    st_free(cloth);
}
```

Write skinned targets to **st_pose** before stepping. Pass an optional acceleration and sphere array. The library advances at 120 Hz and caps accumulated input at 67 ms per call. The basic solver covers tracking, structural edges, sewing, buttons, zips and spheres. Full triangle contact and self-collision are separate kernel calls.

### Rust

The [Rust example](examples/cloth.rs) owns the C handle, borrows vertex slices and releases the handle on drop. With MSVC from the runtime directory use

```powershell
rustc --edition=2021 examples/cloth.rs -L build-c/Release -o build-c/Release/cloth.exe
./build-c/Release/cloth.exe buttons.stc
```

On Linux use `rustc --edition=2021 examples/cloth.rs -L build-c -o build-c/cloth` and `LD_LIBRARY_PATH=build-c ./build-c/cloth zip.stc`. The sample requires Rust 1.82 or newer. Keep the shared library available at runtime.

### C++ and Godot

Construct **stitch::Cloth**, call **read(path)**, set **pose**, **zip**, **buttons** and **colliders**, then call **advance(dt)**. Read **p** and **indices** for drawing. The adapter owns the C handle and must link to **stitch_native**.

For the advanced triangle solver, add `-DSTITCH_KERNEL=ON` to the default CMake configuration. Link **atelier** and use [atelier_kernel.h](atelier_kernel.h) to call the same C++ contact, drape and attachment routines used by the Godot GDExtension. This standalone target omits engine bindings. Build the Godot extension with **tools/build_kernel.py**. The Godot live scene and its C++ bridge remain separate from the lightweight STC playback loop.

To build with CMake run these commands from runtime with your SDKs in the CMake search path.

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release

With the appropriate development SDK installed, build viewer.cpp with raylib or compile with ST_SDL=2 or ST_SDL=3 and link SDL2 or SDL3. Put the selected library on the executable search path. Run the viewer with zip.stc or buttons.stc as the first argument. Move the mouse horizontally to change the closure. A second argument selects headless test mode. The SDL samples render an orthographic wireframe using SDL line drawing. Raylib draws in 3D. These are small diagnostic viewers without a full character renderer.

## Filled garment examples

[raylib](examples/raylib.cpp) uses a 3D camera and double-sided triangles. [SDL2 and SDL3](examples/sdl.cpp) project the indexed mesh into the window, sort triangles by depth and use SDL_RenderGeometry. This is a simple painter's algorithm. Intersecting faces need a depth-buffered renderer for correct visibility.

Use the CMake instructions above with the raylib, SDL2 (2.0.18+) or SDL3 development package and its CMake config on the search path. Only targets for detected SDKs are generated. Run from this directory, adjusting the executable path for multi-configuration builds.

```sh
./build/outfit_raylib zip.stc
./build/outfit_SDL2 buttons.stc
./build/outfit_SDL3 zip.stc --static
```

Pass `--frames 65` for a finite hidden-window test. The [shared update loop](examples/outfit.hpp) sets pose targets, a sphere collider and closure channels before the 120 Hz solver advances. Replace the sample lift with your character transforms. The static switch draws the STC rest surface. For visual-only exports use your engine's regular mesh loader.

### Rigid pins

Assign matching Node3D objects to **Rigid Targets** on the Godot STC sample. Names must exactly match the Blender objects. Exported `rigid_blender_local` rows contain a target name and a list of `[vertex_index, x, y, z]` in the target object's Blender-local coordinates. For a Y-up C++ renderer, convert each offset to `{x,z,-y}`, then transform by inverse garment world × target world and write the resulting position to `cloth.pose[index]` before advancing. For exact pin priority over a conflicting closure or collider, set `cloth.p[index]` to that position again after the step. The C++ samples leave JSON loading and target lookup to your scene code.

## Unity desktop adapter

Build stitch_native from stitch.c and place the library in Assets/Plugins for the target architecture. On Windows x64 use the matching Visual C++ runtime. Put the .stc files in Assets/StreamingAssets, add StitchCloth.cs to an object and assign a two-sided material. Set source before Start. Use zip and buttons in the inspector or supply a pose array of the same length as the mesh at runtime. This file-based example needs an accessible desktop path. The Unity editor was unavailable for validation.

## Unreal adapter

Enable ProceduralMeshComponent and add that module to your Build.cs dependencies. Copy StitchUnreal.h, stitch.h and stitch.hpp into your project and link stitch_native. Hold FStitchCloth on an actor and call Load with the absolute path of the staged loose file and a procedural mesh component. Call Update(Component, DeltaSeconds, Zip) from Tick. Use Solver.buttons for individual channels. The adapter converts metres to centimetres. Supply a two-sided material. This integration has not been compiled in Unreal.

## Assets and limitations

STC1 is a whitespace-delimited rest mesh. The header contains the vertex, triangle, edge and closure counts. Sections contain xyz and pin weight, triangle indices, edge endpoints and rest length, then closure pairs with channel -1 for a sequential zip or a zero-based button number. Positions use metres in garment space with Blender (X,Y,Z) mapped to (X,Z,-Y). The .skin.json companion contains Blender's garment transform, bone names and weights, corner UVs and control names. The readers use the STC mesh directly. Your game must supply skinned poses, collision primitives and any additional render mesh mapping. Baked GLB and FBX remain available for visual playback without the runtime.

The C11 and C++ tests ran on Windows x64. The Rust example ran 120 frames per STC file. The raylib 5.5, SDL 2.32.8 and SDL 3.2.10 examples ran 60 hidden-window frames per file. These checks cover the two sample assets. All adapter source is distributed under MIT. Engine SDKs are not included.

## License

The game engine integrations are MIT-licensed. Retain the MIT notice from the package. You choose the license for your original generated assets. Third-party content retains its own terms.
