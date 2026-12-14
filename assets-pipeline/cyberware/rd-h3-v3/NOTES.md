# RD-H3 v3 — thumb opposition (2026-12-14)

Goal: the thumb can swing across the palm and pinch (V1 step A). Parent: `rd-h3-v2` (v2 files untouched, v2 rebuild
verified EQUIVALENT with `compare_glb.py`, Hausdorff 0).

## Joint layout (thumb CMC = 3-DOF ball joint)

All three hinges share the CMC pivot, which is also the centre of the existing black ball housing (`sphere` part).
Applied in this order (proximal → distal), the same in MuJoCo (3 joints in body `thumb_meta`) and in the glb rig
(`thumb_meta.local = rest · R(abd) · R(rot) · R(flex)`):

| joint | axis | range | what it does |
|---|---|---|---|
| `thumb_cmc_abd` (new) | palm frame `[-0.81, 0.47, 0]` = thumb direction × palm normal | 0..60° | palmar abduction: lifts the thumb off the palm plane (toward −Z) |
| `thumb_cmc_rot` (new) | metacarpal long axis (local +Y) | −15..60° | opposition: axial rotation of the metacarpal (pronation). It turns the flex plane of CMC/MCP/IP, so the same curl now sweeps **across** the palm toward the fingertips instead of into it |
| `thumb_cmc` (v2) | local −X | 0..50° | flexion (unchanged) |

Why this layout: it is the Shadow Hand idea (THJ5 rotation + THJ4 flexion at the base, Shadow uses ±60° rotation)
plus a palmar-abduction hinge so the thumb can clear the palm before swinging across. Three hinges on one pivot
inside an existing ball reads mechanically right (a ball joint) and adds **no geometry, no primitives, no rig
nodes**. Rotation is the hinge that does most of the work: every pinch uses 58–60° of it. Abduction adds
6–19° for index/middle and 34–46° for ring/little.
No thumb-MCP abduction: M4a/M4b pass without it, so it was left out (less to animate, fewer jams).

## Geometry changes

- **Palm hex plates:** the thenar edge of the plate outline was cut back (`[12,-3],[22,16],[43,62]` →
  `[4,-3],[12,14],[26,40],[43,64]`), so the two plates next to the thumb are smaller. Reason: with a per-pair
  check, v2's thumb metacarpal already sank 7 mm into the plate at CMC flex 41–50°. The old lab check missed it
  because it compares the minimum distance over all pairs, and the meta's deep rest overlap with the chassis hid
  it. v3: every thumb hinge alone is jam-free over its full range.
- Tried and dropped: a black "swivel collar" ring at the metacarpal base (to show the rotation). It jammed
  against the palmar chassis at CMC flex 20–30° (1.1 mm), added a 40th primitive, and lowered the CMC workspace
  check from 73 % to 70 %. The ball housing already explains the motion.

## Lab changes (shared, apply to every hand)

- `handlab.pinch_ik`: damped-least-squares IK. It moves thumb (flex + extra) + finger flex hinges, aims for a
  1.5 mm tip gap, and pushes apart (a) every non-adjacent contact > 0.5 mm, including the two tips, and (b) every
  parent/child hull pair pressing > 0.5 mm deeper than at rest (the sim ignores parent/child contact, but a real
  build would not). It starts from 8 seeds and keeps the best.
- `run_tests.py` M4: IK targets → the same PD ramp (1 s) + hold (1 s) → final tip-to-tip distance. PASS if ≤ 5 mm,
  with no other contact > 1 mm and no parent/child "jam" > 1 mm. The tip point is the end-cap centre of the distal
  collision hull.
- `clearance` (info) now checks each pair separately (strict). New result: v2 `thumb_cmc` jams at 41°. On
  v2 and v3, `middle_pip` touches at exactly 100° (the range end, beyond the 90° fist target).

## Metrics

| | Shadow (calib.) | RD-H3 v2 | RD-H3 v3 |
|---|---|---|---|
| M1 fist (max err) | PASS 4.0° | PASS 1.1° | PASS 1.1° |
| M2 collisions | 0 | 0 | 0 |
| M3 ROM | PASS | PASS | PASS |
| **M4a thumb–index tip gap** | PASS 2.5 mm | FAIL 6.3 mm | **PASS 1.9 mm** |
| **M4b thumb–middle** | PASS 2.4 mm | FAIL 25.7 mm | **PASS 2.2 mm** |
| M4 ring / little (info) | 3.6 / 15.6 mm | 50.2 / 46.7 mm | 3.7 / 4.5 mm |
| thumb DOF | 5 | 3 | 5 (3 at CMC) |
| jams (strict clearance) | THJ1 86° | thumb_cmc 41°, middle_pip 100° | middle_pip 100° |
| CMC workspace jam-free (6×6×6 grid, info) | — | 5/6 (flex only) | 157/216 = 73 % |
| IoU dorsal / palm / side / mean | — | .618/.635/.599/**.617** | .618/.635/.599/**.617** |
| tris / prims / bytes | — | 40,156 / 39 / 717,576 | 40,140 / 39 / 717,288 |

The remaining 27 % of the CMC grid that jams is mostly "rotate + flex without abduction". That swings the
metacarpal through the palmar chassis. The palm is in the way, as it is on a human hand. The IK avoids it by
abducting first.

## Open problems

- The pinch is tip-to-tip with the thumb IP almost straight in the middle pinch. It works, but it does not look
  like a human pad-to-pad pinch. A pad-orientation term could be added to the IK later.
- The opposition rotation runs near its 60° limit in every pinch. If the user wants a more human thumb
  (~20° axial rotation), the abduction axis or the thumb `roll` has to change instead.
- Fingers still have no abduction (spread).
