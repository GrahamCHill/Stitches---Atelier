# 11 · Inflate a cushion and drape a throw

**Goal** — compare a closed pressure shell with an open cloth surface.

![Room fabrics after 15 frames of simulation](../docs/media/room-textiles.jpg)

## Cushion

1. Place the 3D cursor at the intended centre. Choose **Cushion**. Try 0.62 m width, 0.46 m length, 0.17 m depth, 0.022 m spacing and pressure 2.
2. Inspect **Top** and **Underside** in Edit Mode. Round a corner using proportional editing on corresponding corners of both pieces. Leave the perimeter sewn.
3. Return to Object Mode and click **Sew and simulate**. The cushion lies horizontally. Orbit to see its depth. Press **Space** to inspect the pressure response. A cushion with an open boundary cannot hold pressure and the sewing command will reject it.
4. The initial gravity weight is zero for stationary previews. To drop it onto a chair, enable Collision on the chair, move the cushion just above it and set **Cloth → Field Weights → Gravity** to 1. Rewind before playing.

## Throw

1. Make a wide cube for a seat. Apply its scale, bevel the hard corners and add Collision.
2. Put the cursor 5 cm above the seat with part of the intended cloth extending over the front. Choose **Throw**. Start with width 0.55 m, length 1.1 m and spacing 0.025 m.
3. The cutting table is vertical and the preview is horizontal. Use front view to edit the flat outline. Orbit to check that the preview starts clear of the seat.
4. Click **Sew and simulate** and press **Space**. The throw has no fixed supports. If it slides away, move more fabric over the seat or raise the collider friction.

## Reproduce the sample

From the repository root, run `blender -b --factory-startup --python-exit-code 1 -P blender/examples/room_textiles.py`. The [example scene](../blender/examples/room_textiles.py) generates the fabrics with the plugin, advances the simulation and writes a render to `frames/room-textiles.jpg`.

[All lessons](README.md) · [Full guide](../docs/guide.md)
