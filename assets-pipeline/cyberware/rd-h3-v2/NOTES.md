# RD-H3 v2 — mechanics fix (2026-12-14)

Goal: RD-H3 must make a fist in the MuJoCo lab without looking worse. Parent: `rd-h3` (v1 files untouched).

## What blocked v1 (lab diagnosis)

- **MCPs stuck at 59–68°**: no palm or fingertip was in the way. When flexed, neighbouring fingers' *joint bands* hit each other. Each finger flexes about an axis perpendicular to its own splay, so splayed fingers **converge** in a fist. On top of that, the bands (w + 3.5 mm) were wider than the knuckle spacing (17.5–18.5 mm).
- **Thumb CMC stuck at 6°**: thumb_prox ran into the thenar hex plate on the palm (and the chassis).
- **Every joint jams at 13–17°**: box bands and flat-ended box shells. A box that rotates about a hinge inside another box always digs in.

## What changed and why

| change | why |
|---|---|
| Shell ends rounded in the side profile (`shell.ends: round`, `gap` 3.5 → 4.4) | Two rounded ends centred `gap + r` from the hinge stay clear for flex θ if `gap ≥ r (1/cos(θ/2) − 1)` ≈ 0.56 r at 100°. That is about 4.2 mm for these fingers. |
| Joint bands → **hubs** coaxial with the hinge (`band.shape: hub`, pad 3 → 2) | A cylinder on the hinge axis overlaps the rotating child by the same amount at every angle, so it cannot jam. It also reads as a knuckle. |
| Red light strips → red **caps** on the hub ends | A box strip would jam like the box band did. Caps keep the red accent and are visible from the side and 3/4 views. |
| Fingers 2 mm narrower (16.5/17.5/16.5/14.5), 0.5 mm thinner; knuckles moved 1–2 mm apart (spacing 19.5/20.5/18.5) | Neighbour hubs no longer touch in the fist / MCP-90 pose (M2). |
| Splay **reduced** (index 7→5, ring −5→−3.5, little −12→−9). This deviates from the brief's "more splayed". | More splay means more convergence in a fist. The extra knuckle spacing keeps the fingertip spread about the same as v1. |
| Palm chassis split: palmar half pulled ~8 mm back behind the knuckles (new `anatomy.palm_outline`), dorsal half keeps the v1 outline | The proximal phalanx swings its base through the space under the knuckle. The dorsal half is out of that path and keeps the v1 look. |
| Palm hex plates get their own `outline`, clipped ~15 mm away from the thumb base | The thumb metacarpal swept into the plate at seed [16,14]. |
| Thumb: CMC [30,8,−3] → [32,8,−4], palmar tilt 18 → 20, roll 40 → 32; box CMC housing → **ball** centred on the pivot (`sphere` part) | The thumb flexes more palmar and less across the palm plates. A ball centred on the pivot never jams, whatever the axis. |
| `lab.joint_range_deg` = MCP 0–90, PIP 0–100, DIP 0–80, thumb CMC 0–50, MCP 0–55, IP 0–80 | Typical human active flexion, the same as the lab defaults, now stated explicitly. A cyber hand that matches human ranges can hold human tools. No limit was lowered to pass the tests. |

## Iterations (3 used of 3)

1. First design (all of the above, thumb tilt 24 / z −6 / roll 32): M1+M2 PASS, every finger jam-free, thumb_cmc jammed at 13°. The cause was the hex plate near the thumb base.
2. Plates clipped: all PASS, no jams. Look: side IoU fell to 0.530 because the thumb hung ~15–20 mm further palmar. Mean IoU 0.596.
3. Probed 3 thumb placements closer to v1 (lab only), then took the best: CMC [32,8,−4], tilt 20, roll 32. a near-v1 pose ([31,8,−3], tilt 18, roll 40) jammed CMC at 8°, and tilt 18/roll 36 jammed at 18°. Final build: all PASS, no jams, mean IoU 0.617.

## Metrics (v1 → v2)

| | RD-H3 v1 | RD-H3 v2 |
|---|---|---|
| M1 fist closure | FAIL, max err 38.9° | **PASS**, max err 1.1° |
| MCPs reached (target 81°) | 59.1 / 61.7 / 68.5 / 82.5 | 81.0 / 81.0 / 81.0 / 80.2 |
| thumb CMC reached (target 45°) | 6.1° | **45.0°** |
| M2 self-collision | FAIL, 6 pairs, max 2.29 mm | **PASS**, 0 pairs |
| M3 ROM vs Shadow | PASS (default ranges) | PASS (explicit ranges) |
| clearance jam angle (lab) | 13–17° on every joint | none on any joint |
| strict clearance (new per-pair penetration over the full range)* | >1 mm from 3–17°, up to 12 mm | 0 mm on fingers, 0.9 mm max on thumb CMC |
| IoU dorsal / palm / side / mean | 0.627 / 0.640 / 0.635 / **0.634** | 0.618 / 0.635 / 0.599 / **0.617** |
| triangles / primitives / bytes | 34,560 / 39 / 622,588 | 40,156 / 39 / 717,576 |

\* The lab's clearance metric compares against the *deepest* rest overlap of a joint, so a deep, harmless rest overlap (thumb meta inside the palm chassis, −6.9 mm) can hide new contacts. The strict check measures each part pair separately and reports how much deeper than at rest it gets. It is a scratch script and is not part of the lab.

## Open problems

- IoU dropped 0.017 below v1 (still ≥ 0.60). Most of it is the side view: the thumb is still a bit more palmar than v1. The dorsal loss comes from the thinner fingers. The model is still narrower than the ref (aspect 0.44 vs 0.57). Widening the palm and the knuckle spacing further would help both IoU and clearance.
- Look changes the user should judge: the box bands with red lines became round knuckle hubs with red end caps, and the shells are now pill-shaped.
- No abduction joints (the rig has none), and the thumb is tested alone, as in v0.

## Lessons for future hands

- Anything that sits on a hinge should be rotationally symmetric about that hinge (hub, ball). Anything near a hinge should have rounded ends with a gap of ≥ 0.56 × half-thickness for 100° of flex.
- Flexion converges splayed fingers. Get spread from knuckle spacing, not from splay.
- Keep parent parts out of the swept path of the child's palmar base (pull the palmar palm back behind the knuckles). The dorsal side is free.
- Use the lab diagnosis (which geoms touch) before changing proportions. In v1 the palm was not what stopped the MCPs.
