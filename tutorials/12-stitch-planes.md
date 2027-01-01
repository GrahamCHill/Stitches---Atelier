# 12 · Stitch planes in the custom view

**Goal** — join two simple Blender planes into a continuous cloth mesh. No avatar is required.

![Four Blender interface captures showing plane import, seam pairing, joining and playback](../docs/media/stitch-planes.gif)

## Start with two Blender planes

1. In Object Mode, add a plane with a size of **0.30 m**. Duplicate it with **Shift + D**, then press **X**, type **0.33** and press **Enter**. That leaves 3 cm between the facing edges.
2. Select both planes. Set **Spacing** to **20 mm** under **Freeform patterns**. Keep the **Avatar** field empty for this exercise.
3. Open **Stitches — Atelier → Stitch selected planes**. Each island appears on the cutting table on the left. Its 3D counterpart retains its position and orientation on the right.

Alternatively, open **Open live pattern studio** with no existing design selected and press **N** twice. This adds two rectangular pieces inside the custom view. Choose **Sew**.

## Pair the edges

1. In the left canvas, click the right edge of the left piece. Move the pointer over the left edge of the right piece. The connecting guides should run parallel. Press **F** before the second click to reverse them if they cross.
2. Click the second edge. To unpick, hover over either edge in **Sew** mode and press **X**.
3. Press **J** to join the edges. If any pair is over 8 cm apart, run the sewing springs with **Space**, pause once the edges meet and press **J** again. Position the panels closer if the seam remains stretched.
4. Press **Space** for cloth playback. Unsupported sheets fall under gravity. Use **P** to paint supports in the 3D view before playing if you want the cloth suspended.
5. **Esc** keeps the result. Select it and open the live pattern studio to edit again. **R** resets the arrangement, **U** undoes the last pattern edit.

## What gets imported

The studio copies the base mesh outlines, simplifies straight sides and generates new triangles and UVs at the selected spacing. It accepts multiple flat islands, each with one closed perimeter. Meshes with holes, solids and bent panels need a different workflow. Use [live cuts](08-live-cut.md) for holes or [edge chains](09-seams.md) for a partial seam.

The originals stay hidden in the current view layer. Their render visibility is unchanged. Disable them for rendering if you want only the sewn copy. Use the Outliner to reveal them again.

For large panels start with coarser spacing. Halving the spacing can roughly quadruple the number of particles.

## Sew an eight-panel hoodie from scratch

![Drafting flat panels, pairing twenty seams, joining the hoodie and playing an animated rig in Blender](../docs/media/hoodie-planes.gif)

The recording uses scripted input in Blender’s custom view. It starts with an empty pattern and a rigged character. The captions and playback timing are edited for readability.

1. Set **Avatar** to the character mesh in its A-pose. Use **42 mm** spacing for this preview. Open **Live pattern studio** with no existing garment selected.
2. Choose **Draw** and click the corners of the front panel. Give it a V neckline and leave a straight edge between the shoulder and underarm on each side. Press **Enter** to close the plane. Repeat for the back with a shallower neckline.
3. Draw the front and back of each sleeve as separate tapered planes. Use **Shift + Left/Right** four times to move each pair 40 cm out from the centre. Keep the cuff ends open.
4. Draw two hood halves. Use **V** to turn each sideways, **Shift + Up** four times to raise it 40 cm and **Shift + D** five times to reduce its depth from 19 to 14 cm. Adjust the placement to your character.
5. Choose **Sew**. Pair the two sides and shoulders, the four armhole edges with the sleeves, then the four long sleeve seams. Pair the four hood crown and back edges. Finally pair the four short hood base segments with the neckline. Check the guide lines before the second click. **F** reverses the match.
6. Press **Space** to draw the seams together. Pause, press **J** to join, then **P** to paint support at the shoulders and hood. Select **Grab** to leave the brush. Press **A** to animate the rig.

## Measure interactive playback

Use a triangulated, armature-driven avatar and a 60 FPS scene. For the lightweight setup, turn viewport anti-aliasing off in Preferences and use **View → Area → Toggle Fullscreen Area** before opening the studio. Restore your preferred settings after the session.

The native preview runs on custom patterns with an avatar and self-collision. It retains 12 constraint iterations per step, checks both sides of cloth triangles and tests face crossings after welding. At 60 FPS it advances once per frame. Lower frame rates below 59 FPS retain a second settling step. The custom preview uses a local contact repair pass in place of the slower display audit. Preset blocks, active grabs and installations without a compatible library use the Python path.

On Windows with Blender 5.1.2, an RTX 3060 and an 1100 × 810 window, both runs drew all 180 animated frames. The character had 3,744 collision triangles. The hoodie had 756 particles, 635 welded vertices and 35 painted pins. Each update checked for finite coordinates and an active native solver with self-contact enabled.

| Workspace | Mean viewport FPS | Mean update | 95th percentile update |
| --- | ---: | ---: | ---: |
| Fullscreen area, viewport AA off | 60.08 | 7.64 ms | 8.89 ms |
| Standard layout, default AA | 51.38 | 7.40 ms | 8.76 ms |

Update time includes advancing the rig, evaluating the body, solving the cloth and writing the mesh. Viewport FPS counts distinct animated frames in Blender’s post-pixel callback. After ten warm-up frames the fullscreen run averaged 60.00 FPS, with 95% of draw intervals at or below 22.64 ms. Denser patterns, other rigs and hardware can change these numbers.

To repeat the benchmark, run these commands from the repository root with Blender on your PATH and a C++17 compiler installed. The script creates a disposable Blender session, generates the character and hoodie and closes Blender at the end. Run it separately from your own work.

```sh
python blender/build_preview.py blender/stitch
blender --factory-startup --enable-event-simulate -p 60 60 1100 810 -P blender/examples/benchmark_hoodie.py -- --light
```

The benchmark reports animation updates and distinct viewport draws separately. Omit `--light` to keep the usual workspace. Use `--capture` instead to write teaching frames under `frames/planehood`. Capture time is excluded from the performance test because it runs separately.

[All lessons](README.md) · [Live pattern studio](../docs/guide.md#live-pattern-studio)
