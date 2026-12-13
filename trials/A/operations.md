# Trial A
Working directory ./trials/A
Only the local input.blend was loaded as source. SHA-256 before and after delivery matched.
 
## Commands, results and timings
1. Get-ChildItem -LiteralPath . -Force | Select-Object Name,Length,LastWriteTime
   Exit 0. Wall time 0.4645 s. Found only input.blend (105043 bytes).
2. Created run.ps1 and inspect_scene.py with Set-Content and ran
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 inspect_scene
   Exit 0. Full shell time 2.8168 s. Blender run 1.0349 s. See inspect_scene.log for the exact Blender invocation and output.
3. Created deliver.py with Set-Content and ran
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 deliver
   Exit 0. Full shell time 3.4358 s. Blender run 1.7357 s. See deliver.log for the exact Blender invocation, output and SHA-256 hashes.

## Verification
The markers share a material but have independent meshes. Assigned dot0 a copy with pure red viewport and Principled BSDF colors. Retained dot1, all original materials (including Unused_keep) and all four editable Boolean modifiers with hidden cutters. The saved .blend was reopened, compared to source, then exported to GLB using visible renderable objects, extras, and evaluated modifiers. Inspected the GLB directly for node membership, extras, positions, materials and geometry. Checked the bore and three recessed slots with ray tests. GLB has three meshes and one action hotspot. No cutter nodes.

## Failures
None. Two Blender runs, both succeeded on first attempt.
