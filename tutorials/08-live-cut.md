# 08 · Reshape a hoodie on a character

**Goal** — deepen the hood and shorten both sleeves while the character stays visible.

![Editing the hood and cuffs in Blender](../docs/media/hoodie-live-cut.gif)

## Set up the two views

1. Start on frame 1. Use a full-body mesh in an upright A or T pose, facing negative Y. In the Stitches — Atelier sidebar, scroll to **Preset blocks**.
2. Pick **Hoodie** and set **Avatar**. Try 8 cm ease and 28 panel columns. Enable **Soft drape and shaping** and **Hood down** for the example above.
3. Click **Draft for avatar**. Use **Home** to frame the scene, then **Numpad 1** for front view. Your flat mesh sits beside the character. The second mesh follows it through a Geometry Nodes modifier.
4. Keep the flat mesh selected. Press **Tab**. In vertex selection mode, choose **Left hood** in the sidebar. Repeat with **Right hood** to locate the other piece.

## Deepen the hood

1. Use **Ctrl + Numpad 1** to see the back. The flat pattern appears reversed from this angle.
2. Enable X-ray with **Alt + Z**. Deselect everything, then box-select the upper band of both hood panels. Right-click and choose **Subdivide** with one cut.
3. Select the top edges. Turn on proportional editing with **O**, enable **Connected Only**, then move along Z by about 4 cm. Adjust the falloff with the mouse wheel so the neckline stays in place. Watch the preview from behind.
4. Turn proportional editing off. If a fold turns inside out, undo and distribute the same change across more fabric.

## Shorten the sleeves

Return to front view. Box-select the last few rows of both sleeves, subdivide once, then select the cuffs. Move along positive Z by 6–9 cm with connected proportional editing. Keep the falloff inside the lower half of each sleeve. The cuffs should move up the forearms.

## Sew and check movement

Return to Object Mode, choose **Sew and simulate** and press **Space**. The command assembles a cloth mesh and rewinds the timeline. The recording uses scripted edits and advances the first 27 frames before finishing the orbit. Check the shoulder, back neckline and wrists on your own character.

Choose **Edit flat pieces** on the sewn object to make another revision. The preceding garment stays hidden in the Outliner. Sewing again creates a new result. Reapply any trims, painted weights or caches created only on the preceding sewn copy.

The flat pieces carry placement attributes. Use mesh operations that retain them. To create independent outlines from scratch, use [the pattern studio](04-patterns.md).

[Next · Custom seams](09-seams.md) · [All lessons](README.md)
