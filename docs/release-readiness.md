# Release checks for 4.4.0

## Builds on push

The [package workflow](../.github/workflows/build.yml) builds every branch and tag push. The Windows job creates separate Blender, Godot and Native artifacts. The release job publishes Blender and Godot ZIPs from a successful main build when the manifest version has no matching release. Existing releases are left intact. The [platform workflow](../.github/workflows/platforms.yml) checks Blender separately on Linux and macOS.

## Check panels and accessories

Run `blender -b --factory-startup --python-exit-code 1 -P blender/tests/test_wraps.py` to check scarf loops, bows, ribbons, movable pins and independent sleeve sizing.

## Blender Extensions submission draft

**Stitches — Atelier**  
Draft flat panels, drape garments and prepare game meshes.

Draw and sew custom panels, fit garment blocks, stamp artwork, animate fasteners and prepare a fixed-topology export. Use the separate fitting room to study animated cloth on four body types. The extension runs in Blender 5.1. Game engines are optional.

- Upload the Blender extension ZIP from the tested build. Keep the extension ID `stitch_studio` for existing users. Confirm the maintainer name and contact with the repository owner.
- Use the [cover](media/cover.jpg), [button demonstration](media/buttons.gif), [trailer](media/trailer.mp4) and [getting started lessons](../tutorials/README.md). The file permission covers local artwork import and writing exports.
- Check [Blender's extension licensing requirements](https://docs.blender.org/manual/en/4.2/advanced/extensions/licenses.html). Verify rights for every included asset, contributor and dependency. Review [the license boundaries](../LICENSING.md) before distributing a game.
- Validate the archive with `blender --command extension validate path/to/extension.zip`. Test installation into a clean Blender profile. The owner handles submission, responses to reviewers and public release. No approval or independent certification is implied.

## Independent test session

Use a clean install and an avatar you have permission to share. Record OS, Blender version, GPU, package version and whether the scene started empty. Keep the steps and a screenshot of any difference. Include a minimal .blend only if you can redistribute every included asset.

| Exercise | Expected observation |
|---|---|
| Fit and print | [The sample SVG](../tutorials/sprig.svg) stays on the cloth during movement. |
| Rig a jacket | Fasten the middle button first. The sewn panel goes underneath, the opposite edge covers it and the button head remains visible. Check the reverse transition. |
| Drape a scarf | Move a pin on one end, key it and play from rest. Clear the pin and check that the neck stays supported. |
| Freeze and restore | Freeze the bodice with the lower half free. Check the reported count, animate the rig, save and reopen. Restore the original simulation and compare. |
| Exchange | Export an asset with and without runtime data. Import into the destination editor and check dimensions, materials and rig weights. |

Record failures using the [test report template](../.github/ISSUE_TEMPLATE/atelier-test.md). A passing local build does not count as independent testing.

## Builds and repository size

The [Windows workflow](../.github/workflows/build.yml) tests the packaged extension and game projects. The [Linux and macOS workflow](../.github/workflows/platforms.yml) exercises only the Blender package. Inspect the actual logs for each platform before advertising support.

For just the extension, use the Blender ZIP. For source, a shallow, sparse clone can omit historic binaries and unrelated demos.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/GrahamCHill/Blender-Clothing.git
cd Blender-Clothing
git sparse-checkout set blender
python build.py blender
```

Add `runtime godot tools` to the sparse set for the game builds. Existing history is unchanged. Generated clips, benchmark dumps and local ZIPs belong under ignored paths. Replacing files in the current tree does not remove old blobs from Git history.
