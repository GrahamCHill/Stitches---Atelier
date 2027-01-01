# 13 · Sew a diagonal kimono wrap

## Fit the live kimono without pins

New kimono fits automatically relax tight shoulders. Press **Q** on a settled pattern to apply one relaxation pass before sculpting or painting controls. [Compare the cuts and check the fit](15-pattern-relaxation.md).

[![The same simulated kimono walking and running from the front, side and back](../docs/media/kimono-motion.gif)](../docs/media/kimono-motion.gif)

1. Start on the rest frame of a rigged character in A-pose. In **Stitches — Atelier → Fit a live block**, select the body mesh as **Avatar** and choose **Kimono + obi**. This live pattern is separate from the older wardrobe generator.
2. Press **A** to play the timeline. The four panels have wide sleeves, a diagonal crossover and a folded, gold-edged collar. The red sash gathers the waist and resists sliding between the fronts. No pin brush is required.
3. To adjust the fit, press **Esc** and select the finished garment. Change **Obi tension (refit)** in the sidebar. A value of 1 gives full tension. At 0 the coupling springs and sash friction release. Return the avatar to its rest frame and reopen **Open live pattern studio** to refit. This is a fit setting, not an animated tying control.
4. For pattern changes, press **R** to open the cut. Move the existing corners or curve the edges. Keep all four panels, eight corners per panel and both front edges across the waist. Press **L** to restore the fitted collar and obi after edits.

The collar is part of the garment mesh. The obi uses tension constraints and waist friction, with a separate band surface fitted around the moving cloth. It does not simulate tying a loose sash. Use the native preview build and a body with fixed mesh topology for the motion example.

### Sculpt the live garment

[![Brush strokes on the kimono followed by the simulated walk and run from three angles](../docs/media/kimono-physics.gif)](../docs/media/kimono-physics.gif)

**In the live studio**, press **S** and drag on the 3D garment. Use **[** and **]** to change the brush radius, **Ctrl** while dragging to indent or **Shift** to erase. Try a 35 mm brush. Draw a short diagonal fold from either side of the chest towards the shoulder. Select **Grab** when finished and press **A** to animate. Press **Esc** and save the Blender file to keep the garment and its edits.

**With Blender's sculpt brushes**, press **Esc** to leave the studio. Select the original garment in Object Mode and choose **Sculpt live garment**. Use **Draw**, **Grab** or **Smooth**, then choose **Save live sculpt** in the Atelier sidebar. Return to the rest frame and reopen the live studio on the same object. **Discard sculpt changes** cancels the current session. **Clear live sculpt** removes the stored layer.

Keep vertex order and face connectivity unchanged. Avoid remeshing, dynamic topology and subdivision during live sculpting. If a new pattern cut no longer matches the saved surface, playback suspends the layer. Restore the original topology or clear the sculpt to start again.

Brush strokes change the cloth particles, spring rest lengths, preferred curvature and local clearance from the avatar. The solver moves both current and previous particle positions so a stroke does not impart a sudden velocity. The collar and trim transfer their edits to supporting cloth particles. They are not separate simulated solids. A deep indent can still intersect another layer. Check the fit after editing.

The GIF starts with scripted brush strokes in Blender’s live studio. The test saves the same garment through Blender Sculpt Mode and reopens the studio. A procedural stride drives the avatar and two fresh simulations run side by side, with and without the edit. The test verifies that the edited rest lengths, collision margins and motion change. Only the rendering step reads the resulting meshes so all cameras show identical states.

The [frame report](kimono-physics-audit.csv) covers 17 setup frames, 33 walking, 14 in transition and 39 running on one avatar. All six intersection counts stayed at zero and the front panels overlapped by at least 202 mm at the sash. This checks sampled poses, excludes self-pairs sharing vertices and cannot rule out contact between frames. The [older offset demonstration](../docs/media/kimono-sculpt.gif) and [its measurements](kimono-sculpt-audit.csv) document the earlier replay method.

To repeat the physics test in a disposable Blender session, compile the native preview first. The first command clears the factory scene, sculpts, reopens the studio, audits playback and exits. Check `frames/sculpt-motion/audit.csv` and the console before rendering.

```sh
blender --factory-startup --enable-event-simulate -p 60 60 1480 1040 -P blender/examples/sculpt_motion.py
blender --factory-startup -b --python-exit-code 1 -P blender/examples/render_kimono.py -- --sculpt
```

### Sculpt a separate static pose

Pause on a frame you like, press **Esc**, select the garment in Object Mode and click **Sculpt garment copy**. Blender opens the evaluated mesh in Sculpt Mode. If no face sets exist, the command creates them from material slots so you can isolate the collar, braid, sash or cloth. Try **Grab** for the silhouette and **Smooth** for lumpy folds.

The sculpt copy is a static snapshot. Its edits do not feed back into simulation. The source stays hidden in the current view layer. Reveal it in the Outliner to edit the pattern again. Before rendering, disable the unwanted object's camera icon in the Outliner because viewport hiding does not change render visibility.

### Motion test

The [audit script](../blender/examples/kimono_motion.py) tests the full mesh in Blender. The [per-frame results](kimono-audit.csv) cover 103 frames on one 1.81 m rig, including 17 frames moving into stride, 33 walking, 14 transitioning and 39 running. The GIF shows frames 18–103 at 20 FPS, with three views of the same vertex positions.

