# Blender reference

[Back to Stitches — Atelier](../README.md)

Run commands from the repository root. Example scenes and recordings referenced here are generated locally and may come from earlier versions.

## Soft drape and shaping

Enable **Soft drape and shaping** before using **Auto fit to avatar**. Adjust **Compression folds** to set the depth of modeled folds. Hoodies also have a **Hood down** option. The fitted mesh remains editable. The Anchors vertex group determines how closely the cloth follows the rig. The Fold relief group drives the final displacement modifier. Change the fit settings before generating a new cut.

Select a fitted hoodie, jacket or pair of cargos at the cache start and use **Attach tailored pockets**. These are separate surface-bound meshes with stitching and, for jackets and cargos, flaps and snaps. They are decorative and do not simulate a pocket interior. Fit the zip before adding details. Changing static fastening springs refreshes the surface binds. Add pockets before converting to animated closures.

The Stride scene uses four adult MakeHuman morphs and keyframed, in-place strides. Start playback at frame 1 for the cloth to settle. Walk begins at 17, acceleration at 51 and running at 65. Bake the caches before random access. Body collisions are active. The archived Stride.blend disables self-collision for speed and uses a separate fitted tee over the cargo waistband. Inspect tight areas, layering and extreme joint poses before delivery.

To regenerate from this folder with Blender 5.1 and the example mannequin assets, create a frames directory and run

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/examples/catwalk.py -- --studio --film
blender -b Stride.blend --python-exit-code 1 -P blender/examples/stride_stills.py
blender -b Stride.blend --python-exit-code 1 -P blender/tests/test_stride.py
```

The movie uses Workbench for the animation. The detail views use Cycles. The walk and run are procedural demonstration poses. Test the target skeleton, movement and fabric settings for each character.

## Automatic fit

1. Select one full-body mesh, set it as **Avatar** and choose a cut. Begin with the rig at rest in an upright A or T pose. Separate arms from the torso and legs from each other. Use a continuous body surface without hair or other clothing. The fitter expects a height of 0.7 to 2.8 metres.
2. Choose ease and **Clearance refinements** before clicking **Auto fit to avatar**. The button measures cross sections, drafts, sews and corrects the surface. It also transfers existing rig weights from the nearest body triangles. Cursor placement and gender settings are unnecessary. One refinement splits faces four ways after simulation. Two can give better clearance at higher rendering and export cost. Use zero for the base cage.
3. Choose **Attach collar and welts** on fitted tops for optional surface-bound trim. Welts are decorative. For a working pocket use the original pocket sewing tools. Add details before rigging the opening. Choose a smaller or larger **Teeth and pull scale** in Cloth closures. Tape width and pitch remain independent.
4. Under Buttons, cuffs & ties, choose Button and a custom mesh facing local −Y. Diameter normalizes its width or height and the back is aligned to the cloth. Each button receives a copy of the evaluated mesh. Select existing buttons and click **Update selected buttons** to replace their geometry without changing closure channels. Clear the mesh field to regenerate standard buttons. Edit individual mesh copies in Edit Mode.

Play **AutoFit.blend** from frame 1 or watch AutoFit.mp4 (`AutoFit.mp4`). These four cases use [MakeHuman CC0 adult body morphs](https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data/targets/macrodetails) on one base topology. Their source headers retain the credits. Run Blender in background with `-P blender/examples/range_motion.py -- --film --check-all` from this folder to reproduce the rigs, garments and tests. The rows in autofit_checks.json list frame, zip jacket, dress, tee and button jacket. Counts measure evaluated garment/body triangle overlaps, excluding separate trim and self-intersections. Use `-P blender/examples/range_review.py` for studio lighting. Body shape, topology, normals, motion and rig quality can change the outcome.

## Interactive runtime

Use **Game export → Export interactive cloth** to write a base simulation mesh and skin metadata. Read [runtime/README.md](../runtime/README.md) for the Godot project, C++ solver, Unity and Unreal adapters and raylib/SDL samples. This solver runs separately from Blender Cloth and uses edge constraints for closures. It does not require baked motion. The Blender timeline still uses animated pin targets, and GLB or FBX clips remain baked.

## Fitted jacket example

Original and fitted jackets at frame 44 (`Fit-comparison.png`)

Play **Fitted.blend** from frame 1 or watch Fitted.mp4 (`Fitted.mp4`). Frame 44 shows the closed garments. See the side and back views (`Fit-angles.png`). This example uses custom mesh edits after sewing, before adding the animated closures. It is specific to the included MakeHuman mannequin. The mannequin stays in an A-pose, with a slight adjustment to forearm depth from the original demo.

Run Blender from the repository with `blender -b --factory-startup -P blender/examples/fitted_demo.py` to rebuild the example. The torso and sleeve measurements in `tailor` are in metres. Run `blender -b -t 6 --factory-startup -P blender/pipeline/fit_views.py -- --film` for playback and surface checks. Each row of `fit_checks.json` records frame number, zip jacket/body face intersections and button jacket/body face intersections. This test excludes separate hardware and cloth self-intersections. Omit `-- --film` for the Cycles views.

## Animate an opening

Open **Motion.blend** and play from frame 1 through 85. Select the teal jacket for zip travel or the rust jacket for six separate button channels. The static A-pose mannequins use the body group of the [CC0 MakeHuman base mesh](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj), adapted for the demo. The source and credits are in mannequin.obj.

1. Start at the first unbaked cache frame. Use an open preset or mark two equally sampled boundary chains on a pinned Cloth mesh. The rest gap determines the open width. Aim for 5–8 cm. Save a copy before converting. Use Undo or the saved original to return to spring closures.
2. In **Stitches — Atelier → Cloth closures**, choose **Rig zip** after setting the tape and direction, or fit a functional button row and choose **Rig buttons**. Conversion rebuilds zip hardware and replaces the opening springs with animated pin targets. Use one closure type per garment.
3. Set a value from 0 (open) to 100 (closed). Click the key icon for one channel or **Key all closures** for the row. Move to another frame, change the value and insert another key. Adjust timing in the Graph Editor. Replay from the start after edits.
4. The pinned edge follows shape keys while Blender Cloth simulates the surrounding panels. Even in the open state, the edges are guided toward their rest positions. The pull travels along the prescribed seam. Check fit on moving characters and avoid changing topology after binding.

## Game export

Select the garment meshes and open **Stitches — Atelier → Game export**. Choose the folder and format. Visible mesh children are included. Turn off **Separate file per garment** and select the character too for a combined scene. Existing files get a numbered suffix.

- **GLB** and **FBX** save the current evaluated pose or bake the scene range as animated morph targets. Keep topology and vertex order fixed. The sample step trades motion detail for file size. The limit is 250 samples. **Runway.glb** and **Runway.fbx** use every fourth frame plus the end. The demo has a single synchronized GLB clip.
- **OBJ** exports a triangulated snapshot with a material library. For animated assets try FBX in Unity or Unreal with blend shapes or morph targets enabled, or GLB in Godot. In raylib verify morph support in your loader or use a snapshot. SDL2 and SDL3 projects need a 3D asset loader and renderer with morph playback for the clip.
- This exports evaluated geometry. It does not transfer live Blender physics, armatures, pin controls or shader graphs. Atelier materials use base colors. Bake textures separately for woven details. Check import scale, winding and animation support in your target engine. Tests cover Blender export and reimport.

Two live jackets at frame 12 (`Closures.png`)

## Fixed sewing-spring closures

Open **Closures.blend** and play from frame 1 to 12. Return to frame 1, select a button on the left jacket and click **Cloth closures → Unfasten**. Play again. Select the entire jacket to toggle the row. On the green jacket change **Zipped** and click **Fit / update zip** before playback.

1. Draft and sew a jacket or open-front garment. A narrow gap (1–2 cm) helps keep button rows facing forward. On custom meshes with Cloth, select two separate open boundary chains in Edit Mode and click **Mark button or zip opening**. Align the edges before fitting. Similar vertex spacing works best.
2. Choose **Buttons, cuffs & ties → On selected garment** with **Fasten across opening** enabled. Buttons and press studs join the nearest pair of edge vertices with a sewing spring. Fastening a row also attaches its hardware. Unfasten before deleting buttons.
3. For a zip, release the button row first. Choose the percentage, direction, tooth spacing, tape width and metal. Updating replaces the generated tape and pull. Closure rounds to whole vertex pairs. Use **Remove zip** before changing the opening. Keep the base topology unchanged while attachments are in use.
4. Change fixed springs at the first frame of an unbaked Cloth cache. Blender uses a shared sewing force limit for all seams on the garment. Stitches — Atelier restores the original settings after the last closure is released. Use **Rig zip** or **Rig buttons** for keyframes.
5. **Follow cloth** attaches placed trim and fitted belts on live garments. For existing accessories, position them first, select them and select the live garment last. **Attach rigid** tracks a triangle for hard pieces. **Attach flexible** uses Surface Deform for mesh strips and ties, falling back to rigid if binding fails. Check clearance at tight folds. These attachments follow the surface without independent swinging or collision. Keep the target at base resolution when binding. Atelier skips subdivision and thickness on targets with flexible attachments to preserve the binding.

Atelier's **Knit cuffs and jacket hem** controls the width of ribbed shading on preset long sleeves and hoodie or jacket waistbands. Set it to zero to disable it.

## Tailoring

Open **Tailoring.blend** for the new hoodie, open jacket, three dress blocks and three skirts. **Details.blend** shows the new hardware and neckwear. Use Material Preview or Rendered view. The illustrated examples are static display copies. To work on a garment select the body of the garment, load its settings in Atelier and use Return to editable source.

- **Before drafting**, adjust Sleeve length (zero uses the cut default), Cuff width factor, Gather depth and Folds per panel. The generated fold count is limited by panel density. Use 32–48 columns for closer views. The jacket has a center opening. Enable Open front on other top and dress blocks if desired. Front gap is the nominal gap at rest. Make a new draft to change these construction settings. Existing drafts retain their stored values.
- **Before simulating a hanging copy**, expand Atelier → Drape and hardware. Adjust Sleeve shaping, Hood roll, Waist shaping, Front edge support and Skirt volume. These controls shape the starting arrangement and blend parts of the simulation back toward construction lines. They affect the hanging display copy. The source Cloth modifier stays editable. Keep arrangement and pins bypasses automatic preset reshaping.
- **Custom fronts** can be supported individually. Select the assembled garment and enter Edit Mode. Select both open boundary chains and choose Support selected front edges under Atelier. This makes a Front support vertex group. Weight painting lets you vary the effect. Release selected front edges removes the selected weights. Position your panels with the desired gap before hanging. The display step blends their horizontal positions toward the original edges with a three-edge falloff. Keep only actual sewing seams selected when using Sew edges.

## Buttons, cuffs & ties

Open the panel of that name in the Stitches — Atelier sidebar. Choose At cursor for standalone pieces or On selected garment to parent the detail to the active mesh. Add live details before playback, or add static trim after draping. Select the garment again before placing the next piece. Horizontal, Forward and Raise adjust placement in millimeters. Use object transforms to refine individual pieces. Select the garment and Create studio scene to include its visible child objects.

- **Sewn button and press stud** support rows. Choose diameter, count and spacing. Below shoulder is measured down from shoulder height. Automatic uses the right edge of an open preset or marked opening, or the centre of a closed garment. Exact spacing is the default. Enable **Snap to fastening vertices** to put the button centres directly on the heights of the cloth links. Spacing can then vary with mesh density. An open centre is rejected to prevent buttons landing on the back panel. Use Left or Right with From edge for an offset row. For custom panels, place from local center using the offsets. If a ray misses the garment, shorten the row or adjust its height. Button holes are modeled dark insets with visible thread.
- **Cufflinks** are a matched pair with round or rounded square faces. On generated sleeves they use the cuff region. Use cursor placement for hand-drawn cuffs.
- **Necktie, bow tie, ribbon bow and bolo tie** include optional diagonal stripes. The necktie supports a tie bar. Set blade width, length, bow width, tails or cord length depending on the design. A separate tie bar and hood drawcords are available as well.
- The details are independently editable mesh props without skeletal weights. Garment placement assumes an upright garment facing local −Y. For asymmetric fronts, mark both opening edges before placing buttons. Check intersections on layered and asymmetrical designs, particularly ties spanning deep openings. Select accessories explicitly for game export. Blender cloth bindings require separate setup in the game engine.

## Try the collection

Open **Atelier-Trio.blend** for the striped tee, sleeved dress and fluted skirt. **Atelier-Range.blend** includes the other ten cuts. Open **Material Preview** or **Rendered** view to see the procedural colors and stitches. The saved camera shows the collection. Select a garment mesh, then choose **Atelier → Load garment settings**. For a quick variation change the fabric color or stripe spacing and choose **Replace fabric on whole mesh**. This replaces the object's material assignments. Use Undo to restore them.

**Return to editable source** hides the display copy and brings back its original garment. Older files created before 3.0 have no source link or panel coordinates. Use Keep arrangement and pins on those meshes. For full automatic placement, generate a fresh draft.

## Designer workflow

1. Sew a preset or assemble custom pieces as described below. Select the garment in Object Mode. Choose Solid, Breton, Vertical stripes or Check. Adjust cloth and contrast colors, repeat, shift and stripe fraction. The optional solid yoke uses height in the panel's original coordinates. Set the yoke off for uninterrupted patterning.
2. Expand **Fabric and seams** to control grain scale and strength, roughness, binding, rib spacing, stitch color, stitch length and single or double rows. Select **Create fabric copy** to keep an editable copy with its cloth modifier. The original stays hidden. The finish uses Blender material nodes and named mesh attributes. Stitches and ribbing are shader details. Smoothing, subdivision and thickness are separate mesh modifiers. Higher subdivision costs more at render time.
3. For mixed fabrics, select faces in Edit Mode and use **Apply to selected faces**. Set another pattern and repeat. Fabric assignments are per face. Smoothing, thickness and subdivision are shared across the garment. Use **Load active material settings** to retrieve that material's settings. Keep **Keep assigned fabrics** enabled when hanging a mixed garment. To replace all assignments on a new hanging copy, turn it off.
4. **Simulate hanging copy** runs Blender Cloth in an isolated temporary scene and captures the chosen frame as an editable display mesh. The source stays available with its own rig, cloth cache and timeline. The copy uses rest geometry. It excludes avatar collisions, armature poses and unrelated modifiers. A high density or many drape frames can take time and Blender may be busy until the operation finishes. Try 16–24 columns and 6–10 frames for a fitting check. Use 36–40 columns and 16–20 frames for a closer view. Zero frames skips settling.
5. **Drape and hardware** controls mass, bending, solver quality, hanger width, offsets, wood, metal, stamp and peg. The generator uses shoulder supports on tops and clip bars on skirts and trousers. The solver uses pinned points. The wooden hanger and clips are display props. Adjust placement when needed. **Keep arrangement and pins** skips preset placement and uses the existing Anchors group, with a top-edge fallback. Freeform panels always keep their arrangement. Keep the original outline topology for linked updates. Select an appropriate support manually for custom skirts or choose No hardware.
6. **Labels and side tab** lets you set brand, size, colors, position and side. Set these before hanging. For other meshes, **Add labels to current shape** creates separate editable props at the current surface. Labels are static and can need repositioning on unusual necklines, hoods or layered fabrics. They are parented to the object and do not track subsequent vertex deformation. Move or edit them individually in the Outliner.
7. **Create studio scene** opens a new Blender scene with a snapshot of the selected garment, its visible child props, two area lights, background and portrait camera. Choose wall color, light intensity and Cycles samples under Studio lighting. Render with F12. Use Blender's scene selector to return to the original. The studio is a snapshot. Make another after editing. No external textures or render service are required.

For game assets, keep the simulation cage separate from the presentation surface. Return to the source for physics export. Bake the fabric's base color before engine export and check for UV stretching or seams. Procedural relief, hanger props and lettering require separate export decisions. No automatic normal-map bake is included.

## Belts & Jewelry

Open Accessories.blend to inspect the mesh examples. Use the Outliner to reveal their path objects. The gallery is arranged for display and moving a mesh does not move its path automatically.

- **Create at cursor** adds an editable Bézier guide and a separate UV-mapped mesh. Choose belt, chain necklace, beads, bracelet, ring or hoop. Length is approximate circumference in cm. Width is in mm. For rings, circumference follows the center of the band. Pendant tilt goes from hanging to flat. The necklace drop must be less than half the circumference.
- **Fit belt to selected mesh** samples a horizontal band on the evaluated surface. Place the 3D cursor inside the waist at buckle height. Select the body or garment, adjust clearance and click Fit. The first surface along each ray controls the fit. Inspect layered outfits, narrow openings and off-center poses. Use a smooth contour with no tight corners. The buckle, keeper and eyelet details are decorative geometry. Enable Follow cloth to bind the belt to a live garment.
- **New guide** creates just the path. Move its points and handles in Edit Mode. Return to Object Mode and choose **Build copy on guide**. To use an existing single-spline Bézier or Poly curve select it and click **Use selected**. The first point locates the buckle or pendant. The guide determines size for these copies. The previous mesh stays in place, so hide it before comparing iterations. Changes are applied on rebuild. Guide tilt and radius attributes are ignored.
- **Wire sides** controls round tube detail. Lower it and disable stitches or the stone for cheaper exports. Completed meshes have individual components that you can select with L in Edit Mode. This geometry is for rendered and game props, not manufacturing or mechanical chain simulation.

## Optional fabric finish

**Basic knit copy** retains the earlier simple fabric finish. The original is hidden. Apply this to the sewn surface before triangulation. The binding width controls shading around all open boundaries, including unwelded custom seams. For low-poly exports use the original mesh or disable subdivision and thickness. Knit.blend shows this finish on the revised hoodie and tee. The earlier 2.0 gallery and physics files are historical samples.

## Start with a pattern

Open **Pattern-Workshop.blend**. Front and back outlines are on the left. Their assembled top is on the right. At frame 1 edit a hem vertex on either outline in Edit Mode. Return to Object Mode, select Custom top and click **Update from outlines**. Play from the beginning. Shoulder pins keep the sample suspended. To see sewing springs switch to wireframe and orbit.

### Make your own

1. Use front view (Numpad 1). Set the cursor at the desired working depth. **Draw outline** uses the X/Z plane through the cursor. Click corners, Shift for centimeter snapping, Backspace to remove the last corner, Enter to close or Esc to cancel. Measurements show in centimeters. Alternatively start from **Rectangle** and edit the edges. Subdivide or bevel vertices for rounded corners before filling. Use one simple closed loop per object without holes, crossing edges or internal lines.
2. With the outline selected in Object Mode, choose spacing and **Fill outline**. Try 25–35 mm for drafting and 10–15 mm for finer fabric. The source is hidden in the Outliner. Each piece receives a triangulated surface and UVs.
3. Repeat for each panel. Move and rotate the filled pieces in Object Mode so they face outward and start close to the intended seams. For a back piece rotate 180° around Z. Set the cursor at waist center. Select all filled panels and choose **Assemble selected panels**. The result has a single Cloth modifier and a UV atlas. Set Avatar before assembly for collision.
4. In Edit Mode select two open boundary chains on the assembled mesh. Try Ctrl-click shortest paths or use X-ray. **Sew edges** pairs their nearest ends and subdivides the chain with fewer vertices. **Sew reversed** changes direction. Inspect the loose sewing edges in wireframe. Undo twisted seams. Two isolated vertices can also be sewn together. Repeat for each seam. Keep armholes and neckline open. Select support vertices and click **Pin**, or **Unpin** to release them.
5. **Optional pockets** are fabric patches. In face mode select a contiguous upright patch away from seams, choose depth and click **Sew pocket on selected faces**. This duplicates the surface and uses sewing springs around the sides and bottom. The highest part remains open. Base trousers have no permanent pockets.
6. Return to frame 1 and play. For revisions, unhide original outlines via the Outliner, move vertices in Edit Mode and use **Update from outlines** on the assembled object. This reapplies panel shapes at their original placements, preserving seam indices. It replaces direct 3D vertex edits. Keep the outline vertex count and ordering unchanged. For topology changes, new spacing or new panel placement, refill and reassemble. Clear any baked simulation first. Large changes can require new UVs or remeshing.

## Preset blocks and avatars

The 13 presets offer a separate quick-start workflow. Choose a cut, **Draft panels**, adjust X/Z in front view while keeping the grid intact, then **Sew and add cloth**. Sleeves, hood and trouser legs grow from the panel boundaries during sewing. Set sleeve drop to match the avatar's arm angle. Set fullness to zero for smoother rest geometry. Default density is 32 columns. Reduce to 16 for faster simulation. Odd counts round up to preserve the center line.

For male or female avatars use an upright T-pose, place the cursor at waist center and set waist-to-shoulder height. Choose the body mesh and **Measure avatar**. Three horizontal sections estimate chest, waist, hips and depth/width ratios. Review these values, ease, sleeve drop and inseam. Check for intersections before playback. Arms at the sides, clothing on the avatar, extreme proportions and nonhuman meshes can distort measurements. The tool adds collision to the chosen avatar. Fitting is approximate.

## Finishing and export

- Pause at the desired frame. **Make game copy** triangulates the evaluated surface and removes loose sewing springs. Custom seams remain separate boundaries. Weld them as needed before subdivision or animation. The source stays hidden. Use a two-sided material for interiors.
- Use **Auto rig** on the fitted game copy in rest pose. A rigged avatar supplies nearest-triangle weights with up to four influences per vertex. Otherwise the tool creates a basic ten-bone human rig at the garment origin. Review weight painting around sleeves, crotch, skirts and custom shapes. Rigging before freezing a posed avatar can double deform the copy.
- **Bake base color** uses Cycles diffuse color on a UV-mapped copy. The packed image is accessible in the Image Editor. Save it externally there if desired. This does not bake normals or roughness. Export the final selection with Blender's glTF exporter.
- **Quick hang** and **Folded copy** produce static display meshes from local rest coordinates. The hanger is a child curve. These are geometric approximations and complex garments can overlap. Start with horizontal sleeves.
- **Export physics per garment** requires the original live Cloth objects. Select them, choose an output directory, and export. Each garment gets an isolated Blender scene with Cloth and pin groups, a world-space triangulated OBJ and a JSON file with zero-based pin weights, sewing pairs and basic parameters. Existing files get numbered alternatives. The OBJ contains physics geometry only. Recreate constraints in the target engine using the original vertex order. The avatar, rig, collision environment and playback cache are excluded.
- **Stitch-Physics-2.zip** contains the 13 default rest garments. **Stitch-2.blend** is a presentation scene with preview colors, scaling, smoothing, thickness and angled sleeves. Its displayed copies are intended for inspection.

## Verification

Developed and tested in Blender 5.1.2. The extension targets Blender 5.1 and later. Interactive mouse drawing and Blender 5.3 have not been verified. The example and tests exercise Blender's native solver. There is no separate real-time 2D simulation window.

Run blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_freeform.py from this directory. Repeat with blender/tests/test_stitch.py, blender/tests/test_tools.py, blender/tests/test_accessories.py, blender/tests/test_atelier.py and blender/tests/test_reopen.py. Build with blender --command extension build --source-dir blender/stitch.

