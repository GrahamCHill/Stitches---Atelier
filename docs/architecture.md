# How a garment reaches the game

```mermaid
flowchart TB
  subgraph B["Blender · GPL-3.0-or-later"]
    pattern["2D panels and seams"] --> live["Live pattern preview"]
    block["Garment blocks"] --> mesh["Editable mesh and UVs"]
    live --> mesh
    mesh --> rig["Pins, closures and attachments"]
    rig --> cloth["Blender Cloth"]
    rig --> proxy["Reduced cloth mesh and pinned border"]
    proxy --> transfer["Transfer free positions to visible mesh"]
    cloth --> export["Game export"]
    transfer --> export
    mesh --> export
  end
  export --> asset["User assets · GLB / FBX and optional cloth data"]
  subgraph E["Game engine integrations · MIT"]
    pose["Animation and skinned rest surfaces"] --> solve["Cloth constraints and contact"]
    solve --> trim["Attach trim to the solved mesh"]
    trim --> draw["Godot / raylib / SDL2 / SDL3"]
    kernel["Shared C++ kernel and optional OpenCL filtering"] --> solve
    adapters["Unity and Unreal adapters"]
  end
  asset --> adapters
  asset --> loader["Project-specific import and binding"]
  loader --> pose
```

The Blender editor, Blender Cloth and the game clients have separate simulation state. The fitting room uses bundled rest meshes and skeletal bindings. A custom garment needs its own import, attachment and constraint setup. A baked clip can play independently of the solver.

- **Authoring** lives in [blender/stitch](../blender/stitch). The [closure rig](../blender/stitch/motion.py) moves panel targets. [Button seating](../blender/stitch/button_cap.py) samples the evaluated fabric in button space.
- **Simulation regions** use [a separate mesh](../blender/stitch/regions.py) to avoid integrating the frozen interior. The visible mesh retains its original order.
- **Runtime** uses [Godot](../godot/live), the [native clients](../tools/LIVE.md) or [adapters](../runtime/README.md). The kernel accelerates the supported paths. The portable fallback has different collision coverage.
- **Measurements** separate simulation throughput from drawing. [Benchmark the supplied dress](../tutorials/06-runtime.md) and [review the limitations](guide.md#dress-physics-at-60-and-120-hz).

[License boundaries](../LICENSING.md) · [Project home](../README.md)
