# Stitches — Atelier

<!-- Future cover image goes here. -->

Design clothing in Blender from a flat pattern or fit a preset to a character. Sew panels, add pockets and working closures, then simulate the fabric and prepare a game mesh. The separate Godot project demonstrates cloth in motion.

[Install](#downloads) · [Fit a jacket](#fit-a-jacket) · [Draft a dress](#draft-a-dress) · [Blender reference](docs/blender-guide.md) · [Godot](#godot-live-cloth) · [Build](#local-build)

## Downloads

Open [GitHub Releases](https://github.com/GrahamCHill/Blender-Clothing/releases) and choose the ZIP for your application under **Assets**. If no release is available yet, follow the [local build instructions](#local-build) below.

| Download | Purpose | How to use it |
| --- | --- | --- |
| **Stitches-Atelier-Blender-4.2.2.zip** | Design garments in Blender 5.1 | Keep the ZIP intact. Select **Preferences > Add-ons > Install from Disk** and enable Stitches — Atelier. |
| **Stitches-Atelier-Godot-4.2.2.zip** | Run the standalone live cloth demo in Godot 4.5.1 | Extract the ZIP, import **project.godot** and press **F5**. See the [controls](godot/live/README.md). |

## Blender gallery

Open the 3D Viewport, press **N** and select **Stitches — Atelier**. Each recording shows the Blender 5.1 interface. Click a GIF to open it at full size.

### Fit a jacket

[![Select an open jacket, fit it to a character, attach two chest pockets, add five sewn buttons and run Blender Cloth](docs/media/blender-character.gif)](docs/media/blender-character.gif)

1. At frame 1, choose the body mesh under **Avatar**. Set **Cut** to **Open jacket** and click **Auto fit to avatar**.
2. With the fitted jacket selected, click **Attach tailored pockets**. Reselect the jacket before adding buttons.
3. In **Buttons, cuffs & ties**, choose **Sewn button** and **On selected garment**. Enable **Follow cloth** and **Fasten across opening**.
4. Set the row dimensions, then click **Add sewn button**. Under **Cloth closures**, click **Rig buttons** and play from frame 1.

<details>
<summary>Jacket settings from the recording</summary>

| Setting | Value |
| --- | --- |
| Ease | 10 cm |
| Fitted hem below waist | 13 cm |
| Sleeve length | 54 cm |
| Button diameter | 21 mm |
| Count and spacing | 5 buttons, 77 mm apart |
| First button below shoulder | 13 cm |
| Row and inset | Automatic, 14 mm from the edge |
| Jacket Shrinkwrap offset | 14 mm |

The recording uses a fitted undershirt with cloth simulation disabled. A second Shrinkwrap modifier on its upper chest and shoulders uses **Above Surface** with a 2 mm offset. Only the jacket runs the cloth simulation.

The thin lines between open panels represent fastening links. If the row extends beyond the opening, reduce the count or spacing. See [Buttons, cuffs and ties](docs/blender-guide.md#buttons-cuffs--ties) for custom hardware.

</details>

### Draft a dress

[![Blender viewport showing flat dress panels, simulated drape and the triangulated game mesh](docs/media/blender-interface.gif)](docs/media/blender-interface.gif)

Choose **Sleeved dress** and click **Draft panels**. Edit the panels in front view, then click **Sew and add cloth**. Play from frame 1 and pause when the fabric settles. **Make game copy** creates a triangulated mesh.

For a custom design, start with [your own pattern](docs/blender-guide.md#make-your-own). For a rigged character or an animated export, see [automatic fitting](docs/blender-guide.md#automatic-fit) and [game export](docs/blender-guide.md#game-export).

<details>
<summary>Garment and accessory examples</summary>

New tees, hoodies and jackets have a shaped waist and tapered sleeves. Adjust **Ease (cm)** for room around the body, or enable **Relaxed cut** before drafting for a boxier silhouette.

![A striped tee, rust dress and plaid skirt hanging on wooden hangers](docs/media/collection.jpg)

| Neckline and stitching | Belts and jewellery |
| :---: | :---: |
| ![Close-up of a bound navy neckline, stitching and woven label](docs/media/neckline.jpg) | ![Leather belt with brass buckle, bracelets, rings and earrings](docs/media/accessories.jpg) |

</details>

### Animated closures

Use **Automatic** when placing a functional row, then **Rig buttons**. Each button stays on its own panel while the opening moves to centre the closed row. Choose **Left** or **Right** to preserve an intentional offset. Recreate older rows and motion controls on the editable source to use the new placement. The jacket on the left uses a single control for zipper travel. On the right, each button has its own keyframes.

![Two fitted jackets demonstrate zipper travel and individually animated buttons](docs/media/closures.gif)

### Footwear

![Court trainer, boot and loafer above a strap sandal, pool slide and ribbed sock](docs/media/footwear.jpg)

Open **Stitches — Atelier > Footwear** in the 3D Viewport sidebar. Choose the full body mesh in **Avatar**. Use a standing rest pose with separate feet, local Z up and the toes pointing towards local −Y. The fitter reads the base mesh in metres. Apply any shape changes you want included in that base first.

If the avatar already has an armature and deform weights, pick a design to fit and bind both feet. Otherwise use **Create lower-body rig** first. This adds a pelvis, thigh, shin and foot bones and weights to the avatar. It leaves upper-body articulation to your character rig. Press **F9** after generating footwear to change clearance, colours and construction details.

<details>
<summary>Footwear animation, sizing and fit checks</summary>

![Blender plugin footwear fitted to two moving avatars, with front, side and back views](docs/media/blender-footwear.gif)

The Blender extension generated and rigged all six pairs in this Cycles animation.

![Two characters running in fitted lace-up boots, with front, side and rear views and enlarged details](docs/media/footwear-motion.jpg)

The Blender build checks both feet of two characters in all six styles at 22 walk and 13 run poses. It tests each shoe against the complete body mesh and its mate. Check new poses, additional clothing layers and custom rigs separately. Soles extend below the bare foot. Adjust floor contact in your animation or foot IK to account for the added height.

To create standalone footwear, clear **Avatar** and place the 3D cursor on the floor between the ankles.

- Choose a pair, left foot or right foot. For a single foot the cursor marks the ankle centre.
- Set length, width, ankle spacing and sole thickness in millimetres. Trainers and boots have adjustable lace rows. Socks have an adjustable cuff height.
- Change the upper, panel and thread colours. Each foot is a separate editable mesh with UVs and material slots.

To reproduce the footage, run `blender -b --factory-startup --python-exit-code 1 -P blender/examples/footwear_motion.py -- --render` followed by `python tools/media/footwork.py` with FFmpeg on PATH. The video is written to `artifacts/motion/footwear.mp4`.

</details>

## Godot live cloth

Run the Godot project with **F5**. Press **G** for walking and running, **1–3** for the front, side and back views, and **Space** to pause. Press **Tab** for the separate [footwear studio](godot/live/README.md#footwear-studio), then **1–6** to switch styles.

![Four live outfits walking and running with layered footwear, from front, side and back](docs/media/live-walk.gif)

The walk and run cycles combine sampled poses with live secondary motion. See the [locomotion notes](godot/live/README.md#walking-and-running) for the test scope and capture commands.

<details>
<summary>Footwear studio and additional motion tests</summary>

![Godot footwear studio with both runners and enlarged foot details](docs/media/godot-footwear.jpg)

Watch the hoodie, zip jacket, cargo trousers and sleeved dress through a jump, crouch and turn. The demo calculates cloth motion at runtime from a single rest pose.

![Front view of four outfits moving through the live cloth demo](docs/media/live-cloth.gif)

| Jump · side view | Crouch · rear view |
| :---: | :---: |
| ![Four characters airborne in profile](docs/media/jump.jpg) | ![Rear view of the four outfits as the characters crouch](docs/media/crouch.jpg) |

**Landing comparison**

The views below show the same landing at simulation step 68, counting from zero. The cargo pocket and backing fabric now move together under the impact.

**Front**

![Front view of the four fitted outfits on landing](docs/media/landing-front.jpg)

**Side**

![Side view of the waistbands, cargo pockets and dress on landing](docs/media/landing-side.jpg)

**Back**

![Rear view of the hood, jacket hem, trousers and dress on landing](docs/media/landing-back.jpg)

Run `python godot/tools/audit_all.py` to repeat the [frame-by-frame intersection checks](godot/live/README.md#test-scope) on all four outfits and their accessories.



Use **F** to toggle a crosswind in the live cloth scene.

</details>

## Local build

Run these commands from the repository root with Python 3.11 or newer. Install only the application needed for your target. Put its executable on PATH as `blender` or `godot`, or set `BLENDER` or `GODOT` to its absolute path.

| Command | Required applications | Output in `artifacts/` |
| --- | --- | --- |
| `python build.py blender` | Blender 5.1.2 | Blender extension ZIP |
| `python build.py godot` | Godot 4.5.1 | Live cloth project ZIP |
| `python build.py` | Both | Both ZIPs after all checks pass |

## Source layout

| Directory | Contents |
| --- | --- |
| [blender/stitch](blender/stitch) | Installable extension and shared version manifest |
| [blender/tests](blender/tests) | Blender tests, including the packaged wardrobe check |
| [blender/examples](blender/examples) and [blender/assets](blender/assets) | Example scenes, mannequin and body morphs |
| [blender/pipeline](blender/pipeline) | Motion sampling, fitting, export and verification scripts |
| [godot/live](godot/live) | Current standalone Godot project and rest meshes |
| [godot/playback](godot/playback) | Archived playback project requiring local GLB exports |
| [godot/tools](godot/tools) | Rest data generation and playback verification and packaging |
| [tools/media](tools/media) | Preview encoders |
| [runtime](runtime) | Earlier cross-engine adapters and sample data |

Run example scripts from the repository root so they can find local scenes and caches. For example, run `blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_stitch.py`. Archived tests may require earlier builds or generated scenes.

## Repository workflow and releases

The repository owner handles all Git commits and pushes. Coding agents leave their edits unstaged for review and follow [AGENTS.md](AGENTS.md).

[GitHub Actions](.github/workflows/build.yml) tests both packages on pushes, pull requests and manual runs. After a successful build on a push to `main` or a manual run on `main`, the workflow publishes both ZIPs under the version in the [Blender manifest](blender/stitch/blender_manifest.toml). Existing releases stay unchanged. To publish updated files, the owner must bump the manifest version before pushing.

Downloads from the Actions page include an extra outer ZIP. Extract it once to get the same package provided directly on the Releases page.

## License and example assets

Stitches — Atelier is licensed under [GPL-3.0-or-later](LICENSE). The MakeHuman base mesh and morphs retain their CC0 notices.

The [live Godot demo](godot/live/README.md) uses the four rest meshes in `godot/live/`. The older [Godot playback project](godot/playback/README.md) requires local GLB exports in `godot/playback/outfits/`.

Generated scenes, videos, archives, exports and test reports mentioned below are local build outputs. Keep optional distribution bundles in `artifacts/`. Leave intermediate files at the paths expected by the build scripts.

[Previous fitting and export studies](docs/previous-studies.md)
