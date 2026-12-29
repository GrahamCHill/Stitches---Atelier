# Fixed-topology motion test 3.8

These are test assets. Each outfit includes a character and shoes, plus separate clothing and attachment objects. CARGO includes the tee. The 86 frames use 85 morph targets per moving mesh at 20 fps, with in-place motion. This is a large animation cache. There is no engine-side cloth or skeletal retargeting in the exports.

The source uses the first subdivision control vertices, fixed triangulation and local correction. The avatar has a fixed rest-pose mask in covered regions of the torso and feet and under the trousers. contacts.json records both masked and original body contact counts. Counts are triangle pairs, not distances. Each frame checks every pair of meshes within each outfit and self crossings of nonadjacent triangles on each garment and accessory. Joined parts such as stitching, zip teeth and soles also count. The source has residual self and body crossings. It is unsuitable for a final release without further fitting.

roundtrip.json contains Blender 5.1.2 import checks. All eight files were reimported into empty scenes. Object names and triangle counts were compared, then world-space bounds, means and standard deviations of triangle corner coordinates were compared at all 86 frames. Set the scene to 20 fps and use FBX animation offset 0. The checks do not establish exact vertex correspondence, texture equivalence or compatibility with any engine. Materials are basic colors.

The add-on Game export panel checks selected meshes and children, including their connectivity and triangle intersections. Select the avatar explicitly to include it. Results go into the Text Editor. The fitting pass for this study runs offline using the repository scripts.

To rebuild from the repository, run sample_game.py and body_regions.py in Fit37-cache.blend. Run game_pass.py in background Blender with arguments -- 17 103. Run make_game.py in Fit37-cache.blend. Run export_game.py and verify_game.py separately in Game38.blend. Run report_game.py with Python. Render frames 17 through 102 in Game38.blend and use encode_game.ps1 to assemble the video.
