# assets-pipeline tools

Run from the repo root (Git Bash). Only one heavy job at a time.

```bash
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"   # has numpy
```

## Build a cyberware variant from params.json (~4 s)

```bash
"$B" -b --factory-startup --python assets-pipeline/blender/build_cyberware.py -- assets-pipeline/cyberware/rd-h3/params.json
#   --out X.glb   write elsewhere (experiments; leaves the shipped glb untouched)
#   --no-meta     do not update <variant>/meta.json
#   --render      + Cycles-CPU renders and ref side-by-sides -> assets-pipeline/renders/<id>/ (~20 s)
```
It prints `CYBERWARE_STATS {"triangles", "primitives", "nodes", "bytes", "bbox_gltf", ...}`.
For an experiment, copy params.json to a scratch dir, edit the copy, then build with `--out <scratch>.glb --no-meta`.

## compare_glb.py: are two glbs geometrically the same?

```bash
"$PY" assets-pipeline/tools/compare_glb.py A.glb B.glb [--tol 1e-4] [--json]
```
It checks triangle and primitive counts, node names, parents and local matrices, the world bbox, and the vertex position sets of each primitive (keyed `node/material`, symmetric Hausdorff). It prints `COMPARE_GLB EQUIVALENT|DIFFERENT ...` and exits 0 when they are equivalent.
Rebuilds are not byte-identical: the exporter can order a few triangle indices differently. So compare geometry, not bytes.
Reference glb: `git show HEAD:frontend/public/models/cyber-hand-mk3.glb > ref.glb`.

## check_cables.py: are the cables and finger bases clean? (~10 s, no render)

```bash
"$B" -b --factory-startup --python assets-pipeline/tools/check_cables.py -- assets-pipeline/cyberware/rd-h3-v3-2/params.json [--json out.json]
```
It poses the digits at 0 / 45 / 90 % flex and prints `CABLE_CHECK {...}`: cable gaps, loose arc stubs, bare colour changes, DIP bend, sleeve, plate and knuckle offsets. The keys are explained in the script docstring. Only for hands with a `tendons` block.

## score_silhouette.py: silhouette score vs the ref sheet (~4 s)

```bash
"$B" -b --factory-startup --python assets-pipeline/tools/score_silhouette.py -- \
    --glb frontend/public/models/cyber-hand-mk3.glb --id rd-h3
#   --ref docs/design-refs/hand/hand_ver2_1.png (default)   --views dorsal,palm,side (default)
#   --out-dir DIR (default assets-pipeline/renders/<id>/masks)   --self-test (ref vs ref, must be 1.0)
```
It prints `SILHOUETTE_LINE <id> IoU dorsal=.. palm=.. side=.. mean=.. | ref/model <view>:<metric>=ref/model ...` and writes `score.json`, `ref_*.png`, `model_*.png`, and `overlay_*.png` (red = only the ref, green = only the model, yellow = both). All PNGs are 256×256.

How it works: the ref is split into 3 views by empty columns (left to right: dorsal, side, palm). Each view is masked by colour distance to the border colour (> 0.035), interior holes are filled, and the result is **mirrored** because the ref is a right hand and the model is a left hand. Model masks are binary alpha renders from orthographic cameras: dorsal, palm, and side seen from the thumb side, with fingers up. Both masks are cropped to their bbox, scaled to the same height (connector base → middle fingertip), and centred.

Metrics (higher IoU is better; for proportions, closer to the ref is better):
- `aspect` = bbox width / length (the width includes the thumb).
- `finger` = middle-finger length / length. It follows the run under the topmost pixel downward until the run is wider than 1.8× its median width (the web).
- `wrist` = narrowest row in 60–90 % of the length / bbox width.

**RD-H3 baseline (2026-12-13):** IoU dorsal 0.627 · palm 0.640 · side 0.635 · mean **0.634**.
Proportions ref/model: dorsal aspect 0.57/0.44, finger 0.30/0.30, wrist 0.43/0.40; palm aspect 0.54/0.44, finger 0.34/0.30, wrist 0.41/0.40.
Sanity checks: self-test = 1.000 on every view. All phalanges ×1.3 → mean 0.575 (dorsal 0.572, palm 0.601, side 0.552).

Caveat: the side view on the ref sheet has the fingers partly curled while the model is straight, so side IoU mostly measures the wrist/palm depth profile. Weight dorsal and palm more.
