# Stitches — Atelier

[![Stitches — Atelier, clothing design for Blender](docs/media/cover.jpg)](docs/media/trailer.mp4)

**Design, sew and animate clothing in Blender.** Draw a pattern from scratch or fit an existing cut to your character. Add pockets, fasten a jacket, stamp artwork and test the fit in motion.

[Download](https://github.com/GrahamCHill/Blender-Clothing/releases/latest) · [Watch the 32-second trailer](docs/media/trailer.mp4) · [Tutorials](tutorials/README.md) · [Full guide](docs/guide.md) · [Builds](https://github.com/GrahamCHill/Blender-Clothing/actions/workflows/build.yml)

## Start in Blender

1. Download **Stitches-Atelier-Blender** from the release assets. Keep the ZIP intact.
2. In **Blender 5.1**, open **Preferences → Add-ons → Install from Disk** and select the ZIP.
3. Press **N** in the 3D viewport and open **Stitches — Atelier**. Try [a shirt on a hanger](tutorials/01-hangers.md) in an empty scene or [fit a garment to a character](tutorials/02-stamp.md).

### Fit a hoodie from six editable pieces

In **Preset blocks**, choose **Hoodie**, set the avatar and select **Draft for avatar**. Edit either hood half, the sleeves, front or back in 2D. Choose **Sew and fit selected draft** to see your changes on the character.

[![Blender recording of both hood panels being edited, sewn and simulated on a character](docs/media/hoodie-panels.gif)](docs/media/hoodie-panels.gif)

[Follow the steps](docs/guide.md#edit-a-measured-draft) · [Draw a custom pattern](tutorials/04-patterns.md)

<details>
<summary>Watch the dress and jacket workflows</summary>

**Draft a sleeved dress.** The front and back sit between the two sleeve pieces. Sew all four panels, simulate the drape and inspect the triangulated game mesh.

![Four dress panels in Blender followed by sewing, simulation and triangulation](docs/media/blender-interface.gif)

**Fit a jacket to a character.** Choose a preset, fit it to the avatar, add pockets and buttons, then play the cloth simulation.

![Fitting and detailing a jacket in Blender](docs/media/blender-character.gif)

</details>

## Details and movement

[Drape a scarf](tutorials/07-wraps-and-regions.md#drape-a-scarf), [make a bow or ribbon](tutorials/07-wraps-and-regions.md#bows-and-ribbons) or [animate a patch of fabric with pins](tutorials/07-wraps-and-regions.md#place-your-own-pins).

<details>
<summary>Watch the jacket fasten one button at a time</summary>

![Jacket fastening from the hem upwards](docs/media/buttons.gif)

</details>

[Draw and sew patterns](tutorials/04-patterns.md) · [Animate closures](docs/guide.md#animated-closures) · [Freeze fitted areas](tutorials/07-wraps-and-regions.md#simulate-only-the-loose-fabric) · [Export a garment](tutorials/06-runtime.md)

## Optional game projects

| Project | Run it |
| --- | --- |
| [Godot 4.5.1](godot/live/README.md) | Extract **Stitches-Atelier-Godot** from the release. Import **project.godot**, press **F5**, then **B** for the fitting room. |
| [raylib, SDL2 and SDL3](runtime/README.md) | Get **Stitches-Atelier-Native** from a successful [Actions build](https://github.com/GrahamCHill/Blender-Clothing/actions/workflows/build.yml). Use the [C library, Rust example or C++ adapter](runtime/README.md#native). |

[Build locally](docs/guide.md#local-build) · [Architecture](docs/architecture.md) · [Performance measurements](docs/guide.md#dress-physics-at-60-and-120-hz) · [Report a test](docs/release-readiness.md)

## Licensing

The Blender extension uses [GPL-3.0-or-later](LICENSE). Game integrations and the shared runtime use [MIT](LICENSE-MIT). **You choose the license for your original output**, including commercial garments, exports and renders. [Third-party assets retain their own terms](LICENSING.md).
