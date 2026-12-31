# 07 · Tied garments and frozen regions

![Scarf and jacket sleeves returned through opposing loops](../docs/media/wraps.jpg)

These tools use metres, Z up and a character facing negative Y. Set the 3D cursor to the centre of the relevant body section. The dimensions describe the space inside the wrap. Measure over any existing clothing and allow clearance.

## Knot a scarf

1. Place the cursor at the base of the neck. Open **Stitches — Atelier → Scarves and waist ties → Drape scarf**.
2. For the example use width 0.157 m, depth 0.166 m, scarf width 0.083 m and tail length 0.088 m. Enable **Interlocking knot**.
3. Inspect the crossing in side view. Each end curves through the opposite loop and returns to its original side. Disable the knot for a simple drape.
4. Enable **Simulate loose ends** for moving tails. Assign a Collision modifier to the avatar and play from the first frame.

## Position and animate the knot

![Animated controls on a simulated scarf](../docs/media/knot-pins.gif)

The cream marker tracks the knot. Blue and green mark the two loop controls. In Blender these appear as a circle and two spheres. The [render example](../blender/examples/knot_controls.py) adds coloured markers for visibility.

1. Enable **Knot controls** when making a scarf or waist tie. Select the cloth and use **Movable pins → Knot** to pick the centre control.
2. In front view press **G** to slide the knot or **R** to tilt it. Switch to side view to adjust depth. Use **Key pin** to record the transform.
3. Move forward on the timeline and reposition the control. Click **Key pin** again. Select **Left loop** or **Right loop** to adjust a strand independently. Start with 5 mm movements. Check both sides for clipping.
4. **Reset pin** restores the original transform. Key it to animate a return. Existing animation keys remain until you replace or delete them. Replay from the first frame after edits.

### Place your own pins

For custom ties, start with **Interlocking knot** disabled or select an existing garment. In Edit Mode select a small patch on one strand. Choose **Pin selected vertices**. Adjust **Blend rings** in the last operation panel to soften the transition along connected fabric. Move the new control in Object Mode. Repeat for the other end. Use side view to put one strand behind the other before bringing it forward through the loop.

Pins drive the mesh before Blender Cloth. Add Cloth before creating manual pins if they should also act as fixed simulation targets. **Clear manual pins** removes all custom controls on that garment and restores its earlier support group. Free any bake and restore full simulation before changing the pin set. These controls live in Blender and do not create runtime constraints in a game engine.

## Tie a jacket around the waist

1. Draft and sew an Atelier jacket. Use a panel density of 40 and full-length sleeves for the demonstration. Select the sewn mesh with its original sleeve layout.
2. Place the cursor at waist height and choose **Tie selected jacket around waist**. Start with 0.37 m width, 0.28 m depth and a 0.17 m tail.
3. The operation creates a new mesh using the original panels, UVs and materials. The original stays in the scene. Hide it if the character should only wear the tied copy. The copy omits the original rig, modifiers and separate accessory objects.
4. Parent the arranged garment to the pelvis or use an upstream armature for character movement. Inspect the inner turns and armholes in wireframe. Adjust the dimensions before baking.

These are prearranged knots. The **Wrap support** group holds the loops in position while the loose sections can simulate. They do not tighten or untie under tension. A different cut or unusual body shape can introduce intersections.

## Simulate only the loose fabric

1. Select one garment with an unbaked Blender Cloth modifier. Save first. Complete any topology edits before freezing.
2. In Edit Mode select the fitted region, such as a bodice. Leave the skirt unselected. Select a contiguous area wide enough to have interior vertices.
3. Choose **Simulation regions → Freeze selected cloth**. The tool returns to Object Mode and rewinds the scene.
4. The hidden simulation mesh contains free vertices and a pinned border. The frozen interior follows upstream deformation. A Geometry Nodes modifier transfers the solved positions to the original mesh. Check the reported vertex count and play from the start.
5. Choose **Restore full simulation** before changing topology, re-rigging, editing the fixed area or updating upstream modifiers. Reapply the selection after editing.

Frozen faces are excluded from the reduced solve. Keep a separate collision body wherever loose fabric must collide with them. This operation targets Blender Cloth. It does not configure an engine's native physics or alter the live pattern editor.

[All lessons](README.md) · [Full guide](../docs/guide.md)
