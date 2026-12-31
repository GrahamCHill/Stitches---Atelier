# Licensing Stitches — Atelier

| Component | Terms |
| --- | --- |
| Blender extension, Blender scripts and project tooling outside the engine scope below | [GPL-3.0-or-later](LICENSE) |
| Project-authored game engine integrations | [MIT](LICENSE-MIT) |
| Your original generated output | You choose the license, including a proprietary license. |

## Game engine code

The MIT grant covers the project-authored code and accompanying documentation in `godot/`, `runtime/` and the top-level files of `tools/` (including the shared cloth kernel, build helper and live clients). It includes the Godot extension, Unity and Unreal adapters, raylib and SDL implementations. The `tools/media/` publishing scripts are outside this grant.

Keep the MIT copyright and permission notice with copies or substantial portions of the engine software. The Godot and Native ZIPs include this notice as `LICENSE`. External dependencies and engine SDKs keep their own terms.

## Your output

You can choose the license for garments, patterns, meshes, textures, animations and renders you create with the tools. The project imposes no additional licensing condition on your original artwork. This permission covers any rights the project holds in generated output. It does not relicense third-party characters, artwork, fonts or textures you use. If you ship runtime software alongside an asset, its license still applies to that software.

## Distribution checks

The Blender ZIP carries the GPL and the extension manifest. The project uses separate licensing for its engine integrations. Keep third-party notices, including the MakeHuman CC0 notices. Previously distributed versions retain the permissions granted with those versions. Verify contributor permissions and third-party dependencies before redistribution.

See the [Blender extension license requirements](https://docs.blender.org/manual/en/4.2/advanced/extensions/licenses.html), [GPLv3 section 2](https://www.gnu.org/licenses/gpl-3.0.html#section2) and [MIT terms](https://opensource.org/license/mit).
