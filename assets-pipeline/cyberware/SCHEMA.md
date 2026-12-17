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
- Optional `thumb.dof` (RD-H3 v3): extra hinge DOF on an existing rig node, e.g. `[{"joint": "thumb_cmc_abd", "node": "thumb_meta", "axis_palm": [x,y,z]}, {"joint": "thumb_cmc_rot", "node": "thumb_meta", "axis": [0,1,0]}]`. `axis_palm` = design frame at rest (converted to the node's rest-local frame), `axis` = node-local. Applied in list order **before** the node's own flex hinge: `node.local = rest @ R(q1,a1) @ R(q2,a2) @ R(flex, -X)`. No geometry change and no new rig nodes (the 16 node names stay). The build writes the axes to `meta.json` `rig.dof` (`axis_design_local`, `axis_gltf_local`, `range_deg`). In glTF: `node.quaternion = rest_q * q(axis_gltf_local[0], q1) * q(axis_gltf_local[1], q2) * q(+X, curl)` (positive angles = right-hand rule). Ranges for the lab: `lab.joint_range_deg[<joint>]`.
- `rest_flex_deg`: rest flexion of each finger PIP/DIP joint (the thumb uses × `flex_scale`).
- `palm_outline`: convex-ish CCW polygon `[[x,y],...]` of the palm in XY (used by `palm_chassis` and `palm_plates`).

## style

- `taper [mcp, pip, dip, tip]`: finger width/thickness factors at each joint. `tip_thickness`: extra thickness factor at the fingertip.
- `shell {mat, bevel_ratio (× min(w,t)), segments, gap (mm at each joint), tip_overhang, tip_droop (× t), tip_bevel_scale}`.
- `band {mat, length, pad, bevel, segments}`: joint housing (inner size + pad). `light_strip {mat, length, pad, offset, bevel, segments}`.
- `bolt {mat, r, h, segs, bevel, inset}`: default bolt head. `inset` = how far below the shell top the head sits on the phalanges.
- Optional **knuckle keys** (RD-H3 v2; leave them out and the build is exactly v1):
  - `shell.ends`: `"box"` (default) | `"round"` = phalanx and thumb-metacarpal shells get rounded ends in the side profile (`round_ratio` 1.0 = half-circle, `arc_segs` per quarter, default 4). With `gap` ≥ ~0.55 × shell half-thickness, a shell can flex 100° about its hinge without its collision hull sweeping into the neighbour.
  - `band.shape`: `"box"` (default) | `"hub"` = joint housing is a cylinder coaxial with the hinge (`hub_ratio` × t/2 radius, default 0.75; length w + `pad`; `hub_segs`). A coaxial hub never jams the joint.
  - `light_strip.shape`: `"box"` (default) | `"caps"` (hub mode) = red discs on both hub ends (`cap_ratio` × hub radius, thickness `length`, `protrude` mm, `cap_segs`).

## parts (one object per entry)

Common keys: `type`, `mat`, `node` (default `palm`), `collide` (default true; false = visual only in the MJCF), `frame` (`palm` | `mcp:<finger>` | `thumb_cmc`), `xf` (ops `["T",x,y,z]`, `["R",deg,"X|Y|Z"]`, `["S",x,y,z]`, applied left to right like a matrix product), `mirror_x` (also emit the X-mirrored copy, only for X-symmetric parts), `bolts [[x,y,z]]` + `bolt_r` (bolt heads in the part frame). Keys starting with `_` (e.g. `_what`) are comments and are ignored.

Types: `box`, `tapered_box`, `elliptic_cylinder`, `sphere`, `palm_chassis`, `wrist_connector`, `cable_bundle`, `dorsal_plate`, `metacarpals`, `palm_plates`, `finger_chains`, `thumb_chain`, `tendons`. See the parts_lib docstring for the keys of each type.

`palm_chassis` and `palm_plates` accept an optional `outline` that overrides `anatomy.palm_outline` (e.g. a palmar half pulled back behind the knuckles).

Required for a working hand: `finger_chains` and `thumb_chain` (they create the rig nodes). Everything else is optional.

## tendons (optional, RD-H3 v3.1)

Cables that drive the fingers. One block feeds both the glb cables (part `tendons`) and the MuJoCo tendons (`lab/export_mjcf.py`), through `parts_lib Build.tendon_routes()`. Without it, the build is the same as before.

- `digits`: which digits get cables (`index` … `little`, `thumb`). Each digit has 3 joints: MCP/PIP/DIP (thumb: CMC/MCP/IP). `t` = digit thickness.
- `extensor`: dorsal cable, crosses all 3 joints over guide pulleys of radius `arm[j] × t` (constant lever), inserts on the distal segment at `insert × L3`. `lead` = palm anchor in the joint-1 frame (mm), `default` or per digit; `guide` = optional extra palm point per digit.
- `flexors`: palmar cables `[{name, insert (segment 1..3), arm [per crossed joint] (× t), at}]`. They run through eyelet sites placed `max(eyelet.min, arm × tan((max flex + eyelet.margin_deg)/2))` mm before and after each joint, so the cable stays on the palmar side over the whole range. `back` = mm behind joint 1 where the cable starts.
- `drive {kp N/m, kv N·s/m, fmax N}`: one pull-only servo per cable. `ctrl` = length change vs rest (m).
- Part `tendons` (keys in the parts_lib docstring) draws the extensors: one rigid rope piece per rig node plus an arc around the next pulley, `"collide": false`. A `cable_bundle` target `{"tendon": "<digit>"}` ends at that digit's lead point.

- Optional **clean-join keys** (RD-H3 v3.2; leave them out and the build is exactly v3). Part `tendons`: `arc_split`, `crimp`, `gland`, `saddle`, `boss`, `palm_end`, `hidden_run`, `ferrule.digits`. Part `metacarpals`: `end_z`, `hub_ratio`, `bolt_at`. Style: `bolt.phalanx`, `shell.round_fit`. Details in the parts_lib docstring.
- `flexor_wrist {anchor, tunnel, tunnels {<digit>}, dx {<digit>: [anchor, tunnel]}}` (v3.2, palm frame, mm): the hidden flexors start at the wrist connector and pass the carpal tunnel before `back`.

## lab (optional)

`lab.joint_range_deg {mcp, pip, dip, thumb_cmc, thumb_mcp, thumb_ip: [lo, hi]}`: joint limits in degrees, relative to the rest pose, used by `assets-pipeline/lab/export_mjcf.py`. Without them the exporter uses default human ranges. Extra DOF from `anatomy.thumb.dof` use their joint name as key (e.g. `thumb_cmc_abd`; default `[0, 45]`).

## Output contract

- The glb goes to `export.glb` (or `--out`). The build updates `meta.json` next to params.json (`stats`, `rig.nodes`, `glb`, `script`, `params_file`, and `renders` with `--render`). Other meta keys (`tags`, `replaces`, `rating`) are kept.
- Budget for the web viewer: ≤ 50k triangles, ≤ 40 primitives (one primitive per node × material).
- Change `version` when the geometry changes.
