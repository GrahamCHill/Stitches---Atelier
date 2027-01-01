# 14 · Find a tight shoulder

Start with an animated avatar in its rest pose. Set **Avatar** in Stitches — Atelier and fit a live hoodie or kimono. The map runs inside the split pattern studio.

![The live stretch map marks a shoulder edge on piece 03 of a kimono](../docs/media/stretch-map.png)

1. Press **H** with the pointer over the studio. The left side shows each panel in its original pattern coordinates. The right side shows the sewn garment. Both use the same colour scale.
2. Press **A** to animate. Watch the colour at the shoulder as the arm rises. Press **A** again to pause the timeline and **Space** if the cloth is still settling.
3. Read the peak percentage and piece number at lower right. A white square marks the most stretched fabric edge on the pattern. Use **+** and **−** to change the pattern zoom.
4. If the whole shoulder looks red, press **Shift H** to cycle through 10%, 20%, 50%, 100% and 5%. This changes the legend and colours only. The peak percentage stays uncapped.
5. Save a copy before changing the cut. On a fitted block, press **R** to reopen the flat pieces. If a broad band stays red at the shoulder, try widening it slightly with **Move**. Check the matching seam, then press **L** to refit. Compare the same pose at the same scale. Changing the cut can invalidate painted controls or a sculpt.
6. Press **H** again to see the original materials. The map leaves no texture or colour attribute on the export.

## Reading the result

Blue indicates shortening, teal is near the rest length, amber is halfway to the positive limit and red reaches or exceeds it. With the 10% scale a 20 mm fabric edge stretched to 22 mm reads +10%. The reverse change from 22 mm to 20 mm reads about −9.1%.

The solver compares each structural edge with its current rest length, including sculpt adjustments. Each vertex shows the largest absolute change among its attached fabric edges. Colours interpolate across triangles. A single short edge can dominate the peak, so check the surrounding area before resizing a whole panel.

The map excludes hinges, closure springs and separate hardware. A tightened sash can still stretch the cloth underneath. Blue may indicate a fold. Use a separate collision check for clipping. These percentages describe simulated geometry and do not predict fabric failure or pressure on skin.
