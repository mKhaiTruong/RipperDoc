# Cyberware params.json — schema v1

One folder per variant: `assets-pipeline/cyberware/<id>/{params.json, meta.json}`.
Build: `build_cyberware.py -- <params.json>` (see `assets-pipeline/tools/README.md`). To create or change a hand, edit **params.json only**. Part types and their keys are listed in the docstring at the top of `assets-pipeline/blender/parts_lib.py`. Read that docstring, not the code.

## Frame and units

- Units: **mm** and **degrees**. Design frame: **X** is lateral (thumb side = +X), **Y** runs along the fingers (wrist joint at y=0, fingers +Y, forearm −Y), **Z** is dorsal (back of hand = +Z, palm = −Z).
- It is a **left hand**. On export the script rotates `export.rotate_z_deg` (180) about Z, scales so the longest side = `export.fit_longest` (0.57), and centres the bbox. The glTF result has Y up = back of hand, +Z = fingers, −Z = wrist, thumb at −X (same frame as `frontend/public/models/hand.glb`).
- Rig: one node per phalanx, with its pivot at the joint. Curl = rotate about local X; positive = flex toward the palm.

## Top level

| key | meaning |
|---|---|
| `schema_version` | `1` |
| `id`, `name`, `organ`, `version` | variant id (folder + renders dir), display name, organ, semver |
| `export` | `glb` (repo-relative output), `fit_longest`, `rotate_z_deg`, `handedness` (info only, geometry is left), `weighted_normal {weight, thresh}` |
| `render` | `samples`; `compare {view: [ref_png, crop_x0]}` for `--render` side-by-sides (view ∈ dorsal, palm, side, three_quarter) |
| `materials` | ordered map `name → {color [r,g,b,a] linear, metallic, roughness, emission?, emission_strength?}`. The order is kept in the glb |
| `anatomy` | skeleton numbers (below) |
| `style` | shared look of fingers/joints/bolts (below) |
| `parts` | ordered list of part specs (below). Order = build order |

## anatomy

- `fingers.<index|middle|ring|little>`: `mcp [x,y,z]` (MCP pivot), `splay` (deg about Z, + = toward the thumb), `w` width, `t` thickness, `L [prox, mid, dist]` phalanx lengths.
- `thumb`: `cmc [x,y,z]`, `splay`, `palmar_tilt` (about X), `roll` (about Y), `w`, `t`, `L [meta, prox, dist]`.
- `rest_flex_deg`: rest flexion of each finger PIP/DIP joint (the thumb uses × `flex_scale`).
- `palm_outline`: convex-ish CCW polygon `[[x,y],...]` of the palm in XY (used by `palm_chassis` and `palm_plates`).

## style

- `taper [mcp, pip, dip, tip]`: finger width/thickness factors at each joint. `tip_thickness`: extra thickness factor at the fingertip.
- `shell {mat, bevel_ratio (× min(w,t)), segments, gap (mm at each joint), tip_overhang, tip_droop (× t), tip_bevel_scale}`.
- `band {mat, length, pad, bevel, segments}`: joint housing (inner size + pad). `light_strip {mat, length, pad, offset, bevel, segments}`.
- `bolt {mat, r, h, segs, bevel, inset}`: default bolt head. `inset` = how far below the shell top the head sits on the phalanges.

## parts (one object per entry)

Common keys: `type`, `mat`, `node` (default `palm`), `frame` (`palm` | `mcp:<finger>` | `thumb_cmc`), `xf` (ops `["T",x,y,z]`, `["R",deg,"X|Y|Z"]`, `["S",x,y,z]`, applied left to right like a matrix product), `mirror_x` (also emit the X-mirrored copy, only for X-symmetric parts), `bolts [[x,y,z]]` + `bolt_r` (bolt heads in the part frame). Keys starting with `_` (e.g. `_what`) are comments and are ignored.

Types: `box`, `tapered_box`, `elliptic_cylinder`, `palm_chassis`, `wrist_connector`, `cable_bundle`, `dorsal_plate`, `metacarpals`, `palm_plates`, `finger_chains`, `thumb_chain`. See the parts_lib docstring for the keys of each type.

Required for a working hand: `finger_chains` and `thumb_chain` (they create the rig nodes). Everything else is optional.

## Output contract

- The glb goes to `export.glb` (or `--out`). The build updates `meta.json` next to params.json (`stats`, `rig.nodes`, `glb`, `script`, `params_file`, and `renders` with `--render`). Other meta keys (`tags`, `replaces`, `rating`) are kept.
- Budget for the web viewer: ≤ 50k triangles, ≤ 40 primitives (one primitive per node × material).
- Change `version` when the geometry changes.
