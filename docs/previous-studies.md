# Previous fitting and export studies

[Back to Stitches — Atelier](../README.md)

These studies describe older releases. Generated scenes and recordings are local build outputs.

## Archived 4.0 · Original trim and Godot playback

Install Stitches — Atelier (`stitch_studio-4.0.0.zip`) · Watch in Godot (`Game40.mp4`) · Run the Godot project (`Stitch-Godot40.zip`) · Animated Blender scene (`Game40.blend`) · FBX files (`Game40-FBX.zip`)

Four outfits in Godot from the front, side and back (`Game40.gif`)

### Work with original trim

In Blender 5.1, install the new archive and open **Stitches — Atelier → Game export → Bake corrected game copy** on a fitted source pattern. Select **Follow original trim** and enable **Shape gussets, collar, hood and hem**. Enable **Bake scene range** after trying a frame. Isolate the selected result to see it without the source garment. Check the **Stitches — Atelier clearance.json** text block for contacts. Include other layers and shoes in the selection for a separate full outfit audit.

This version retains the existing hood cords, eyelets, aglets, fabric patches, piping, flaps, welts, snaps, collar bindings, slider, tapes and teeth. It moves vertices and spaces the connected parts individually. The tested assets have the same vertex counts, triangulation, material assignment and UVs as the original patterns and trim in **Fit37-cache.blend**. The smaller replacement panels remain optional. The reference rebuild also includes the tee and trouser layering and shoe fit from the previous study.

Specialized correction supports the original Stitches — Atelier layouts in the example. Unrecognized mesh layouts and animated closures use the general displacement transfer. Check new combinations separately. The demonstration uses a fixed closed zipper. No surface is masked on any of the four avatars.

### Run the test scene

Open the project in Stitch-Godot40.zip (`Stitch-Godot40.zip`) with Godot 4.5.1 and press **F5**. Press **1**, **2**, **3** for the three views and **W**, **R**, **B**, **T** for the four motions. Space pauses. Left and right step through the frames. The video shows each angle with the four outfits, then each outfit in all three views.

The walk transitions into a run over frames 17–102. Frames 103–134 add a forward bow, and 135–174 add a torso turn. The two stress tests use coordinated deformation of the body and garments from a planted stride pose. Godot plays the 20 fps morph clips. These are large inspection assets. For real-time cloth response to arbitrary game actions, a runtime solver or a separate rigging workflow is still needed.

### Results and limits

The Blender report (`Game40/contacts.json`) covers every sample and keeps 107,024 original body triangles. The Godot report (`Game40/godot.json`) uses imported surface data and AnimationPlayer weights collected on a GeForce RTX 3060. Each of the 158 samples was captured at three angles. The geometry check evaluates one copy per pose before camera rotation. It compares triangle connectivity across material and UV splits and checks for intersections in those positions. All 26 meshes passed. Maximum vertex deviation from the source was below 0.0017 mm. The round-trip report (`Game40/roundtrip.json`) covers all four GLBs and four FBXs reimported in Blender. Only GLB playback was tested in Godot.

The intersection checks count triangle pairs across objects and self-intersections between faces without a shared vertex. They exclude avatar self-contact. They do not certify subframes, a minimum clearance or every custom design.

### Reproduce 4.0

Start with the 3.9 sample arrays below or regenerate them using its first two steps. Run **blender/pipeline/inspect40.py** with **Fit37-cache.blend** to record the original trim. Run **blender/pipeline/custom40.py** and **blender/pipeline/motions40.py** in Blender background processes, then **blender/pipeline/make40.py** on **Fit37-cache.blend**. Run **blender/pipeline/audit40.py**, **blender/pipeline/export40.py** and **blender/pipeline/verify40.py** separately on **Game40.blend**. Run the Godot project with **-- --capture**, then **godot/tools/verify_engine40.py** in Blender and **tools/media/encode40.py** with system Python and FFmpeg. Run **blender/tests/test_game40.py** on the original cache to check the installed archive. The 3.9 instructions and files below describe the earlier build.

## Archived 3.9 · Fixed-topology game meshes

Install the Blender extension (`stitch_studio-3.9.0.zip`) · Watch the walkthrough (`Game39.mp4`) · Open the animated scene (`Game39.blend`) · GLB and FBX outfits (`Game39-exports.zip`)

Hoodie, jacket, cargo trousers with a tee and sleeved dress walking and running (`Game39.gif`)

### Bake a fitted pattern

