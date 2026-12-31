# Stitches — Atelier | Live cloth • Godot 4.5.1

Open project.godot and run F5. Press 1, 2 or 3 for front, side or back. Space pauses. F toggles a crosswind. Camera controls also work while paused. Include *.dat in non-resource export filters for packaged games.

Press **Tab** to switch to the footwear studio. **1–6** select court trainers, lace-up boots, loafers, strap sandals, slides or ribbed socks. **Space** pauses. Both runners appear from the front, side and back. Start directly with `godot --path godot/live -- --shoes`.

The four original outfit DAT files contain rest vertices, normals, triangle indices, materials, particle connections and garment attachment weights. No animation clips, cached cloth frames or morph targets are loaded. The demo drives a shared analytic character pose on the GPU and the solver targets on the CPU. Gravity, inertia, wind, distance constraints and pose tethers drive the cloth at 60 Hz. Each detail vertex interpolates four simulation offsets from its garment. Rigid hardware does not have independent dynamics.

## Four-body fitting room

The Windows x64 archive includes a Godot 4.5 GDExtension. To rebuild on Windows or Linux x86-64, run `python tools/build_kernel.py` from the archive or source root with Godot 4.5.1 on PATH or set GODOT. Use the standard precision build and Visual Studio x64 C++ tools or a C++17 compiler. Include the appropriate shared library when exporting a game. The GDScript fallback uses discrete projection only. Use `godot --path godot/live --resolution 1600x800 res://blocks.tscn -- --bench` in the source checkout for timed four-avatar runs.

Press **B** in the main scene. Select **1** hoodie, **2** jacket, **3** cargo trousers or **4** dress. **Space** pauses playback. **Esc** returns. The three views share the same mesh. Each row contains two builds, with the front, side and back shown together for each build.

The four block files each hold one rest avatar, joint centres and four fitted rest garments. The scene reads a Skeleton3D pose every step. A spring and edge solver adds gravity and inertial displacement to skinned targets. The dress uses a fitted bodice and waist. Below that seam the shared kernel integrates world-space skirt positions under gravity and wind with eight substeps per 50 ms frame. It constrains rest lengths and bending, projects against the interpolated body surface, checks non-adjacent cloth contacts and sweeps moving edges within each substep. No thigh rotation, target offset or animation clip controls the free fabric. Reset after teleporting a character. Each pocket has its own load spring. The preview generates walk and run rotations in code. The jacket uses an overlapping button front. Press **Z X C V B N** to toggle its six fasteners from hem to collar, or call `set_button(avatar_index, button_index, fastened)` with zero-based indices. The pocket openings use their fitted widths. The separate legacy stride scene still uses sampled targets.

### Drive a fitted outfit from your own animation

Instance `blocks.tscn` and bind an avatar after the scene is ready. Play any AnimationPlayer or AnimationTree clip on the source skeleton. The first argument selects a mannequin from 0 to 3. Select the garment with `cut` from 0 (hoodie) through 3 (dress).

```gdscript
func _ready():
    var room = $Blocks
    room.cut = 3
    var source: Skeleton3D = $Character/Skeleton3D
    if not room.bind_animation(0, source, {"pelvis": "Hips", "neck": "Neck"}):
        push_error("Check the skeleton name mapping")
        return
    $Character/AnimationPlayer.play("Walk")
```

Map any other differing names too. The expected names are pelvis, spine-2, neck and, for each prefix l- and r-, upper-leg, knee, ankle, shoulder and elbow. Use matching proportions and A-pose in metres, Y up, facing +Z. The scene samples skeleton-local joint transforms and retains its own three camera views. Apply node-level locomotion to the parent in a game. Name mapping alone cannot retarget a different rest pose or fit another mesh. The solver constrains motion around skinned targets. The accelerated fitting room sweeps vertices against moving avatar triangles and non-neighbour cloth triangles between successive poses. It also projects near contacts and seats the jacket buttons separately. The accelerated path also sweeps cloth edges against moving body edges and disjoint cloth edges. Conservative advancement finds contact along linearly moving segments. Degenerate edges, simultaneous contacts or severe initial penetration can still clip. The closed belt, keepers, brass hardware and piping follow triangle anchors after the simulation. These render details have no independent dynamics. Run `godot --headless --path godot/live --script res://test_contact.gd` from the repository root to force both contact types. Verify new animations for clipping, especially deep bends and crossed limbs.

The gallery advances at a nominal 50 ms step. Interactive speed depends on hardware. Include all *.dat files in exports. The separate headless test binds a second Skeleton3D per avatar and drives turns, knee bends and jumps without using the preview gait. Run `python build.py all` from the repository to audit both motion sets with Blender.

