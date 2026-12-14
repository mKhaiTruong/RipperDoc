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

---

# RD-H3 v3.1: Tendon step (2026-12-14), same variant, version 3.1.0

Goal: the yellow cables do the work. Before this step they were decoration welded to `palm`, and per-joint motors
moved the fingers. Baseline = the committed step A (c8f4265).

## Design (plain words)

- **4 cables per digit for 3 joints**, like a real hand: 1 extensor (the yellow cable, on the back, opens the
  digit) and 3 flexors on the palm side (close it). `fi` = "intrinsic" (stops at the 1st segment), `fs` =
  "superficial" (stops at the 2nd), `fp` = "deep" (runs to the fingertip). Why 4: a cable can only pull. To hold
  3 joints still you need one more cable than joints, pulling against each other (Jacobsen's n+1 rule). With
  4 cables each finger has one exact pose for any set of cable lengths. The lab checks this ("force-closure
  margin" > 0 at rest and at full flex for every digit).
- **Extensor = yellow cable over guide pulleys.** At each joint it wraps a pulley coaxial with the hinge, so its
  lever stays constant (MCP 0.68 t ≈ 10.5 mm, PIP 0.58 t, DIP 0.50 t). The lever gets smaller toward the tip.
  That difference is what lets the 4 cables lock all 3 joints.
- **Flexors are hidden** inside the shells, like a human flexor sheath under the palm plates. A pulley cannot
  hold a cable on the inner side of a bend: the cable would cut the corner. So they run through **eyelets**
  placed far enough from each joint (`arm·tan((max flex+30°)/2)`) that the two eyelets never meet. The lever
  starts at `arm` and grows with flexion, always on the palm side. First try had the eyelets 2.5 mm from the
  joint: they crossed, the cable got longer again past ~50° (204 wrong-side readings), and the fist failed.
- **Thumb:** the same 4 cables drive CMC flex, MCP and IP. Abduction and rotation (step A) **stay on joint
  motors**. The thumb cable comes in from the side of the ball housing, so a palm **guide** point sits on
  the thumb axis above the ball. Without it the CMC lever was only 6–7 mm, there was no force closure, and
  thumb MCP was off by 5.1°.
- **Drive = pull-only cable servos** (`<general>` on each spatial tendon, force ∈ [−200, 0] N, kp 40 kN/m,
  kv 600). `ctrl` = length change vs rest (0 = rest, so the plain MuJoCo viewer is calm). To make a pose, every
  cable is set to the length it has in that pose. Each cable pulls only if it is longer than its target.
- **DIP/PIP coupling (Shadow J0):** not used. The 4-cable layout makes each joint independently controllable,
  so M5 uses the same per-joint targets as M1.

## Geometry (glb)

- Cables follow the rig: one rope piece per node (palm lead, seg1 yellow, seg2 black "terminal tendon"). Each
  piece wraps **forward around the next joint's pulley** by that joint's max flex (+5°). At rest the arc hides
  under the next piece or inside the next shell. When the joint bends by q, the first q degrees of arc fill
  the gap. In the curled check render the cable visibly wraps the knuckles, with no breaks.
- Black ferrule where the thick palm bundle meets the thin finger cable. Black guide collar mid-proximal
  (thumb: grey, so no new primitive).
- After the PIP the cable is black and thin (terminal tendon). Yellow on the middle segment would have
  added 4 more primitives (48 total).
- Palm bundle ends now = the extensor lead points (`{"tendon": dg}`), up to 1.5 mm lower than before.
- Cables are `"collide": false` (visual only in the lab). The MuJoCo tendons do the mechanics, and a cable
  hull would fake jams.

## Metrics

| | step A (c8f4265) | v3.1 tendon |
|---|---|---|
| M1 fist (joint drive) | PASS 1.1° | PASS 1.1° |
| M2 collisions | 0 | 0 |
| M3 ROM | PASS | PASS |
| M4a / M4b pinch | 1.9 / 2.2 mm | 2.29 / 2.23 mm (PASS; palm bundle hull moved slightly) |
| **M5a tendon-only fist** | — | **PASS 2.5°** (thumb CMC 46.6/45, MCP 47.8/49.5; fingers ≤ 0.3°), 0 collisions |
| **M5b open with extensors** | — | **PASS 0.2°**, 0 collisions |
| M5c length change rest→full flex | — | ext +43/+44/+43/+38/+33 mm (index/middle/ring/little/thumb); fp −31/−32/−31/−27/−21; fs −26..−11; fi −14..−6 |
| M5c wrong-side levers | — | 0 (sweeps: whole digit + each joint alone, 11 steps) |
| M5c force-closure margin rest / full | — | fingers .26–.41 / .15, thumb .28 / .27 |
| M5c max bend | — | PIP pulley 104° (= PIP flex, cable wrapped on the pulley), thumb palm guide 88°, MCP pulley 85° |
| IoU dorsal/palm/side/mean | .618/.635/.599/.617 | .618/.635/.606/**.620** |
| tris / prims / bytes | 40,140 / 39 / 717 KB | **47,640 / 44** / 862 KB |

Primitives 44 > 40: +4 yellow cable pieces on the `<finger>_prox` nodes and +1 on `thumb_meta`. Every other new
piece reuses a material its node already has (black on mid/palm/prox, grey collar on the thumb). Fewer would
mean grey or black cables on the fingers.

## Open

- At rest the black DIP arc shows as a small hook going into the fingertip shell. It reads as "cable enters
  the tip". Hide it if the user dislikes it (shorter arc_extra / insert lower).
- Little-finger `fs` carries 9 N at the fist hold (light palm contact). Info only.
- The thumb guide bends the cable 88°. A real cable wants a bigger radius there, so a pulley could replace
  the point guide.