Install the 3.9 archive in Blender 5.1 using **Preferences → Add-ons → Install from Disk**. Select a fitted Stitches — Atelier source garment with a **Fit | Clearance** avatar. Open **Stitches — Atelier → Game export → Bake corrected game copy**. Try the current frame before enabling **Bake scene range**. Cache cloth first and use one Blender unit per metre. The operator samples world-space positions, preserves the source pattern triangles and makes an independent copy with linear morph targets. Use Local View on the selected copies to inspect them. The originals remain in place.

- **Stock game panels** builds the trim used in the film. The jacket has a closed zip and the pocket flaps and hardware are integrated into the panels. Stock panels are designed for the reference cuts. A short or greatly reshaped pattern may have insufficient space for them.
- **Follow original trim** transfers existing attachments with the fabric displacement. It preserves custom geometry, including any existing overlaps. The original jacket detail set produced a contact warning in the frame 63 test.
- **Garment only** keeps the corrected pattern separate from all accessories.

Check **Stitches — Atelier clearance.json** in Blender's Text Editor for contact counts. An operator warning means the copy needs review. The single-garment tool checks one avatar, one garment and its trim. Include neighboring layers and footwear when running **Check selected meshes on every frame**. This separate selection tool also checks selected avatars against themselves.

### What was verified

The scene audit (`Game39/contacts.json`) covers frames 17–102 at 20 fps. The same 26 evaluated meshes are instanced for the side and rear cameras. The garment and shoe triangle indices match their original patterns. Nine trim meshes were rebuilt once with fixed triangles. No body masks or per-frame remeshing are used. All 107,024 body triangles remain, with a maximum coordinate change of 0.000000060 m from sampling precision. The reference build also fits the tee over the cargo waist, shortens the trouser hems and shapes the shoe openings for this cast.

The check found zero triangle crossings in 27,950 object-pair tests and 1,892 garment, trim and shoe self-tests. Self-tests skip faces sharing a vertex. Avatar self-contact is outside the clothing test. The export check (`Game39/roundtrip.json`) reimports all four GLBs and four FBXs in Blender, matches oriented triangles across UV and material splits and checks every vertex and collision pair again within each outfit. The largest position error was under 0.00031 mm.

These are baked samples. The results do not certify subframes, positive separation distances, new actions or game-engine runtimes. The film uses Workbench shading on the game tracks. The previous remeshed preview is archived below.

### Reproduce the reference build

Run from this repository in Blender 5.1.2 with the existing Fit37 cloth cache. Use background mode and Python exit code 1. Run these scripts in order.

1. Load **Fit37-cache.blend** and run **blender/pipeline/sample_game.py**.
2. In fresh Blender processes, run **blender/pipeline/solve39.py -- 17 103**, **blender/pipeline/finish39.py -- 17 103**, **blender/pipeline/stage39.py** and **blender/pipeline/trim39.py**. These stages write intermediate arrays in the ignored frames/game directory.
3. Load **Fit37-cache.blend** and run **blender/pipeline/make39.py**. Load **Game39.blend** separately for **blender/pipeline/audit39.py**, **blender/pipeline/export39.py**, then **blender/pipeline/verify39.py**. The verifier changes scenes in memory.
4. Render frames 17–102 of **Game39.blend** as PNGs with the output path **//frames/game39_###**. Run **tools/media/encode39.ps1** with FFmpeg on PATH.
5. For the packaged extension, run **blender/tests/test_game39.py** on **Fit37-cache.blend**, then **blender/tests/test_panels39.py** in a fresh Blender process. These cover the bake UI on frames 62–64 and all 774 stock panel samples respectively.

## Archived 3.7 · Fit and collision review

Install **stitch_studio-3.7.0.zip** from Blender Preferences → Add-ons → Install from Disk. Enable Stitches — Atelier, open the 3D viewport sidebar and select Stitches — Atelier. The reference scene uses Blender 5.1.2, meters, Z up, facing −Y.

Walking and running, front, side and back (`Fit37.gif`)

Watch the seven sequences (`Fit37.mp4`) · Playback (`Fit37-playback.blend`) · Editable before simulation (`Fit37.blend`) · Fixed-topology cloth cache (`Fit37-cache.blend`)

### Adjust the silhouette

Enable **Soft drape and shaping** before auto-fitting. **Ease** now controls the tee without a second automatic oversized allowance. **Cuff taper** gradually removes extra radius toward the end of each sleeve. Set it to zero for the original cuff profile. The **Cuff width factor** controls the underlying pattern. The demo uses a shorter, closer-fitting tee and separates the arms a little farther from the torso.

