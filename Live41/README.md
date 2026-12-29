# Stitch live cloth • Godot 4.5.1

Open project.godot and run F5. Press 1, 2 or 3 for front, side or back. Space pauses. F toggles a crosswind. Camera controls also work while paused. Include *.dat in non-resource export filters for packaged games.

The four static DAT files contain rest vertices, normals, triangle indices, materials, particle connections and garment attachment weights. No animation clips, cached cloth frames or morph targets are loaded. The demo drives a shared analytic character pose on the GPU and the solver targets on the CPU. Gravity, inertia, wind, distance constraints and pose tethers drive the cloth at 60 Hz. Each detail vertex interpolates four simulation offsets from its garment. Rigid hardware does not have independent dynamics.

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

## Test scope

Run the project with -- --capture to repeat three views at 20 fps. Frames go to ../frames/live41. Each results.json row gives view index, outfit, action index (jump, crouch, turn), peak particle offset in metres, and the number of contact corrections across solver iterations. These counts measure solver activity. They are not mesh intersection counts. The collision approximation uses local tangent planes and bounded travel. There is no triangle self-collision or continuous collision detection. Rapid movements or tight folds can clip.

Run Godot with --headless --script test_driver.gd to check a two-bone rig and the attach_surface path. The four visual tests use procedural motion. They do not validate arbitrary imported animations or certify a target frame rate.