The reference run used Blender 5.1.2 on Windows, native preview, full tension, 2,687 garment vertices and 5,100 triangles. It detected zero triangle intersections between the character and garment, between the obi and fabric, or between non-adjacent triangles of the garment. A second check cast rays every 2 mm across the moving sash midline. The left front stayed above the right for a continuous span of at least **202 mm** in every frame. The test samples each frame and excludes self-pairs sharing vertices. It does not test the intervals between frames, other body shapes or sculpted copies.

From the repository root, compile the [native preview](12-stitch-planes.md#measure-interactive-playback), then run the audit in a fresh process.

```sh
blender --factory-startup -b --python-exit-code 1 -P blender/examples/kimono_motion.py
blender --factory-startup -b --python-exit-code 1 -P blender/examples/render_kimono.py
```

The second command renders frames 18–103 as three-view PNGs in `frames/kimotion` using the saved audit meshes.

## Draft the four-panel base by hand

This separate exercise shows the original pin-assisted construction before adding the fitted collar and sash. Use **Kimono + obi** above for the unpinned version.

Make a short kimono-style jacket with wide sleeves and a **left-over-right** front. In front view, the wearer's left is on your right. Follow the teal edge from the neck across the chest to the opposite hip. The indigo panel continues underneath.

[![Four flat panels become a diagonal wrap in Blender’s live pattern studio](../docs/media/kimono-wrap.gif)](../docs/media/kimono-wrap.gif)

The recording uses scripted input in Blender 5.1.2, contrasting materials and edited timing. The colours identify the panels. They have no effect on the cloth solver. The example uses integrated sleeves and waist pins, with no separate collar or obi.

## 1. Draw the four panels

Set **Avatar** to an A-pose mesh, choose **28 mm** spacing and open **Live pattern studio** with no existing garment selected. Leave **Mirror** off. Use **Draw**, click the corners of each piece and press **Enter**. Choose **Draw** again for the next piece.

The studio alternates front and back placement. Draw in this order.

| Slot | Piece | Shape | Depth |
|---|---|---|---|
| 01 | Wearer's right front, indigo | Run the neckline diagonally past the centre, then vertically down to the hem | 14 cm |
| 02 | Wearer's right back | Copy the sleeve and side outline. Use a shallow neck and straight centre back | 19 cm |
| 03 | Wearer's left front, teal | Reverse the first outline horizontally so its diagonal crosses the other way | 18 cm |
| 04 | Wearer's left back | Reverse the second outline horizontally | 19 cm |

After each front, choose **Move** and click once inside its panel without dragging. Check the highlighted slot number. **Shift + D** reduces depth by 1 cm and **D** increases it by 1 cm. Starting at 19 cm, reduce the first front five times and the second front once. Orbit the 3D view to check that the teal layer starts farther from the body.

### Copy the example proportions

For the 1.81 m mannequin, each square on the drafting grid is 5 cm. Start with the following points for the left front, in centimetres relative to the centre of its own grid. Positive X goes right and positive height goes up.

| Corner | X | Height |
|---|---:|---:|
| Outside hem | 23.7 | −49 |
| Underarm | 22.2 | −5.4 |
| Lower cuff | 36 | −28.9 |
| Upper cuff | 50.3 | −6.8 |
| Shoulder | 23.5 | 22.4 |
| Neck | 9.1 | 26 |
| Opposite waist | −11.4 | −6.6 |
| Inside hem | −11.4 | −49 |

For the back, replace the last two points with **(0, 24.2)** and **(0, −49)**. For the wearer's right pieces, reverse the sign of every X value and trace the corners in reverse order. The two fronts extend 11.4 cm past the centre each, giving 22.8 cm of flat overlap. Adjust the width and depth to your avatar before sewing.

## 2. Sew nine edge pairs

1. Choose **Sew**. Click the straight centre-back edges of **02** and **04**.
2. On **01** and **02**, pair the neck-to-shoulder edges, then the upper sleeve edges, the lower sleeve edges and the side edges from underarm to hem.
3. Repeat those four pairs on **03** and **04**. Check the guide lines before the second click. Press **F** if the ends are reversed.

Leave the cuffs, bottom hem, neckline and both crossing front edges free. Sewing the diagonals together would close the opening along the chest.

## 3. Hold the crossover and drape

1. Return to front view. **Before starting simulation**, press **P**. Enlarge the brush with **]** to about 8.5 cm. Dab twice at waist height, about 7.5 cm either side of the centre. The brush reaches through the outer front to the nearby inner layer. Check for orange pin marks across the overlap.
2. Switch to **Grab** and press **Space**. Let the shoulders and sides draw together, then pause with **Space**. Press **J** to join the sewn edges.
3. Press **P** again. Reduce the radius to about 3.5 cm with **[**. Reinforce the waist and add one support near each shoulder. Switch back to **Grab** and resume simulation.
4. Orbit to either side. The outer diagonal should stay visible across the chest. **Esc** keeps the finished mesh.

If the panels separate, reset with **R**, check their depths and repaint the waist pins. If the overlap looks too rigid, hold **Shift** while brushing to erase excess pins. The pins hold the cloth in place on the avatar. They do not create an openable fastening.

## Replay the demonstration

Run this from the repository root in a separate Blender process. The [recording script](../blender/examples/kimono_wrap.py) clears the factory scene, draws and sews the pieces, writes PNG frames under `frames/kimono` and exits. It uses the source checkout. For the native solver, follow the [build step in lesson 12](12-stitch-planes.md#measure-interactive-playback).

```sh
blender --factory-startup --enable-event-simulate -p 60 60 1480 1040 -P blender/examples/kimono_wrap.py
```

[All lessons](README.md) · [Previous lesson](12-stitch-planes.md)