In cargo mode, **L** and **R** remove or replace independent 200 g and 750 g test weights. Each pouch uses thigh acceleration projected along its height, gravity and a damped spring to stretch the outer panel. The backing stays sewn to the thigh. Load is a gameplay parameter independent of prop volume. The item is constrained inside the cavity, with no free rigid-body tumbling or automatic pickup.

For a custom prop, create a pouch from pouch.gd. Call `insert(prop, mass_kg, bounding_radius)` with a centered Node3D in garment space. Mass must be positive and at most 1 kg. The radius limit is 7 mm at 1.81 m stature. Scale the visual by the character height divided by 1.81. Call `solve(points, start, scale, 0.05)` once per fixed tick on fresh, unloaded vertices in metres. The start index addresses two consecutive 13 by 13 grids, outer then inner, bottom row first. Call `take()` to retrieve the same node and manage its visibility or reparenting in your scene.

## Fit and appearance

The demo uses fitted rest meshes. The Blender data generator measures the distance to the posed body, smooths the adjustment across neighbouring vertices and reduces it around body contacts. The skirt flare and upper hood keep their volume. Set `STITCH_FIT=0` when running `godot/tools/prepare41.py` on the original Game40 scene to retain the original ease. Values between 0 and 1 blend the two fits.

Edit `SWATCHES` in `stage.gd` for garment colours. The sample uses separate fabric, ribbing and metal finishes. The studio floor is a visual effect and does not participate in collisions.

## Connect an animated Skeleton3D

For a small skinned garment with four weights per vertex, call this after the character enters the tree. Supply your own existing skinned mesh with an indexed triangle surface, normals, no morphs, no material overrides, and unused CUSTOM0 and CUSTOM1. The garment must be in the same metre-scale rest coordinate system as the skeleton. Use one driver per garment. The helper uses a solid tint shader on a new mesh resource and supports up to 8192 unique positions. Use smaller proxies for performance.

    var driver = preload("res://skeleton_driver.gd").new()
    add_child(driver)
    var pins = PackedFloat32Array()
    pins.resize(garment.mesh.surface_get_array_len(0))
    for i in shoulder_indices:
        pins[i] = 1.0
    if not driver.attach_surface(skeleton, garment, pins, Color.STEEL_BLUE):
        push_error("Incompatible garment layout")

The driver reads bone poses and root motion every physics tick, independently of the animation source. Pins are strong tethers. Higher values reduce free motion. For a separately weighted proxy use bind with four bone indices and normalized influences per particle. The demo uses its own precomputed attachment channels. Custom accessories must be assigned the matching particle indices and weights on CUSTOM0 and CUSTOM1.

## Dynamic clearance

The sample limits each vertex's travel using local body clearance. A weight of zero at the shoulder support follows the pose exactly. Other points keep their simulated displacement up to a local limit. The sum of the four sample weights encodes the fraction of a 50 mm maximum. The shader normalizes them before limiting displacement. This convention applies only to the supplied demo meshes. The skinned character driver retains ordinary weights.

The hoodie pocket uses four common support particles. The cargo pockets and their backing fabric share a support patch on each leg. These bindings and the edge corrections are generated in `godot/tools/prepare41.py` in the source repository. Keep the updated DAT files and shader together.

## Test scope

From the source repository, run `python godot/tools/audit_all.py` with Blender and Godot on PATH or set the `BLENDER` and `GODOT` executable paths. This records the live solver textures and pose parameters at 60 Hz, then runs one background Blender process per outfit. The test reconstructs the vertex shader positions on the CPU, so changes to the vertex shader must also be reflected in `check_motion.py`.

The audit checks all pairs of meshes within each outfit and nonadjacent triangles within each garment, trim and shoe. It skips self-tests on the character's own body and triangles sharing a vertex. It writes `godot/frames/live41/intersections.json` and fails if any step has a crossing. Camera changes are rigid rotations of the same geometry. The check covers discrete steps, not contacts between them.

For all three camera views, run the project with `-- --capture --gallery --all-views`, then run `python tools/media/motion_views.py` from the repository root with FFmpeg on PATH. The videos go to `artifacts/motion/`.

Run the project with -- --capture to repeat three views at 20 fps. Frames go to ../frames/live41. Each results.json row gives view index, outfit, action index (jump, crouch, turn), peak particle offset in metres, and the number of contact corrections across solver iterations. These counts measure solver activity. They are not mesh intersection counts. The collision approximation uses local tangent planes and bounded travel. There is no triangle self-collision or continuous collision detection. Rapid movements or tight folds can clip.

Run Godot with --headless --script test_driver.gd to check a two-bone rig and the attach_surface path. The four visual tests use procedural motion. They do not validate arbitrary imported animations or certify a target frame rate.

## Footwear studio

