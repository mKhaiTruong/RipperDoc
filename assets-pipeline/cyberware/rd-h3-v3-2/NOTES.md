# RD-H3 v3.2: clean joins (2026-12-17)

Parent: `rd-h3-v3` (3.1.0, untouched; rebuild EQUIVALENT, Hausdorff 0, exported MJCF identical). Polish only: same design,
colours and joint layout. New behaviour sits behind optional keys (parts_lib docstring, "OPTIONAL CLEAN-JOIN KEYS").

## What was wrong (measured on v3 with `tools/check_cables.py`) and the fix

| item | cause in v3 | fix |
|---|---|---|
| Cut edge at the finger base | (a) the bundle-end ferrule was only partly outside the metacarpal (57-67 % of its rim = black crescent); (b) the palm hex plates stuck out 1.75 mm past the chassis with a square edge | ferrule hidden (thumb keeps it), one `gland` ring where the cable leaves the metacarpal; plate front edge pulled back ~6 mm |
| Cable looks broken | **no real gap** (max 0.24 mm). Each cable piece carries the arc it needs for a fist, and at rest that arc forked off the cable: 46 mm of loose stubs in all. Yellow also turned black bare at the PIP | `arc_split [0,1,1]`: MCP arc hidden in the metacarpal, PIP arc inside a small grey `saddle`; yellow -> black inside a `crimp` sleeve at 70 % of the proximal segment |
| Fingers hang under the palm | metacarpal tops ended 10.5-14.8 mm above the finger tops, and a black chassis shelf covered the MCP hubs | metacarpals slope to the knuckle (`end_z`), shelf pulled back 4-9 mm, MCP hubs ratio 0.75 -> 1.08, MCP z +2 (index/middle/ring) and +1.3 (little) |
| DIP hook | 48-59 deg of cable bend visible before it dived into the tip shell | `boss`: the cable runs straight into a small anchor on the tip shell |
| Flexors (lab) | started 20 mm behind each MCP, in mid palm | `tendons.flexor_wrist`: wrist connector -> carpal tunnel -> old start point |

Also: no bolt heads under the cables, little middle shell gets its bevel back (`round_fit`), metacarpal bolts clear of the plate skirt.

## Lessons

- Raising the little MCP by 2.5 mm pushed its tip 3.3 mm into the hypothenar plate: M5a FAIL 9.6 deg. Fixed with +1.3 mm
  and 1.5 mm thinner palm plates. The little finger is the one with no spare palm clearance.
- Moving the thumb guide from y=4 to y=-3 raised its bend from 88 to 100 deg and lowered force closure -> kept v3's guide.
- Splitting the PIP arc half/half still leaves a visible stub in the gap between the shells. Hiding it needs a cover.
- `rope()` uses uniform Catmull-Rom: a long straight step next to short arc steps makes small kinks. Sample evenly.

## Metrics: v3 and v3.2 run with the same commands

| | v3 | v3.2 |
|---|---|---|
| M1 / M2 / M3 | 1.1 deg / 0 / PASS | 0.9 deg / 0 / PASS |
| M4a / M4b (ring / little info) | 2.29 / 2.23 (3.67 / 4.54) mm | 2.20 / 2.24 (3.89 / 4.62) mm |
| M5a / M5b | 2.5 / 0.2 deg | 2.5 / 0.2 deg |
| finger force-closure margin at rest (info) | .26-.41 | .19 (still > 0; full flex same .147) |
| IoU dorsal / palm / side / mean | .618 / .635 / .606 / .620 | .617 / .635 / .595 / .616 |
| tris / prims / bytes | 47,640 / 44 / 862,392 | 48,432 / 45 / 882,348 |

+1 primitive = black cable on `thumb_meta` (needed for the yellow -> black crimp on the thumb).

## Open

- The thumb cable is only drawn up to where it dives under the thenar armour (`hidden_run`); the MuJoCo route keeps the guide point.
- `check_cables.py` poses flexion only. Cables during thumb abduction / opposition were not checked (same rig as v3).
- The little finger still sits 3.9 mm below the chassis top (v3: 5.2).
