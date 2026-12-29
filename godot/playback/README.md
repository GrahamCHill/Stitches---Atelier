# Stitches — Atelier | Godot

Open project.godot in Godot 4.5.1 and press F5. The player reads four original GLBs with GLTFDocument at runtime. Keep the outfits directory beside the scene. Loading the baked morphs can take several seconds. The scene uses the Compatibility renderer and was tested on a GeForce RTX 3060.

| Key | Playback |
| --- | --- |
| 1 / 2 / 3 | Front / side / back |
| W / R | Walk / run |
| B / T | Forward bow / torso turn |
| Space | Pause or play |
| Left / right | Step a single sample |
| Esc | Exit |

There are 158 samples at 20 fps in each angle. A cut separates the locomotion from two torso stress tests in a planted stance. Playback uses the imported AnimationPlayer clips and baked mesh morphs. The engine does not solve cloth at runtime. The zipper stays closed for this study. The files are intended for close inspection and are memory intensive.

For the recorded tests we sampled frames 17–174 from each GLB. Frame 17 is the first active key. The inspector intentionally starts there. To repeat the diagnostic capture from this directory, run the Godot executable with the arguments below. This writes images, weight samples and the original imported position buffers to a sibling frames/gd40 directory.

    --path . --audio-driver Dummy -- --capture

The optional --probe argument in place of --capture records four poses per angle. The matching Blender file, the FBX exports, and the check reports are available separately.