The separate `footwear.dat` contains two rest meshes, fitted running kits, six pairs of editable Blender designs per runner, weights and 35 sampled skeletal poses. Godot skins the meshes at runtime, sharing each result between three views. This mode uses the sampled walk and run cycles. It does not run the four-outfit cloth solver. Each style replaces the previous pair. The sock is a standalone style. The sportswear is a fitted continuous shell with a jersey and cropped trouser finish.

Run these commands from the repository root with Blender 5.1, Godot 4.5.1 and FFmpeg available. Regeneration is optional. Let the export finish before starting Godot.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/examples/godot_shoes.py
godot --headless --path godot/live -- --verify-shoes --trace
blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_shoes.py -- --trace
godot --audio-driver Dummy --path godot/live -- --shoes --capture
python tools/media/footwork.py --godot
```

The trace contains the Godot vertex positions before the shared floor correction and view rotation. The checker tests every body against its kit, each foot against both layers and each pair against one another. It checks triangle crossings between objects. It does not evaluate internal intersections within one object or combinations of different shoe styles. The combined build repeats the audit on the extracted package. Captures use a 3840 × 2160 render viewport and a central 3840 × 960 strip. The edited reel repeats each walk twice and each run three times.

## Walking and running

Press **G** in the four-outfit scene to switch to locomotion. Use **1–3** for camera angles and **Space** to pause. To start in this mode run `godot --path godot/live -- --stride`. The hoodie, jacket, cargo set and dress retain their garment and trim topology. Each foot has an inner knit mesh and an outer sneaker fitted to the character's animated foot shape. The cargo socks have shorter cuffs to clear the trouser hems. The six-style footwear studio remains accessible via Tab.

These walks and runs use 22 and 13 sampled Game40 deformation targets respectively, at 20 fps. The solver adds live secondary motion with three steps per displayed pose and a 2 mm displacement limit. The support indices in each pins file anchor tight areas to the targets. The recorded poses are specific to the four demonstration characters. The jump, crouch and turn sequence still uses its original rest data.

From the repository root, record the Godot inputs and audit them using Blender.

```sh
godot --headless --path godot/live -- --stride --verify
blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_stride.py -- --body
```

The combined package build runs the same comparison on the extracted files. The audit compares all mesh pairs within an outfit and all triangles without a shared vertex within each mesh, including the body. It covers the displayed poses at default wind. Intermediate solver substeps and interactive wind changes are outside this test.

For the 4K review clips run `godot --audio-driver Dummy --path godot/live -- --stride --capture` then `python tools/media/live_walk.py` with FFmpeg on PATH. Each camera shows the same simulated poses. The reel repeats each walk three times and each run five times.

The prebuilt tracks are included. Regenerating them with `godot/tools/gait_data.py` requires the original local Game40 intermediate files in `frames/game`. Run `godot/tools/relax_stride.py` in Blender after regeneration to correct mannequin intersections, then repeat the audit.

## Stress motion

Use `--stress` for 32 poses that combine an 83° turn in each direction, a 96° knee bend, a jump and raised arms. Run `godot --path godot/live res://blocks.tscn -- --blocks-test "$PWD/frames/GodotStress" --stress` from the repository root. Pass the output folder followed by `--challenge` to both `godot/tools/check_blocks.py` and `godot/tools/check_trim.py` in Blender. The first script checks the moving cloth and cargo loads. The second checks attached trim against the body and the full belt against the dress.

## Dress timing

Launch `godot --path godot/live res://blocks.tscn -- --cut DRESS --physics-hz 120 --solo` for a single dress and three views. Omit `--solo` to run four actors. Choose 60 or 120 Hz for higher-rate physics. The default is 20 Hz. For measurements add `--bench --physics-only --timings /absolute/path/run.txt`. This includes animation and cloth, excludes graphics and records one duration per fresh pose. Use `--stress` with the benchmark for the turn, squat and jump. Use a different timing file for each trial. High-rate physics and the independent redraw test below are mutually exclusive.


Run `godot --path godot/live res://blocks.tscn -- --bench --cut DRESS --timings /absolute/path/run.txt` using a writable output directory. Add `--stress` for the turn, squat and jump. With no presentation limit flag, each measured frame has a new physics result. Add `--render-fps 0`, `--render-fps 60` or `--render-fps 120` to redraw at an independent rate, using 0 for uncapped. The output then records pose number and interval in milliseconds. This mode holds the most recent solved mesh between 20 Hz updates. The Windows x64 GDExtension uses the system OpenCL GPU for the edge broad phase if available and falls back to CPU on failure. Set `ATELIER_CPU_ONLY=1` to test the CPU path.

## License

The game engine integrations are MIT-licensed. Retain the MIT notice from the package. You choose the license for your original generated assets. Third-party content retains its own terms.
