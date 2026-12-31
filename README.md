# Stitches — Atelier

[![Stitches — Atelier, clothing design for Blender](docs/media/cover.jpg)](docs/media/trailer.mp4)

Design clothing in Blender, sew patterns on a character and test the fit in motion. Export the garment on its own or add live cloth in your game.

**[Watch the 32-second trailer](docs/media/trailer.mp4)** · [Tutorials](tutorials/README.md) · [Full guide](docs/guide.md) · [Architecture](docs/architecture.md)

## Downloads

Get the matching ZIP from [GitHub Releases](https://github.com/GrahamCHill/Blender-Clothing/releases) or [build locally](docs/guide.md#local-build).

| Package | Getting started |
|---|---|
| **Blender 5.1** | Install the Blender ZIP from **Preferences → Add-ons → Install from Disk**. Open the viewport sidebar with **N**. |
| **Godot 4.5.1** | Extract the Godot ZIP, import **project.godot**, press **F5**, then **B** for the [fitting room](godot/live/README.md). |
| **raylib and SDL2/3** | Download the Native artifact from [Actions](https://github.com/GrahamCHill/Blender-Clothing/actions) or run `python build.py native`. [Setup](tools/LIVE.md) · [C++ examples](runtime/README.md) |

## In the studio

![The jacket closes from the hem upwards. The sewn panel moves underneath and the button heads sit above the facing.](docs/media/buttons.gif)

[Animate buttons and zips](docs/guide.md#animated-closures) · [Animate a scarf or jacket knot](tutorials/07-wraps-and-regions.md#position-and-animate-the-knot) · [Freeze fitted areas](tutorials/07-wraps-and-regions.md#simulate-only-the-loose-fabric) · [Stamp artwork](tutorials/02-stamp.md)

<details>
<summary>Move a scarf knot and adjust each loop</summary>

![Animated scarf pins with simulated tails](docs/media/knot-pins.gif)

</details>

<details>
<summary>Watch the Blender interface and a full fitting</summary>

![Blender interface](docs/media/blender-interface.gif)

![Fitting a jacket, attaching pockets and buttons and simulating cloth](docs/media/blender-character.gif)

</details>

[Compare the four runtimes](docs/guide.md#compare-the-four-runtimes) · [Performance and missed frames](docs/guide.md#dress-physics-at-60-and-120-hz) · [Test a release](docs/release-readiness.md)

## Licensing

| What you use | License |
|---|---|
| Blender extension | [GPL-3.0-or-later](LICENSE) |
| Game engine integrations and shared runtime | [MIT](LICENSE-MIT) |
| Your original garments, exports and renders | **You choose the license**, including proprietary terms. |

Third-party content keeps its own terms. [License scope and distribution](LICENSING.md)
