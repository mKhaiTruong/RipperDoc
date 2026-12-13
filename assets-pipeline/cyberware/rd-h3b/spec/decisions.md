# RD-H3b design decisions (Designer, dial 2/5)

Legend: A = accepted, C = compromise, O = overruled. Source B = Bio, M = Mechanic.

| # | Who | Issue | Decision | Why |
|---|-----|-------|----------|-----|
| 1 | B | Palm 0.62 L vs finger 0.36 L reads as mitten | C | Palm 0.55 / middle finger 0.45 (Bio's own fallback was 0.56/0.43). Keeps the chunky gauntlet look, fingers now plausible and the finger budget closes. |
| 2 | B | Tip 30/mid 25/prox 35 split distal-heavy | C | Joint-to-joint 0.195/0.135/0.12 on middle (prox 43%, mid 30%, dist 27%); a slightly long tip keeps the concept's wedge caps. |
| 3 | B | Finger length differences too small | A | Tip z: index 0.96, middle 1.00, ring 0.95, little 0.84. |
| 4 | B | MCP row must be an arc | A | MCP z 0.54/0.55/0.52/0.48 + 0.02 dorsal arch. |
| 5 | B | Thumb hinge copied from finger bends wrong way | A | Thumb chain rolled 60 deg about its axis, own nodes. |
| 6 | B | Thumb CMC at 0.25 L, no pivot | A | CMC at 0.16; thenar split: shells 1-2 fixed, shell 3 on thumb_meta (also M). |
| 7 | B | Thenar shells on dorsal-radial side, wrong place | C | Keep the dorsal-radial scales (concept look) but wrap them round the radial edge and keep the two palmar thenar-edge hex plates. |
| 8 | B | Cables should run on MC2-5 and converge | C | 5 runs converging at the wrist, ending at sockets in the valleys; still tucked under plates for the look. |
| 9 | B | No cable enters the fingers; actuation implied | O | Extra cable primitives not worth the budget; sockets at z=0.50 imply the tendons and actuation lives in the frame (M's story). |
| 10 | B | Rigid palm tiling, no cupping | C | Tiling kept; 2 wider gutters act as flex lines. No CMC4/5 DOF. |
| 11 | B | Thickness: palm 0.25 too thick, wrist 0.17 too thin | C | Palm 0.15 mid / 0.20 thenar peak, tapers to <=0.10 near MCP (also M); wrist bundle 0.20. |
| 12 | B | Finger widths too slim | A | 0.092/0.096/0.088/0.076 (slightly below Bio's 0.10) because of M's lateral clearance; knuckles 0.46. |
| 13 | B | Joint bands need hinge clearance | A | Merged with M #14-#17 below. |
| 14 | B | No wrist joint | O | Rigid wrist at dial 2 (M keep). |
| 15 | B | Mid/prox shell ratios (tip 0.09, prox 0.15-0.17) | A | Prox shell 0.159 on middle; tip cap 0.1075. |
| 16 | M | Band spans both neighbouring shells (interpenetration) | A | Band owned by distal node, octagonal drum r=0.039, 0.006 gap. |
| 17 | M | Palmar shell ends collide when flexing | A | 45 deg x 0.02 chamfer, extra 0.006 shortening, ranges clamped. |
| 18 | M | Finger length budget does not close | A | Re-split with disjoint segments (superseded by #1-2). |
| 19 | M | Layer stack 0.09 > finger thickness 0.064 | A | Spine 0.03 + dorsal 0.022 + palmar 0.016 = 0.068, thickness 0.07. |
| 20 | M | Band + pins wider than finger pitch | A | band = width + 0.004, pins proud 0.006, 0.008 min gap; row 0.46. |
| 21 | M | Deep palm bed blocks MCP flex | A | Bed tapers, plates end at 0.50, pads chamfered. |
| 22 | M | 0.045 cables vs 0.02 plate | A | Channels 0.03 deep + posts 0.05 + socket boxes (new part cable_sockets). |
| 23 | M | Cable slack / bend radius / sockets | A | 1.15x length, R>=0.14, sockets at z=0.50, never across a hinge. |
| 24 | M | Thenar scales interpenetrate | A | 2 fixed, 1 on thumb_meta, 0.008 gap. |
| 25 | M | Thumb tip wider than thumb prox (step) | A | IP band = tip width + 0.006, prox shell tapers up. |
| 26 | M | 14 vs 28 light strips | C | 14 dorsal red kept; palmar amber optional/recessed, dropped if clipping. |
| 27 | M | Metacarpal plates overlap hub (z-fight) | A | Stop at z=0.52, 0.004 lower, 0.008 gutter. |
| 28 | M | Clamp bar vs 5-6 ropes, no seat | A | Bar clearance 0.049, feet on frame rails. |
| 29 | M | palm_cable_stubs is fiction (no function) | O | Kept for look (palmar yellow is part of the concept); labelled fiction. |
| 30 | M | 40 primitives vs ~15 moving nodes | C | Vertex colours (no textures) + 2 prims per node = 34 planned; fallback needs Manager ok. |
| 31 | B+M | Feasibility labels disagree (cables, stubs, pins, rivets, cuff tabs) | C | Kept the more conservative label per part, both recorded. |