### Render and export

Select a fitted, simulated garment and choose **Create render surface**. This builds a separate closed lining with a clearance cut against the animated body. Pockets, drawcords and fasteners remain attached to the simulation. **Tee layer allowance** adds radial space at the hem if a tee sits over trousers. The study uses 27 mm here. Reduce it for a standalone tee. **Remove render surface** returns to the source.

The render surface uses a variable-topology voxel remesh. It can soften small features, merge nearby folds and lose fabric UVs and material boundaries. Workbench displays the base color. The review file can evaluate slowly. Use the MP4 for real-time playback. Use the fixed-topology source for rigging, UV edits and engine export. Its collision behavior must be checked separately. The source and rendered geometry are different meshes.

### Verification

Use **Check current frame** on a render surface. Select another mesh in **Check against** to include an extra layer. The full study checks frames 17 through 102 inclusive at 20 fps in Blender. The side and back views instance the front row at different angles. Each frame in the final log (`Fit37-verified.json`) lists three counts per garment in this order

1. Intersections between nonadjacent faces of the evaluated render surface.
2. Intersections with the corresponding unmasked avatar.
3. Tee against cargo trousers, recorded on the tee only. Other rows have zero in this field.

Fit37-checks.json records the first pass. The repair script adjusts the lining at failed poses, repeats the checks on adjacent frames and regenerates the affected frames before saving Fit37-verified.json. The check excludes separate trim objects and shoes. It counts intersecting face pairs and cannot establish minimum spacing, clearance between sampled times or whether two close folds fused during remeshing. It does not certify a game export.

Rebuild the motion study from this folder with the mannequin assets, a frames directory and Blender on the path. The PowerShell encoder requires FFmpeg and Segoe UI.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/examples/catwalk.py -- --views --cache
blender -b Fit37-cache.blend --python-exit-code 1 -P blender/examples/check_motion.py
blender -b Fit37-review.blend --python-exit-code 1 -P blender/pipeline/repair_fit.py
pwsh -File tools/media/encode_fit.ps1
```

## Archived 3.6 study

Install **stitch_studio-3.6.0.zip** using Blender's Preferences → Add-ons → menu → Install from Disk. Enable Stitches — Atelier and open the 3D Viewport sidebar with N → Stitches — Atelier. Use meter-scale objects, Z up, facing −Y. Tested in Blender 5.1.2.

Front, side and back (`ThreeViews.gif`)

Watch all seven views (`ThreeViews.mp4`) · Editable scene (`ThreeViews.blend`) · Baked playback (`ThreeViews-baked.blend`)

All three rows show the same simulation. Edit the source collections in the top row. Collection instances rotate those meshes into profile and rear views. The lower rows do not need separate caches. The video shows the three full lineups, followed by each outfit from three directions.

All five cloth meshes use body collision and self-collision. The tee is a separate garment. Self-collision keeps parts of one mesh apart and does not solve contact between separate layers. The shaped hood uses the sewn neckline and a curved crown. Reduced rest creases and stiffer bending let motion drive the large folds. The new cloth parameters apply to newly generated soft cuts. Rebuild or update older garments to use them.

To reproduce the three-view study in a working copy with the mannequin assets and an existing frames folder, run

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/examples/catwalk.py -- --views --film
blender -b ThreeViews.blend --python-exit-code 1 -P blender/pipeline/audit_views.py
blender -b ThreeViews-baked.blend --python-exit-code 1 -P blender/pipeline/verify_views.py
```

The encoding script tools/media/encode_views.ps1 uses FFmpeg and Windows Segoe UI. The Blender checks sample 12 frames. Body checks exclude trim meshes, shoes and pockets. Triangle counts do not measure penetration depth. In the supplied bake the hoodie and dress cleared the body in all 12 samples. The jacket at frame 65, cargos at 65 and 79 and tee at 75 and 94 have local crossings. See ThreeViews-checks.json for garment and body contacts and ThreeViews-self.json for nonadjacent face overlaps in the evaluated garment meshes. Enabled self-collision applies to the simulation cage. Subsequent smoothing, subdivision and projection can still create overlaps. Inspect the underarms, hood and knees before export.

### Previous three-quarter study

Full motion study (`Stride.mp4`) · Editable scene (`Stride.blend`)
