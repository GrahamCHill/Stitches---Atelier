# 07 · Scarves, pins and frozen regions

## Drape a scarf

1. Place the 3D cursor at the base of the neck. The scarf faces negative Y.
2. In **Stitches — Atelier → Scarves, bows and pins**, choose **Drape scarf**.
3. Set **Neck loops** from one to four. Match **Neck width** and **Neck depth** to the character, then adjust **Scarf width** and **Tail extension**.
4. Enable **Simulate loose ends**. The **Wrap support** group holds the collar in place. Enable Collision on the character and play from frame 1. Inspect the shoulders and neck from both sides.

## Bows and ribbons

![Folded satin bow and separate ribbon](../docs/media/bow-ribbon.png)

Choose **Bow** or **Ribbon** at the cursor. Change the satin colour, ribbon width, length, contrast edging and V-cut. A bow also has loop span and tail spread. Move the bow parent to position all five pieces together. Each loop, the centre keeper and each tail remain editable. **Simulate tails** pins the first two rows of each tail in Blender Cloth. The loops keep their shape.

## Place your own pins

1. In Edit Mode select a small patch of the scarf, ribbon or another cloth mesh. Choose **Pin selected vertices**. Adjust **Blend rings** in the last operation panel to soften the transition.
2. Select **Key pin** at frame 1. Advance the timeline, press **G** to move the control and choose **Key pin** again. Play from the start.
3. Use **Reset pin** to restore the original transform. To remove the manual controls and restore the previous cloth support group, free any bake, restore full simulation and choose **Clear manual pins**.

## Simulate only the loose fabric

1. Select one garment with an unbaked Blender Cloth modifier. Save first. Complete any topology edits before freezing.
2. In Edit Mode select the fitted region, such as a bodice. Leave the skirt unselected. Select a contiguous area wide enough to have interior vertices.
3. Choose **Simulation regions → Freeze selected cloth**. The tool returns to Object Mode and rewinds the scene.
4. The hidden simulation mesh contains free vertices and a pinned border. The frozen interior follows upstream deformation. A Geometry Nodes modifier transfers the solved positions to the original mesh. Check the reported vertex count and play from the start.
5. Choose **Restore full simulation** before changing topology, re-rigging, editing the fixed area or updating upstream modifiers. Reapply the selection after editing.

Frozen faces are excluded from the reduced solve. Keep a separate collision body wherever loose fabric must collide with them. This operation targets Blender Cloth. It does not configure an engine's native physics or alter the live pattern editor.

[All lessons](README.md) · [Full guide](../docs/guide.md)
