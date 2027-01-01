# Stitches — Atelier guide



Design clothing in Blender from a flat pattern or fit a preset to a character. Sew panels, add pockets and working closures, then simulate the fabric and prepare a game mesh. The separate Godot project demonstrates cloth in motion.

[Project home](../README.md) · [Install](#downloads) · [Tutorials](../tutorials/README.md) · [Fitting room](#fitting-room) · [Live pattern studio](#live-pattern-studio) · [Fit a jacket](#fit-a-jacket) · [Draft a dress](#draft-a-dress) · [Blender reference](blender-guide.md) · [Godot](#godot-live-cloth) · [Build](#local-build)

## Downloads

Open [GitHub Releases](https://github.com/GrahamCHill/Blender-Clothing/releases) and choose the ZIP for your application under **Assets**. If no release is available yet, follow the [local build instructions](#local-build) below.

| Download | Purpose | How to use it |
| --- | --- | --- |
| **Stitches-Atelier-Blender-4.4.0.zip** | Design garments in Blender 5.1 | Keep the ZIP intact. Select **Preferences > Add-ons > Install from Disk** and enable Stitches — Atelier. |
| **Stitches-Atelier-Godot-4.4.0.zip** | Run the standalone live cloth demo in Godot 4.5.1 | Extract the ZIP, import **project.godot** and press **F5**. See the [controls](../godot/live/README.md). |

The raylib and SDL client bundle is available from the **Stitches-Atelier-Native** Actions artifact or via `python build.py native`. See [native setup](../tools/LIVE.md) and the [C++17 examples for raylib, SDL2 and SDL3](../runtime/README.md#filled-garment-examples).

## Scarves, pins and frozen regions

[Drape a scarf](../tutorials/07-wraps-and-regions.md#drape-a-scarf) · [Animate pins](../tutorials/07-wraps-and-regions.md#place-your-own-pins) · [Create bows and ribbons](../tutorials/07-wraps-and-regions.md#bows-and-ribbons) · [Freeze fitted areas](../tutorials/07-wraps-and-regions.md#simulate-only-the-loose-fabric)

## On coat hangers

![Hanging shirt and sleeved dress rendered in Blender](media/coat-hangers.jpg)

In Object Mode, open **Atelier → New on coat hanger** and choose **Shirt** or **Sleeved dress**. The cursor marks the waist. [Make the pair](../tutorials/01-hangers.md) or [try a PNG or SVG stamp on a character](../tutorials/02-stamp.md).

## Fitting room

![Hoodie, button jacket, cargo trousers and belted dress walking and running from the front, side and back in Godot](media/fitting-room.gif)

Each row shows two outfits. Read each group from left to right for front, side and back. The animation uses the live Godot fitting room, with a different body in each quadrant.

### Extreme motion

![Godot fitting room showing a deep bend, turn, jump and landing on four builds](media/stress-room.gif)

The second sequence drives the same rigs through turns of up to 83° in either direction, a 96° knee bend, raised arms, a jump and a landing. The camera stays fixed while the characters turn. The clip shows one build per outfit. All four builds were exercised for each garment.

The dress bodice and waistband follow the rig. Below the waist, gravity, inertia, fabric constraints and contact with moving body triangles drive the skirt. There is no thigh target or travel limit. The solver also checks contacts between non-adjacent cloth surfaces and sweeps edges at each substep. [Read the solver](../tools/drape.h) or run [the gravity and contact tests](../tools/test_drape.py).

Each runtime passed 97 walk-to-run frames and 32 turn, squat and jump frames on all four dress builds. The geometry audit found no body or self-intersections at the sampled frames. The trim cleared the body and the belt cleared the dress. Minimum sampled vertex clearance was 6.06 mm. The three views share one simulation per build.

### Compare the four runtimes

Open a recording to see **all four body types in each outfit**. The jacket fasteners release and close during the stride. The close-ups show the actual game meshes on avatar A, including the hood seam, drawcords, raised pocket edges and wraparound belt.

| Runtime | Walk to run · 16 combinations | Front, side and back · 12 close-ups |
| --- | --- | --- |
| Godot 4.5.1 | [Watch GIF](media/Godot-fitting.gif) | [Inspect meshes](media/Godot-fitting.jpg) |
| raylib | [Watch GIF](media/raylib-fitting.gif) | [Inspect meshes](media/raylib-fitting.jpg) |
| SDL2 with OpenGL | [Watch GIF](media/SDL2-fitting.gif) | [Inspect meshes](media/SDL2-fitting.jpg) |
| SDL3 with OpenGL | [Watch GIF](media/SDL3-fitting.gif) | [Inspect meshes](media/SDL3-fitting.jpg) |

[![Godot close-ups of the hood, button front, cargo pouches and wraparound belt](media/Godot-fitting.jpg)](media/Godot-fitting.jpg)

**In-game detail**

[![Godot game geometry under a side light showing the cord ends, button front, raised cargo pocket and fitted belt](media/game-trim.jpg)](media/game-trim.jpg)

The close camera uses the same Godot garment geometry as the walk and run. Capture it with `godot --path godot/live --resolution 1728x864 res://blocks.tscn -- --blocks-test "$PWD/frames/MacroCCD" --details`. Use `--angles` in place of `--details` for the three-view comparison.

### Game meshes under studio lighting

[![Runtime geometry under Cycles lights showing the three-ply drawcords, concentric button rims, pocket stitches and ribbed belt](media/game-studio.jpg)](media/game-studio.jpg)

This comparison uses the fitted rest triangles and the runtime trim bindings from avatar A, without subdivision or additional modelled trim. Cycles supplies the studio lighting and fabric shaders. The game captures above show the shading in each renderer. Run `blender -b --factory-startup -P blender/examples/tailoring_macros.py -- --game` to repeat the comparison.

<details>
<summary>Original high-resolution tailoring studies and rear hood seam</summary>

[![Blender Cycles studies of the cord ends and eyelets, button placket, cargo welt and continuous dress belt](media/tailoring.jpg)](media/tailoring.jpg)

These reference renders use separate high-resolution curves for the stitching, cords and hardware. The game version uses indexed triangles that follow the garment. Its lined belt wraps around the entire waist, with two keepers and a buckle.

**Rear hood seam**

![Rear three-quarter view of the rounded crown and stitched centre seam](media/hood-rear.jpg)

</details>


## Blender gallery

Open the 3D Viewport, press **N** and select **Stitches — Atelier**. The workflow recordings use Blender 5.1. Click a GIF to open it at full size.

### Live pattern studio

#### Stitch planes

Select flat meshes in Object Mode and choose **Stitch selected planes**. You can also press **N** in the custom pattern view to create a rectangular panel. In **Sew**, click the two facing edges. Press **F** before the second click to reverse pairing. Press **J** once the edges meet, then **Space** to simulate. [Follow the illustrated exercise](../tutorials/12-stitch-planes.md).

Imported pieces use the original world placement and new cloth topology. The studio hides the sources in the current viewport and leaves their render visibility unchanged.

#### Measure interactive performance

Run `blender -b --factory-startup -P blender/examples/benchmark_studio.py` from the repository root. This [six-panel benchmark](../blender/examples/benchmark_studio.py) reports medians over 12 iterations after two warmups. The edit measurement includes triangulation, constraint generation and solver setup. The step measurement includes self-contact and excludes an avatar, the Blender viewport and drawing. These timings do not measure rendered FPS.

#### Fit a live block

In Object Mode, choose the rest-pose mesh under **Fit a live block → Avatar** and click **Hoodie**, **Jacket**, **Cargo trousers** or **Dress**. Use a metre-scale character facing negative Y with separated arms and legs. Starting a block creates a new patterned garment, settles it against the avatar and joins the seams. Initial fitting can take several seconds.

Press **A** to animate, **Space** to pause and **Esc** to keep the current mesh. To revise the cut, return to the rest pose, press **R**, move pattern points and press **L** to refit. Refit before painting custom pins or stamping artwork.

[![Four animated live blocks viewed from the front, side and back](media/live-blocks.gif)](media/live-blocks.gif)

**Jacket and cargo controls**

Choose **Jacket front** before fitting. **Button placket** adds a scaled 30 mm overlap, an underlap and six fasteners. Press **1–6** from hem to collar to release or refasten each one, then **K** to key the selected button. Each state is stored independently on the garment. Select **Zip** for a continuous closure.

Use **Left / Right** to move the zipper or expand the pocket openings by 10 percentage points. Hold **Shift** for one-point changes. Press **K** to key the value at the current frame. The garment stores these values under **Zip closed** or **Pocket opening** in Object Properties. Start the live solver at the rest pose and use **A** for playback. Leaving the studio preserves the current surface. The control keys alone do not bake the simulation.

The zip jacket has two separate front pieces with a moving pull. The zipper keeps the edges together below the slider and releases them above it. It stays connected at the bottom. The cargo pouches have a backing, an outer sheet and three gussets. Their top edge is open, and both pouches expand together. They follow the thigh fabric. The Blender pattern preview uses a printed belt. The game fitting room adds a separate belt mesh. A waist constraint follows the torso. Below the belt, the dress tracks the width of each hip independently and releases toward the hem, leaving room for a forward stride.

Open **Cargo pocket contents** before fitting cargo trousers. Select a mesh and mass for either side. The studio creates a linked miniature within a 6 mm reference radius so the source stays untouched. **1** and **2** remove or replace the left and right loads. Play the simulation to see the fabric stretch and recover. Each load sits in a constrained seat inside its pouch. Loose rigid bodies and automatic pickup are unsupported.

In Godot press **B** for the four-body fitting room, then **1–4** to switch outfits. **L** and **R** toggle the cargo test loads. The fitting room drives the four rest garments from Skeleton3D poses with live cloth offsets, pocket springs and a moving waist limit. [Connect your own animation](../godot/live/README.md#drive-a-fitted-outfit-from-your-own-animation). [Godot controls and prop API](../godot/live/README.md#four-body-fitting-room).

[Walk and run checks for the four live blocks](live-block-motion.csv) cover 97 frames for each of 16 garment and avatar combinations. The renders use the same welded vertices as the checks. The contrasting base layers are mannequin materials. The four builds are A (1.81 m, athletic male), B (1.68 m, medium female), C (1.87 m, fuller male) and D (1.60 m, fuller female). The hood rim uses the head profile. The dress uses a softer guide near the lower edge so individual folds can move between steps.

The checks compare each frame against the evaluated avatar and check nonadjacent garment triangles against one another. They sample vertex clearance using the nearest body face with a ray check for ambiguous negative signs. Clearance is a per-vertex indicator. It does not measure the minimum gap over the entire surface or guarantee continuous collision detection. The smallest cargo sample was 3.278 mm. The tests include the zipper pull and both pouches. The largest fastened tape gap was 0.74 mm. The pocket measurements are the minimum separation of each lip from its backing.

To repeat the longer motion test from the repository root, run the command below with body index 0, 1, 2 or 3. Results go into `artifacts`. This test runs separately from the default build.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_live_walk.py -- 0
```

#### Inspect fabric stretch

New kimono fits automatically relax tight shoulders. Press **Q** on a settled pattern to apply one relaxation pass before sculpting or painting controls. [Compare the cuts and check the fit](../tutorials/15-pattern-relaxation.md).

Press **H** in the live studio to compare stretch on the moving garment and its flat panels. The white marker locates the most stretched edge. **Shift H** changes the scale. [Read the legend and adjust a shoulder](../tutorials/14-stretch-map.md).

#### Fit and sculpt a live kimono

Choose **Fit a live block → Kimono + obi** with the avatar in its rest pose. Press **A** to animate. Use **S** in the studio to sculpt the cloth. The edits change spring rest lengths, preferred curvature and body clearance. [Watch the three-view simulation](media/kimono-physics.gif). Use **Esc → Sculpt live garment** for native brushes on the original object, then **Save live sculpt**. Choose **Sculpt garment copy** for a separate static sculpt with face sets. [Sculpt controls and limits](../tutorials/13-kimono-wrap.md#sculpt-the-live-garment). [Follow the fitting lesson and review the motion test](../tutorials/13-kimono-wrap.md).

#### Draft a hoodie manually

For separate sleeve panels, [watch an eight-plane hoodie come together](media/hoodie-planes.gif) and [follow the seam order and playback benchmark](../tutorials/12-stitch-planes.md#sew-an-eight-panel-hoodie-from-scratch).

[![Draw and sew a four-piece hoodie, paint the shoulders and hood, and run the live simulation on a walking character](media/blender-hoodie.gif)](media/blender-hoodie.gif)

The hoodie recording uses Blender 5.1 with scripted editor input, 27 mm particle spacing and a rigged mannequin. The front and back include the sleeves. Two additional panels form the hood. The recording is time-compressed. The following V-neck example shows the simpler two-piece workflow.

#### Joined hoodie in motion

[![Front, side and back views of a hooded top with printed emblems during walking and running](media/hoodie-walk-run.gif)](media/hoodie-walk-run.gif)

[Frame checks for the welded hoodie](hoodie-walk-run.csv) cover all 97 displayed frames at 20 fps, including settling and the walk-to-run transition. The 1,415-vertex mesh kept 2,748 triangles. The test found no intersections with the avatar or between nonadjacent garment triangles. The smallest signed vertex clearance was 5.037 mm. This measures vertices against the nearest body face and does not guarantee a 5 mm gap over entire triangles. The test covers this cut, avatar and motion at sampled frames.

#### Designing and printing

In Object Mode, set **Avatar** to an upright, front-facing mesh and choose **Open live pattern studio**. Use a character facing negative Y in a metre-scale scene. The recording uses 24 mm spacing. The left canvas and right viewport share one Blender area. Changes to the cut rebuild the 3D arrangement and restart the preview.

1. Choose **Draw** and press **M** for mirror mode. Start on the front centreline at the hem, trace one side up to the shoulder and finish on the centreline at the neck. Press **Enter**. Repeat on the back. **Backspace** removes the last point.
2. Drag corners with **Move** or drag an edge with **Curve** to set its quadratic Bézier control point. Mirror mode edits matching opposite corners and edges.
3. Click two points inside a piece with **Line**, **Dart** or **Pleat**. A line adds tension along the stroke. A dart tapers from the first click to the second. A pleat brings two parallel rows together. Use **[** and **]** to set intake before drawing. **U** or **Ctrl Z** undoes a design edit.
4. On the active piece, **G** rotates the grain arrow, **W** and **E** adjust warp and weft stiffness, and **D** changes the distance from the centre plane. Hold **Shift** to decrease values.
5. Use **Sew** to click an edge and hover over its partner. Check the guide lines, press **F** to flip if needed, then click to pair. Hover and press **X** to unpick. Sew both shoulders and all side segments.
6. Press **Space** to run or pause. Choose **Grab** and drag on the 3D fabric. **R** resets the drape. **Esc** leaves the current mesh in the scene. Select it and reopen the studio to revise the saved design from its flat arrangement.

#### Additional pieces, collision and brushes

- Choose **Draw** again to add a piece. Each pair occupies a new row. **+ / −** changes the pattern scale on screen. Draft within the numbered cell. There is no fixed panel count. Screen space and simulation cost limit practical counts.
- Pieces alternate between the two sides of the avatar. After closing a piece, press **V** to switch between front/back and side placement. Use the **arrow keys** to move it in its plane by 1 cm or **Shift** with an arrow for 10 cm. **D** and **Shift D** change depth. Use **Move** and click a corner to select an existing piece.
- For the hood, draw the two side profiles, turn each with **V**, then raise them beside the head. Pair the crown and back edges first. Join the lower edges to the neck. Leave the face opening unsewn.
- Allow the panels to settle with **Space** before playing motion. **P** paints pins that follow the animated surface. **C** adds local collision clearance. **B** raises shallow relief. Drag on the 3D fabric, hold **Shift** to erase and use **[ ]** for radius. Paint after finalizing the cut. Changing the panel layout clears brush data.
- **J** welds the settled seams into shared vertices and keeps the UV islands separate. **R** returns to separate pieces. **A** automatically joins sewn pieces before starting motion. If an edge is too far from its partner, settle it first or check its direction.
- **A** advances the Blender timeline along with cloth simulation. Press it again to hold the pose while the cloth settles. **Space** pauses the simulation. **Period** steps the solver. Start on the character's rest pose. Reopen saved patterns at the original starting pose.
- Self-contact uses vertex-to-triangle proximity. Avatar collision uses evaluated geometry and face intersection checks. Keep the avatar topology stable for motion tracking. The preview can still miss fast crossings, tightly folded layers and narrow features. The brushes affect the live solver and do not generate animation keys or engine constraints.

For printed artwork, open **Design stamp** in the sidebar before entering the studio. Choose **Load PNG, SVG or image** for packed artwork or leave the image empty for the mountain emblem. Set width, rotation and opacity. After finalizing the pattern and joining the seams, press **T** and click the surface in the 3D view. Repeat for additional prints. Orbit to print the back. Use Material Preview or Texture color in Solid shading to inspect the result.

Select **Fabric texture** before fitting a live block for a 2K or 4K packed base-colour map. SVG stamps use Blender’s SVG importer and rasterize filled shapes. Convert text and strokes to paths first. The importer crops to the drawing bounds. Use a transparent PNG for gradients, masks or filters. Prints share the fabric UVs and follow the simulation without extra geometry. The stamp is rasterized. Save a copy before printing and avoid changing the pattern layout afterward, since that can move the UVs. Use the multi-panel board below for a separate Blender Cloth workflow.

### Design from flat patterns

Start with **Freeform patterns** in the Stitches — Atelier sidebar. For a first test, draw a front and back with separate edges for the shoulders, neckline, armholes and side seams.

1. In front view, choose **Draw outline**, click the corners and press **Enter**. Set **Spacing** and choose **Fill outline**. Repeat for the back. Each piece needs its own outline.
2. Move the filled panels in front of and behind the avatar. Select both and choose **Assemble selected panels**.
3. Click **Open flat pattern board**. The original cutting lines appear to the right of the assembled mesh in the same viewport. Zoom out to see both.
4. Select one shoulder edge and Shift-select its partner. Click **Sew**. Blender reports both lengths and marks the stitched edges red with seam overlays enabled. Repeat for the other shoulder and side seams. Leave the neck, armholes and hem open.
5. For a curved section, select two continuous runs of edges. Use **Sew flipped** to reverse the pairing or **Unpick** to remove the links between the selected runs. Unequal lengths can gather the longer side.
6. Move outline points in front view and click **Update 3D**. This rewinds the scene and keeps the sewing links. Choose **Return to garment** and play from frame 1 to see the new drape.

The board uses Blender mesh editing. Keep the original vertex count and connectivity when revising a piece. Recut it for new corners or a different mesh density. Free any cloth bake before editing. The board currently works with assembled custom panels. The preset workflow below is separate.

### Fit a jacket

[![Select an open jacket, fit it to a character, attach two chest pockets, add five sewn buttons and run Blender Cloth](media/blender-character.gif)](media/blender-character.gif)

1. At frame 1, choose the body mesh under **Avatar**. Set **Cut** to **Open jacket** and click **Auto fit to avatar**.
2. With the fitted jacket selected, click **Attach tailored pockets**. Reselect the jacket before adding buttons.
3. In **Buttons, cuffs & ties**, choose **Sewn button** and **On selected garment**. Enable **Follow cloth** and **Fasten across opening**.
4. Set the row dimensions, then click **Add sewn button**. Under **Cloth closures**, click **Rig buttons** and play from frame 1.

<details>
<summary>Jacket settings from the recording</summary>

| Setting | Value |
| --- | --- |
| Ease | 10 cm |
| Fitted hem below waist | 13 cm |
| Sleeve length | 54 cm |
| Button diameter | 21 mm |
| Count and spacing | 5 buttons, 77 mm apart |
| First button below shoulder | 13 cm |
| Row and inset | Automatic, 14 mm from the edge |
| Jacket Shrinkwrap offset | 14 mm |

The recording uses a fitted undershirt with cloth simulation disabled. A second Shrinkwrap modifier on its upper chest and shoulders uses **Above Surface** with a 2 mm offset. Only the jacket runs the cloth simulation.

The thin lines between open panels represent fastening links. If the row extends beyond the opening, reduce the count or spacing. See [Buttons, cuffs and ties](blender-guide.md#buttons-cuffs--ties) for custom hardware.

</details>

### Edit a measured draft

1. Select an upright A- or T-pose body facing negative Y. Set **Avatar** in **Preset blocks**, pick **Hoodie**, set your sleeve length and ease, and choose **Draft for avatar**. The measured pieces appear beside the character.
2. In front view, press **Tab** and select **Left hood** in the sidebar. The curved outer edge frames the face. The inner edges join at the crown. To lengthen the hood, move the upper rows along Z with proportional editing limited to connected vertices. Repeat on **Right hood**. The two edges share sewn vertices, so their offsets are averaged.
3. Subdivide the cuffs and shorten both sleeves. Return to Object Mode with the flat mesh selected and choose **Sew and simulate**. Play from frame 1. **Edit flat pieces** reopens the pattern and hides the previous result. Sewing another revision creates a fresh object.
4. Check the shoulders, cuffs and neckline in motion, then pause before **Make game copy**. The [live editing recording](media/hoodie-live-cut.gif) uses scripted input and time-compressed playback. The [earlier hood study](media/hoodie-panels.gif) shows the previous fitting interface.

All 13 preset blocks have named, disconnected pieces. T-shirts and sleeved dresses add two sleeves. An open jacket has two front panels, a back and two sleeves. Cargo trousers use two pelvic panels and a wraparound piece for each leg. Skirts and sleeveless blocks have a front and back. Optional pockets, closures and trim are separate additions.

The initial grid sets the starting density. In new drafts you can add and remove vertices, cut holes, subdivide and extend fabric in the XZ plane. Geometry Nodes updates the preview directly from the flat mesh. Keep its named attributes. **Pair edges** connects two boundary chains when you sew. **Unpick** releases the selected seam. See [editing on an avatar](../tutorials/08-live-cut.md) and [custom panels and seams](../tutorials/09-seams.md).

Changes to the flat mesh update the placement preview. Welding, pressure and cloth playback run on a separate sewn copy. Drafts saved with the older interface retain the original vertex order requirement. To use the live tools, start a new draft.

### Room textiles

Start in Object Mode. Use **Curtain** for a supported header, **Cushion** for a pressurized closed shell and **Throw** for a loose cloth. The 3D cursor places the preview. [Curtain setup](../tutorials/10-curtains.md) · [Cushions and throws](../tutorials/11-cushions.md)

### Draft a dress

[![Blender viewport showing flat dress panels, simulated drape and the triangulated game mesh](media/blender-interface.gif)](media/blender-interface.gif)

Choose **Sleeved dress** and click **Draft panels**. The front and back sit in the middle with a sleeve on each side. In front view, select a sleeve’s bottom row in Edit Mode and scale it along X about its median to change the cuff width. Move it along Z to change the length. Subdivide the cuff for more control if needed. Return to Object Mode and click **Sew and simulate**. Play from frame 1 and pause when the fabric settles. **Make game copy** creates a triangulated mesh.

For a custom design, start with [your own pattern](blender-guide.md#make-your-own). For a rigged character or an animated export, see [automatic fitting](blender-guide.md#automatic-fit) and [game export](blender-guide.md#game-export).

<details>
<summary>Garment and accessory examples</summary>

New tees, hoodies and jackets have a shaped waist and tapered sleeves. Adjust **Ease (cm)** for room around the body, or enable **Relaxed cut** before drafting for a boxier silhouette.

![A striped tee, rust dress and plaid skirt hanging on wooden hangers](media/collection.jpg)

| Neckline and stitching | Belts and jewellery |
| :---: | :---: |
| ![Close-up of a bound navy neckline, stitching and woven label](media/neckline.jpg) | ![Leather belt with brass buckle, bracelets, rings and earrings](media/accessories.jpg) |

</details>

### Animated closures

Watch the jacket fasten from the hem to the collar, then open in reverse. The close-up follows the same six buttons through the Blender cloth simulation. The counter advances when each button is fully fastened.

![A teal jacket buttons up and opens again, with a synchronized close-up of the sewn buttons and a live fastener count](media/buttons.gif)

To animate your own row, choose **Automatic** when placing the buttons, then **Rig buttons**. Key each button independently. The sewn panel slides underneath the opposite facing. The button head rises above the facing, leaving the thread post anchored to the lower panel. The animated rig sets the overlap from the button inset and diameter, with separate depth targets for the two layers. A centre-only row and an unrigged sewing spring do not add this overlap. Choose **Left** or **Right** to keep an intentional offset. For older garments, recreate the row and motion controls on the editable source to use the new placement.

<details>
<summary>Compare individual buttons with a continuous zipper</summary>

The left jacket uses one control for zipper travel. The right jacket uses a separate keyframe channel for each button.

![Two fitted jackets demonstrate zipper travel and individually animated buttons](media/closures.gif)

</details>

### Footwear

![Court trainer, boot and loafer above a strap sandal, pool slide and ribbed sock](media/footwear.jpg)

Open **Stitches — Atelier > Footwear** in the 3D Viewport sidebar. Choose the full body mesh in **Avatar**. Use a standing rest pose with separate feet, local Z up and the toes pointing towards local −Y. The fitter reads the base mesh in metres. Apply any shape changes you want included in that base first.

If the avatar already has an armature and deform weights, pick a design to fit and bind both feet. Otherwise use **Create lower-body rig** first. This adds a pelvis, thigh, shin and foot bones and weights to the avatar. It leaves upper-body articulation to your character rig. Press **F9** after generating footwear to change clearance, colours and construction details.

<details>
<summary>Footwear animation, sizing and fit checks</summary>

![Blender plugin footwear fitted to two moving avatars, with front, side and back views](media/blender-footwear.gif)

The Blender extension generated and rigged all six pairs in this Cycles animation.

![Two characters running in fitted lace-up boots, with front, side and rear views and enlarged details](media/footwear-motion.jpg)

The Blender build checks both feet of two characters in all six styles at 22 walk and 13 run poses. It tests each shoe against the complete body mesh and its mate. Check new poses, additional clothing layers and custom rigs separately. Soles extend below the bare foot. Adjust floor contact in your animation or foot IK to account for the added height.

To create standalone footwear, clear **Avatar** and place the 3D cursor on the floor between the ankles.

- Choose a pair, left foot or right foot. For a single foot the cursor marks the ankle centre.
- Set length, width, ankle spacing and sole thickness in millimetres. Trainers and boots have adjustable lace rows. Socks have an adjustable cuff height.
- Change the upper, panel and thread colours. Each foot is a separate editable mesh with UVs and material slots.

To reproduce the footage, run `blender -b --factory-startup --python-exit-code 1 -P blender/examples/footwear_motion.py -- --render` followed by `python tools/media/footwork.py` with FFmpeg on PATH. The video is written to `artifacts/motion/footwear.mp4`.

</details>

## Godot live cloth

Run the Godot project with **F5**. Press **G** for walking and running, **1–3** for the front, side and back views, and **Space** to pause. Press **Tab** for the separate [footwear studio](../godot/live/README.md#footwear-studio), then **1–6** to switch styles.

Press **B** for the [new fitting room gallery](#fitting-room). The separate footwear and motion scenes below use the earlier garment models.

<details>
<summary>Footwear, legacy walk cycles and additional motion tests</summary>

![Four live outfits walking and running with layered footwear, from front, side and back](media/live-walk.gif)

The walk and run cycles combine sampled poses with live secondary motion. See the [locomotion notes](../godot/live/README.md#walking-and-running) for the test scope and capture commands.


![Godot footwear studio with both runners and enlarged foot details](media/godot-footwear.jpg)

Watch the hoodie, zip jacket, cargo trousers and sleeved dress through a jump, crouch and turn. The demo calculates cloth motion at runtime from a single rest pose.

![Front view of four outfits moving through the live cloth demo](media/live-cloth.gif)

| Jump · side view | Crouch · rear view |
| :---: | :---: |
| ![Four characters airborne in profile](media/jump.jpg) | ![Rear view of the four outfits as the characters crouch](media/crouch.jpg) |

**Landing comparison**

The views below show the same landing at simulation step 68, counting from zero. The cargo pocket and backing fabric now move together under the impact.

**Front**

![Front view of the four fitted outfits on landing](media/landing-front.jpg)

**Side**

![Side view of the waistbands, cargo pockets and dress on landing](media/landing-side.jpg)

**Back**

![Rear view of the hood, jacket hem, trousers and dress on landing](media/landing-back.jpg)

Run `python godot/tools/audit_all.py` to repeat the [frame-by-frame intersection checks](../godot/live/README.md#test-scope) on all four outfits and their accessories.



Use **F** to toggle a crosswind in the live cloth scene.

</details>

## Rigid attachments and export

**Shoulder pads and armour** · At the first simulation frame, choose an independently animated object under **Armour and rigid attachments**. Select the cloth mesh, enter Edit Mode, select the seam vertices and use **Attach selected vertices**. Repeat with a different selection for the other shoulder. Play from the start. Each target drives its pins before Cloth, even on a skinned garment. **Detach all rigid pins** restores the original pin group. Clear any baked cache first. Use a separate Collision modifier for contact with the rest of the plate.

**Game export** · Leave **Include runtime cloth** off for an evaluated mesh, optionally with a baked morph clip in GLB or FBX. Turn it on to write the current visual mesh plus an editable simulation mesh (`.stc`) and binding data (`.skin.json`) for each visible Cloth object. Bake and runtime simulation are mutually exclusive. The sidecars require a [compatible runtime](../runtime/README.md). GLB, FBX and OBJ readers alone only load the visual mesh.

### Unity and Unreal Engine

Select a garment in Blender and open **Stitches — Atelier → Game export**. Choose **Unity • FBX** or **Unreal Engine • FBX**. Each export creates a new folder with an FBX, `atelier.json` and `IMPORT.txt`. Repeated exports leave earlier packages intact.

- For a snapshot, leave **Keep armature** off. To export an existing weighted mesh, turn it on and keep the armature visible. Enable **Include joint animation** for the scene range. Check the manifest for trim that still needs bone attachments.
- With **Include runtime cloth**, Unity packages put sidecars under `Assets/StreamingAssets`. Unreal packages put them under `Content`. Use the [runtime adapters](../runtime/README.md) for those files. Neither preset automatically creates native cloth components.
- Merge the Unity package's `Assets` folder into a project. Check [Unity's Model import settings](https://docs.unity3d.com/6000.0/Documentation/Manual/FBXImporter-Model.html) for unit conversion and blend shapes. For Unreal import the FBX from `Import` using [Convert Scene and Convert Scene Unit](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-import-options-reference-in-unreal-engine).

The [round-trip test](../blender/tests/test_exchange.py) checks static and skinned exports in Blender. The [dress example](../blender/examples/export_dress.py) packages a textured dress and its attached trim. Editor-side compatibility remains unverified.

### Cascadeur exchange

1. Select the skinned garments and optional body mesh sharing one visible armature. In **Cascadeur • FBX**, use **Export selection for Cascadeur**. Enable **Include scene range** for joint motion.
2. In Cascadeur, import the FBX with the Scene preset. Keep the bind pose, bone names, hierarchy and units consistent. See [Blender export](https://cascadeur.com/help/getting_started/import_fbxdae/import_from_blender) and [FBX import presets](https://cascadeur.com/help/getting_started/import_fbxdae).
3. Export FBX from Cascadeur. **Import Cascadeur FBX** adds the returned rig and meshes. To reuse the original Blender cloth, activate its rig or garment and enable **Apply motion to active rig** in the file browser. The previous action is retained. Clear old simulation caches and replay from the start.

The exchange carries skinned geometry and joint animation. Blender cloth, rigid constraints, control rigs and native Cascadeur projects stay in the authoring applications. Motion transfer assumes identical rest axes and checks names and parents. Re-target differing rigs separately. The automated test runs an FBX round trip in Blender.

## Live cloth in Godot, raylib, SDL2 and SDL3

Press **B** in the [Godot project](../godot/live/README.md) for the four-body fitting room. The [native clients](../tools/LIVE.md) run their own physics from the same rest meshes. All four paths calculate body contact and cloth self-contact each step. Jacket fasteners use a separate seating constraint.

Run from the repository or extracted archive root with Python 3.11 or newer. The clients load the four rest meshes and fabric maps in `godot/live`. They run a shared Python solver locally without launching Godot or reading recorded poses. SDL needs a desktop OpenGL compatibility context and a matching shared library. Substitute the installed library paths below.

```powershell
python -m pip install -r tools/requirements-live.txt
python tools/live_gallery.py raylib
python tools/live_gallery.py SDL2 --library C:/SDL2/SDL2.dll
python tools/live_gallery.py SDL3 --library C:/SDL3/SDL3.dll
```

Each window cycles through HOODIE, JACKET, CARGO and DRESS. Use `--outfit JACKET` to isolate a cut. Add `--capture frames/run` for MP4 and geometry dumps with FFmpeg on PATH. Add `--angles` to capture three close views of avatar A instead. Use `python tools/live_gallery.py test --capture frames/test` for headless geometry. In a source checkout, audit it with `blender -b --factory-startup --python-exit-code 1 -P godot/tools/check_blocks.py -- frames/test`.

To drive a different animation, instantiate `live_cloth.Actor(index)` from the tools directory, call `reset(cut)` on a cut change and supply `step(cut, seconds, pose)` at 50 ms intervals. For the dress, pass `dt=1/60` or `dt=1/120` and supply a new pose at each matching time. The returned arrays contain body vertices, clothing vertices and load centres. Pose is a NumPy array shaped (13,4,4) of global pose times inverse bind transforms in metres, Y up. Use pelvis, spine, neck, then thigh, knee, ankle, shoulder and elbow for each side in fitting-room order. Keep the corresponding rest rig and proportions.

### Collision and performance

The Windows x64 fitting room uses a shared C++ kernel for continuous vertex-to-triangle and edge-to-edge tests against moving body and cloth geometry. The solver checks moving segments over the entire step using a bound on relative speed. The belt and other decorative meshes follow the solved cloth. Button seating has a separate constraint. The solver assumes linear vertex paths between poses. Grazing or simultaneous contacts, pre-existing intersections and motion outside that approximation can still clip. The dress uses nearest-surface body constraints and two-sided cloth contacts at 160 Hz, with continuous edge tests within those substeps. Without a compatible library the fallback uses discrete contacts. See [kernel build instructions](../tools/LIVE.md).

#### Dress physics at 60 and 120 Hz

Use `--physics-hz 60` or `--physics-hz 120` with the dress. In Godot launch `godot --path godot/live res://blocks.tscn -- --cut DRESS --solo --physics-hz 120`. For the Python clients try `python tools/live_gallery.py raylib --outfit DRESS --solo --physics-hz 120`. Omit `--solo` for four bodies.

Each update samples a new pose. The native solver takes three substeps at 60 Hz and two at 120 Hz, retaining nine constraint passes and continuous edge checks each time. The fixed timestep determines simulated time. Hardware and scene load determine how quickly those poses are solved. [Measure your frame budget](../tutorials/06-runtime.md) or [audit the saved poses](../tools/LIVE.md#high-rate-dress-simulation).

![Godot dress stress test at 120 Hz with measured physics throughput, front, side and back](media/dress-120.gif)

**Physics FPS / missed deadlines** on a Windows RTX 3060 machine. Each cell combines a walk-to-run sequence and a turn, crouch and jump. At 60 Hz each actor has 383 updates with a 16.67 ms budget. At 120 Hz there are 764 updates with an 8.33 ms budget. A four-actor update finishes when all four solves finish. Counts include posing, skinning and belt fitting. Drawing and recording run separately.

| Engine | Solo at 60 Hz | Solo at 120 Hz | Four at 60 Hz | Four at 120 Hz |
|---|---:|---:|---:|---:|
| Godot | 110.3 / 0 | 146.1 / 19 | 70.8 / 18 | 88.3 / 764 |
| raylib | 124.2 / 0 | 177.2 / 0 | 66.6 / 38 | 84.2 / 764 |
| SDL2 | 125.1 / 0 | 173.9 / 0 | 64.4 / 74 | 84.0 / 764 |
| SDL3 | 125.3 / 0 | 174.5 / 0 | 67.9 / 19 | 82.9 / 764 |

The GIF samples a half-speed replay of the 120 Hz stress sequence. Its overlay shows averages for that motion alone. The [benchmark instructions](../tutorials/06-runtime.md) explain how to collect per-frame data.

Across 18,352 character frames, the geometry checks found no dress/body crossings, nonadjacent dress self-intersections, trim/body crossings or belt/dress crossings. Minimum sampled signed vertex clearance was 6.08 mm. The SDL2 and SDL3 body and fabric arrays matched the audited raylib arrays byte for byte. These checks cover the sampled test motions. They cannot rule out contact between samples or on a different character.

#### Dress throughput and display speed at the default 20 Hz

The benchmark runs four bodies with front, side and back views on an RTX 3060 under Windows. Godot uses a 1728 × 864 viewport and the native clients use 1600 × 800. The solver still runs eight substeps and nine constraint passes per substep. On Windows the shared library uses OpenCL for swept edge candidates when available. The CPU resolves contacts and can perform the entire search on its own.

**New poses/s** measures one new simulated result per rendered frame with no frame cap. **Display FPS** uses a separate presentation loop. It redraws the latest completed mesh while the simulation targets 20 new poses per second. These are application timings from warmed-up runs, excluding video encoding. The figures combine 97 walk/run poses and 32 extreme-motion poses per avatar.

| Runtime | New poses/s | Mean / p95 ms | Uncapped display FPS | 60 cap | 120 cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot | 22.51 | 44.43 / 50.32 | 438.35 | 60.47 | 112.33 |
| raylib | 28.68 | 34.87 / 38.98 | 128.44 | 58.29 | 105.41 |
| SDL2 | 29.88 | 33.47 / 37.82 | 138.53 | 60.00 | 120.00 |
| SDL3 | 29.52 | 33.87 / 37.69 | 120.36 | 60.00 | 118.95 |

Nine Godot frames and two raylib frames exceeded the 50 ms target. Both raylib spikes occurred on the first frame of a sequence. All 2,064 sampled garment meshes matched the previous solver output byte for byte. No body, self, trim-to-body or belt-to-dress intersections were detected at those frames.

![Godot dress benchmark replay with frame timings and front, side and back views](media/dress-fps.gif)

The [benchmark replay encoder](../tools/media/dress_fps.py) combines captures with the corresponding per-frame measurements from separate timing runs. The GIF above is downsampled. See [Godot timing](../godot/live/README.md#dress-timing) and [native timing](../tools/LIVE.md#display-and-physics-benchmarks) to repeat these runs.

<details>
<summary>Earlier dress, hoodie, jacket and cargo benchmarks</summary>

The target is one physics step every **50 ms**. This local Windows test used an RTX 3060, four bodies, three views each and a 1600 × 800 window. Times include simulation and drawing, with capture and frame pacing disabled. Each cell gives the mean and 95th percentile in milliseconds across 95 updates after two warm-up steps. These are measurements of the fitting room on one machine.

| Runtime | Hoodie | Jacket | Cargo | Dress |
| --- | ---: | ---: | ---: | ---: |
| Godot | 36.1 / 42.3 | 30.3 / 33.1 | 41.7 / 49.2 | 117.2 / 128.6 |
| raylib | 33.5 / 36.5 | 30.7 / 33.7 | 41.8 / 47.9 | 115.8 / 128.0 |
| SDL2 | 31.6 / 35.0 | 31.0 / 34.9 | 41.5 / 50.5 | 117.6 / 133.8 |
| SDL3 | 31.5 / 33.9 | 31.6 / 34.9 | 42.5 / 51.3 | 116.0 / 129.7 |

Before the broad phase and scheduling changes, the gravity-driven dress exceeded the 50 ms target with four bodies. Recordings play at the simulation clock rate of 20 frames per second. The other columns show the earlier garment benchmarks. The jacket timing precedes the final 40 triangles added to close the pocket and placket ends.

</details>

Use `--bench` with the native commands above or run `godot --path godot/live --resolution 1600x800 res://blocks.tscn -- --bench`. The GIFs are downsampled for the README. The [gallery encoder](../tools/media/fitting_room.py) documents the capture folders and generates the stills, videos and GIFs.

### Reproduce the geometry checks

The test matrix includes 97 walk and run steps and 32 stress steps for each of 16 combinations per runtime. The three native clients share a solver. Their body, garment and pocket-load coordinates matched byte for byte, so one independent Blender audit covered those three runs. The Godot geometry was checked separately. Across 8,256 garment frames, the audits found no sampled body crossings, non-neighbour cloth intersections, trim-to-body crossings or belt-to-dress intersections. The smallest sampled vertex clearance was 0.1542 mm.

- `godot/tools/check_blocks.py` checks garment triangles against the body and non-neighbour garment triangles. It also checks both pocket loads.
- `godot/tools/check_trim.py` checks the attached details against the body and the entire belt against the dress.
- [Godot commands](../godot/live/README.md#stress-motion) and [native commands](../tools/LIVE.md#stress-motion) describe the 32-step run. The audits check sampled poses. They do not certify every instant of an arbitrary animation.

The [static comparison tool](../tools/native_gallery.py) remains available for rendering saved audit frames. For studio close-ups, run `blender -b --factory-startup -P blender/examples/tailoring_macros.py` from the source root. These Cycles studies add high-resolution thread, trim and hardware geometry for close inspection.

## Local build

Run these commands from the repository root with Python 3.11 or newer. Install only the application needed for your target. Put its executable on PATH as `blender` or `godot`, or set `BLENDER` or `GODOT` to its absolute path.

| Command | Required applications | Output in `artifacts/` |
| --- | --- | --- |
| `python build.py native` | Python | Native client sources and rest assets ZIP |
| `python build.py blender` | Blender 5.1.2 | Blender extension ZIP |
| `python build.py godot` | Godot 4.5.1 | Live cloth project ZIP |
| `python build.py` | Both | Blender, Godot and native ZIPs after all checks pass |

## Source layout

| Directory | Contents |
| --- | --- |
| [blender/stitch](../blender/stitch) | Installable extension and shared version manifest |
| [blender/tests](../blender/tests) | Blender tests, including the packaged wardrobe check |
| [blender/examples](../blender/examples) and [blender/assets](../blender/assets) | Example scenes, mannequin and body morphs |
| [blender/pipeline](../blender/pipeline) | Motion sampling, fitting, export and verification scripts |
| [godot/live](../godot/live) | Current standalone Godot project and rest meshes |
| [godot/playback](../godot/playback) | Archived playback project requiring local GLB exports |
| [godot/tools](../godot/tools) | Rest data generation and playback verification and packaging |
| [tools/media](../tools/media) | Preview encoders |
| [runtime](../runtime) | Earlier cross-engine adapters and sample data |

Run example scripts from the repository root so they can find local scenes and caches. For example, run `blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_stitch.py`. Archived tests may require earlier builds or generated scenes.

## Repository workflow and releases

The repository owner handles all Git commits and pushes. Coding agents leave their edits unstaged for review and follow [AGENTS.md](../AGENTS.md).

[GitHub Actions](../.github/workflows/build.yml) builds three archives and tests Blender and Godot on pushes, pull requests and manual runs. After a successful build on a push to `main` or a manual run on `main`, the workflow publishes the Blender and Godot ZIPs under the version in the [Blender manifest](../blender/stitch/blender_manifest.toml). Existing releases stay unchanged. To publish updated files, the owner must bump the manifest version before pushing.

Downloads from the Actions page include an extra outer ZIP. Extract it once to get the same package provided directly on the Releases page.

## License and example assets

The Blender extension is [GPL-3.0-or-later](../LICENSE). Game engine integrations are [MIT](../LICENSE-MIT). You choose the license for your original output. See [licensing details](../LICENSING.md). The MakeHuman base mesh and morphs retain their CC0 notices.

The [live Godot demo](../godot/live/README.md) uses the four rest meshes in `godot/live/`. The older [Godot playback project](../godot/playback/README.md) requires local GLB exports in `godot/playback/outfits/`.

Generated scenes, videos, archives, exports and test reports mentioned below are local build outputs. Keep optional distribution bundles in `artifacts/`. Leave intermediate files at the paths expected by the build scripts.

[Previous fitting and export studies](previous-studies.md)
