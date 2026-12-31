# 10 · Hang a pleated curtain

**Goal** — make a cloth panel that hangs from individual supports. No avatar is needed.

1. Start in an empty scene. Put the 3D cursor at the centre of the curtain rail, for example at Z = 2.4 m. Open the Stitches — Atelier sidebar in Object Mode.
2. Choose **Curtain**. Try width 1.6 m, length 2.2 m, depth 0.12 m, nine pleats and 0.04 m spacing. Pick the linen colour. Confirm and press **Home** to frame the flat cloth and its hanging preview.
3. Notice that the flat pattern is wider than the hanging curtain. It includes the extra fabric needed to travel around the folds.
4. For a sloping hem, enter Edit Mode and select the bottom corner. Use **O** for proportional editing, then **G Z** to lift it by 12 cm. Keep the upper edge unchanged. Leave Edit Mode.
5. Click **Sew and simulate** and play from frame 1. The **Rod** vertex group anchors the pleat supports. To pin the whole header instead, select the top row of the sewn mesh in Edit Mode and assign it to **Rod** at weight 1. Rewind and play again.

For a breeze, add a Wind force field whose local Z axis points toward the curtain. Start with low strength. Enable Collision on any nearby wall or floor and keep the initial surface clear of it. Free the bake before changing wind or supports.

[Next · Cushions and throws](11-cushions.md) · [All lessons](README.md)
