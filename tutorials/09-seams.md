# 09 · Pair and release seams

**Goal** — join part of a jacket front, leave an opening and inspect the join.

1. Choose **Open jacket** in **Preset blocks**. Use **Draft panels** for a standalone test or [draft on an avatar](08-live-cut.md).
2. In front view, press **Tab**, switch to edge selection with **2** on the number row and deselect all. Identify the two facing edges of the split front. The back is a single separate panel.
3. Select three consecutive edges on each front starting at the hem. Each run must be open and continuous. Select only the facing edges. The two runs must have no shared vertices.
4. Click **Pair edges**. Blender marks the seam in red. To change your mind, select an edge on the marked seam and click **Unpick**. Pairing replaces any previous seam on those edges.
5. Try subdividing just one marked edge. Return to Object Mode and choose **Sew and simulate**. The solver matches the two chains by distance along the fabric and inserts missing samples on the sewing copy.
6. Inspect the joined area in Edit Mode. Use **Select → Select All by Trait → Non-Manifold** to highlight the remaining openings. The paired part of the placket should be continuous. Return to Object Mode and press **Space** for playback.

**Pair edges** joins fabric permanently on the sewing copy. For an opening that needs to move during playback, keep the placket open and follow [the closure lesson](03-closures.md).

## Add a new piece

Place the 3D cursor where the new piece should sit on the preview. In Edit Mode on the flat draft, draw a separate outline and fill it with **F**. Alternatively duplicate a patch of faces with **Shift + D** and move it to an empty part of the cutting table. Select the entire new island with **L** and choose **Place new panel at cursor**. Adjust **Turn around Z** or **Tilt around X** in the last operation panel. The new piece now has its own material coordinates and selection group.

Subdivide the patch for simulation. Use **Pair edges** on the new borders and the matching open borders of the main cloth. A loose patch with no seams or pins will fall when playback starts. Placement resets inherited weights and seam labels on the selected island. Avoid using it on a fitted panel that you want to keep in place.

### What updates while editing

The preview follows cuts, subdivisions, dissolves and movement in the XZ plane. The final seam weld, pin transfer and cloth solve happen when you sew. A large gap between paired edges can pull the cloth across the body. Match nearby edges and keep their lengths similar.

A cut through a seam can leave a loose vertex. Remove loose geometry or fill the intended panel before sewing. Avoid applying a remesh modifier or deleting the named attributes on the flat source.

[Next · Curtains](10-curtains.md) · [All lessons](README.md)
