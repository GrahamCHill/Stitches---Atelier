# 15 · Relax a tight pattern

[![Matched front, side and back views of the original and relaxed kimono with shoulder measurements](../docs/media/kimono-relax.gif)](../docs/media/kimono-relax.gif)

## Try it on a kimono

1. Set the avatar in its rest pose and choose **Fit a live block → Kimono + obi**. The studio fits the original cut, measures tension and automatically revises the shoulder when the upper panels are stretched.
2. Press **H** for the [stretch map](14-stretch-map.md). Press **Shift H** twice from the default 10% scale to use the 50% scale shown above. Press **A** to watch the fit in motion.
3. To inspect the original, undo the automatic change with **U** immediately after fitting, then press **L** to fit that cut. Press **Q** to relax it again. Use **R** to see the editable corners and **L** to refit after manual changes.

The kimono uses a four-panel adjustment. The 95th percentile of tensile strain in the upper pattern determines how far the paired shoulder seams rise, how much the neck opens and where the sleeves meet the sides. The hem points and side widths stay fixed. During fitting the obi region is held near its intended height while the pieces settle. During motion the solver redistributes upper-panel stretch along the surface before checking contacts. Faster movements trigger extra collision steps. There are no fixed garment pins in this test.

## Use your own pattern

Settle your sewn garment, pause on a representative pose, then press **Q**. The studio measures the extension of structural edges in each panel's flat coordinates. It estimates the directions needing more length and expands by up to 4.5% in each principal direction. The same transform moves curve handles and internal lines. Paired edges retain their sewing assignments. Check their lengths if adjoining pieces stretched by different amounts.

Fitted blocks refit automatically. Custom sewn panels return to the sewing simulation. Let them close and join with **J**. Inspect the map before accepting the cut. **U** restores the previous pattern. Relaxation is a single pass so repeated keystrokes cannot keep enlarging a garment. Use it before painting controls, adding anchors or sculpting because changing a cut can change its mesh topology.

## Walk to run in 4.6.1

[![Front, side and back views of the 4.6.0 and 4.6.1 simulations. The transition plays at quarter speed.](../docs/media/kimono-transition.gif)](../docs/media/kimono-transition.gif)

This comparison starts with the same relaxed pattern in both rows. Version 4.6.1 spreads loads across sewn edges during motion. The native solver estimates nearby body contact planes, applies a stretch correction, resolves collisions and repeats with more allowance for motion. It keeps the original spring lengths and gives sewn vertices the lowest mobility of their contributing particles.

The labels show the largest tensile strain and the 95th percentile across all structural edges. The colour scale is identical in both rows and saturates at ±50%. The numeric readout remains uncapped. Frames 51–64 play at quarter speed in the GIF. Simulation timing is unchanged.

| Same 103 poses on one avatar | 4.6.0 | 4.6.1 |
|---|---:|---:|
| Peak edge stretch during transition | 131.48% | 20.64% |
| Average of per-frame transition peaks | 76.69% | 18.56% |
| Mean chest span | 462.9 mm | 465.7 mm |
| Mean obi width × depth | 377.7 × 316.6 mm | 376.4 × 318.7 mm |
| Mean hem span | 415.1 mm | 415.7 mm |
| Minimum overlap at the sash | 202 mm | 134 mm |
| Frames with detected crossings | 0 | 0 |

The fronts stayed closed with less overlap. A separate running peak of 57.96% remains at frame 73. The test checks each frame of the finished mesh, including the obi and collar. It cannot rule out crossings between samples. See the [4.6.0 report](kimono-before-transition.csv) and [4.6.1 report](kimono-after-transition.csv).

## Original shoulder comparison in 4.6.0

The [original](kimono-before-relax.csv) and [revised](kimono-after-relax.csv) reports cover one 1.81 m avatar at full obi tension in Blender 5.1.2 on Windows. Each simulation starts from the flat pattern and the same procedural stride. The first 17 frames settle into the walk. The GIF shows frames 18–50 walking, 51–64 transitioning and 65–103 running at 20 fps. Rendering reads the meshes saved during the audit. Neither simulation reads recorded cloth movement.

| Measurement across 103 frames | Original | Relaxed |
|---|---:|---:|
| Highest shoulder edge stretch | 148.0% | 23.1% |
| Mean of per-frame shoulder 95th percentiles | 43.7% | 13.6% |
| Mean chest span | 478 mm | 463 mm |
| Mean obi width × depth | 402 × 307 mm | 378 × 317 mm |
| Mean hem span | 417 mm | 415 mm |
| Minimum front overlap at obi | 202 mm | 202 mm |
| Frames with triangle crossings | 0 | 0 |

The shoulder sample uses fabric edge midpoints in the moving torso frame above 115 mm from the garment origin and within 270 mm of its centreline, scaled by avatar height. The peak is uncapped. The map saturates at ±50%. Chest and hem spans measure the lateral extent of corresponding bands of panel vertices. These are silhouette checks, not circumference measurements. Other areas can still stretch sharply. The revised garment's highest single edge stretch was 131.5% on frame 59, outside the shoulder sample.

The audit checks cloth, collar and obi against the body, non-adjacent self-intersections, cloth against the obi and front overlap. It excludes face pairs sharing vertices and samples the final mesh at each frame. It cannot rule out crossings between samples or guarantee the same results on other avatars.

## Reproduce

From the repository root with the native preview compiled, run these commands in disposable Blender sessions. The last step uses Pillow and FFmpeg.

```sh
blender --factory-startup -b --python-exit-code 1 -P blender/examples/relax_motion.py
blender --factory-startup -b --python-exit-code 1 -P blender/examples/render_relax.py
python blender/examples/relax_gif.py
```

Inspect `frames/relax/before/audit.csv` and `frames/relax/after/audit.csv` for new results.

For the walk-to-run comparison use the rebuilt 4.6.1 native preview and run the same scripts with the transition option.

```sh
blender --factory-startup -b --python-exit-code 1 -P blender/examples/relax_motion.py -- --transition
blender --factory-startup -b --python-exit-code 1 -P blender/examples/render_relax.py -- --transition
python blender/examples/relax_gif.py --transition
```

The scripts write to `frames/transition` and keep the shoulder comparison separate. The baseline disables the new motion solver while preserving the panel coordinates, fitted reference and character animation.
