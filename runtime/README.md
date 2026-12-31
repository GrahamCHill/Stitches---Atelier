# Stitches — Atelier | Interactive cloth

This source kit runs constraints at playback time. Load zip.stc or buttons.stc to try it. Export more meshes through Stitches — Atelier → Game export → Export interactive cloth. For safety use your own trusted files. The renderer samples display a simulation mesh. Blender materials, rendered teeth, pocket trim and button meshes are separate art assets.

## Godot 4

Open project.godot. The sample scene displays a solid unlit mesh. Move the pointer left and right to open and close it. Set source to res://buttons.stc for the button example. Disable demo on the MeshInstance3D to set zip from 0 to 1 or change individual buttons[i]. For headless checks run Godot with --headless --path runtime --script test.gd from the repository root. Include *.stc in the non-resource file export filter. Use cloth.gd with your character by updating pose in local coordinates before the physics tick. Set spheres to an array of Vector4 centers and radii. This GDScript implementation rebuilds the mesh each tick and targets small simulation meshes.

## Native

Optionally assign avatar_rig in Godot to a matching Skeleton3D. Include the companion .skin.json in the export and align the garment in the skeleton's rest space. The script blends per-bone transforms by name. Assign one Node3D to fasteners for the slider, or one per button in channel order. The helper updates their positions. The included test uses a single moving bone. Detailed multi-bone collision and custom hardware rotation remain project-specific.

Use a C++17 compiler. The header stitch.hpp has no external dependencies. Construct a stitch::Cloth and call read(path). On each tick supply local skinned targets in pose, set zip or individual buttons[i] from 0 to 1, update colliders with optional sphere centers and radii, then call advance(deltaSeconds). Read p and indices for the live indexed triangle mesh. Use links to position cosmetic fasteners at the edge pairs. The solver uses a fixed 120 Hz step with damped motion, structural and diagonal constraints, sewing links, closure constraints and soft tracking toward the supplied pose. It does not implement cloth self-collision. Use a stable vertex order when driving from an animated skeleton.

To build with CMake run these commands from runtime with your SDKs in the CMake search path.

    cmake -S . -B build
    cmake --build build --config Release
    ctest --test-dir build -C Release

The compiler can also build check.cpp by itself. Run it from runtime. With the appropriate development SDK installed, build viewer.cpp with raylib or compile with ST_SDL=2 or ST_SDL=3 and link SDL2 or SDL3. Put the selected library on the executable search path. Run the viewer with zip.stc or buttons.stc as the first argument. Move the mouse horizontally to change the closure. A second argument selects headless test mode. The SDL samples render an orthographic wireframe using SDL line drawing. Raylib draws in 3D. These are small diagnostic viewers without a full character renderer.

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

Build stitch_native from native.cpp and place the library in Assets/Plugins for the target architecture. On Windows x64 use the matching Visual C++ runtime. Put the .stc files in Assets/StreamingAssets, add StitchCloth.cs to an object and assign a two-sided material. Set source before Start. Use zip and buttons in the inspector or supply a pose array of the same length as the mesh at runtime. This file-based example needs an accessible desktop path. The Unity editor was unavailable for validation.

## Unreal adapter

Enable ProceduralMeshComponent and add that module to your Build.cs dependencies. Copy StitchUnreal.h and stitch.hpp into your project. Hold FStitchCloth on an actor and call Load with the absolute path of the staged loose file and a procedural mesh component. Call Update(Component, DeltaSeconds, Zip) from Tick. Use Solver.buttons for individual channels. The adapter converts metres to centimetres. Supply a two-sided material. This integration has not been compiled in Unreal.

## Assets and limitations

STC1 is a whitespace-delimited rest mesh. The header contains the vertex, triangle, edge and closure counts. Sections contain xyz and pin weight, triangle indices, edge endpoints and rest length, then closure pairs with channel -1 for a sequential zip or a zero-based button number. Positions use metres in garment space with Blender (X,Y,Z) mapped to (X,Z,-Y). The .skin.json companion contains Blender's garment transform, bone names and weights, corner UVs and control names. The readers use the STC mesh directly. Your game must supply skinned poses, collision primitives and any additional render mesh mapping. Baked GLB and FBX remain available for visual playback without the runtime.

Checked on Windows x64 using Godot 4.4.1 headless, raylib 5.5 CPU mesh bounds, SDL 2.32.8 and SDL 3.2.10 software surfaces. Interactive windows, production characters and other platforms were not tested. All adapter source is distributed under MIT. Engine SDKs are not included.

## License

The game engine integrations are MIT-licensed. Retain the MIT notice from the package. You choose the license for your original generated assets. Third-party content retains its own terms.
