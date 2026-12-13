---
name: cyber-v1-shader-overlay-failed
description: "v1 cyberware via shader overlay on organic hand mesh was rejected (looks like stickers); user wants a separate mechanical model, no hover on mech parts"
metadata:
  node_type: memory
  type: project
  originSessionId: 6336bdf8-08a8-4aa0-91cc-50462631fc64
  modified: 2026-12-11T15:49:21.308Z
---

2026-12-11: v1 "máy hóa" experiment — 2 FE agents built procedural shader overlays (panel seams, PCB lines, LEDs, scan-line transition) on the organic `hand.glb`. FPS fine, but user rejected: "nhìn như dán sticker". Approach dropped.

Follow-up same day: C1 (free CC BY "Robot Arm" glb from poly.pizza) = cyberpunk 5 but "looks like a mobile game" → deleted. C2 (hand built procedurally from three.js primitives, finger curl anim, toggle Organic ⇄ Cyber) = better, current best/baseline. Next: D = Blender driven by bpy script (user OK to install Blender). Free cyberpunk models good enough basically don't exist → self-made.

**Why:** painting over organic anatomy can't produce a believable machine silhouette; cyberware needs its own shape.

**How to apply:** cyber parts = separate mechanical models (found CC model or procedurally built from primitives), not overlays. Mechanical parts don't need hover regions/info (fictional; hover is for learning anatomy on organic parts). See [[manager-role-no-code]].
