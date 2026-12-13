---
name: ripperdoc-status
description: Handoff for the next Manager session — where RipperDoc stands as of 2026-12-11 and what is waiting on the user
metadata:
  node_type: memory
  type: project
  originSessionId: 6336bdf8-08a8-4aa0-91cc-50462631fc64
  modified: 2026-12-11T18:43:05.814Z
---

**State as of 2026-12-11** (main at 7afbafc, NOT pushed):
- 49d918c feat(assets): RD-H2 Blender hand — `assets-pipeline/blender/cyber_hand_mk2.py` (parametric bpy, deterministic) → `frontend/public/models/cyber-hand-mk2.glb`, 24k tris, 16-node finger rig, materials shell/frame/joint/cable/light. Doc: `assets-pipeline/cyber-hand-mk2.md`.
- 171e65f feat(frontend): shop structure. `/organs/hand` = product menu (Organic · RD-H1 Lattice Grip · RD-H2 Foundry Grip); `/organs/:id/:variantId` = product page. Organic: hover + locked Customize. Cyberware: no hover, no customize. Single-variant organs redirect to `/organs/<id>/organic`. Data in `src/data/organs.ts` (variants) + `src/data/variants.ts`.
- 7afbafc docs: frontend/CLAUDE.md theme section fixed; `.claude/worktrees/` ignored.
- RD-H1 = hand from three.js primitives (6 draw calls). RD-H2 renders ~70 draw calls (54 glb primitives + edges) — merge/optimize only if RD-H2 is chosen.

**Experiment history (hand cyberware):** shader overlay → "sticker" ❌ (deleted); free CC BY glb → "mobile game" ❌ (deleted); RD-H1 procedural = baseline; RD-H2 Blender ≈ same as RD-H1, user couldn't say it's better — kept for visual comparison. Root cause: agents invent the same generic cyberpunk motifs → missing a **design**, not technique. See [[cyber-v1-shader-overlay-failed]].

**Waiting on the user:**
1. Rate RD-H1 vs RD-H2 in-app.
2. Draw a reference sheet for the mech hand (top + side orthographic views, callouts, 2–4 mood images with "what I like") → `docs/design-refs/hand/`. Then: Asset agent rebuilds via the Blender pipeline from that sheet.
3. Reference (screenshots / CodePen) for the shop menu look ("looks quê" now) → restyle later. Ask: game shop vs fashion-shop style was never answered.
4. Capture thumbnails: dev server → `/dev/thumbs` → Capture all (WebP into `public/thumbs/`; menu cards show ⚙️ until then).

**Env notes:** Blender 5.3.1 at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (not on PATH). Agent worktrees lack node_modules → brief them to junction `frontend\node_modules` to the main repo's (remove junction with `cmd /c rmdir` before deleting a worktree, see [[auto-delete-rejected-worktrees]]). Leftover empty folders may remain in `.claude/worktrees/` (locked); harmless. `test.png` at repo root is the user's, untouched. Token cost per agent run ~90–140k; cap render loops (≤3) for Blender work.

**Update 2026-12-12:**
- Blender MCP installed: addon (ahujasid/blender-mcp v2.3, localhost, telemetry off) enabled in Blender 5.3; MCP server `blender` = `uvx blender-mcp`, local scope, DISABLE_TELEMETRY=true. Tools appear only after a Claude Code restart, with Blender open + "Connect" in the N-panel "MCP for Blender" tab.
- Decision: chosen direction = pipeline lai (AI concept → image-to-3D rough mesh → agent rebuilds in Blender, render-check each step via MCP). Baseline = RD-H1. `test.png` = Cyberpunk 2077 Kerenzikov screenshot: mood ref only, never image-to-3D/img2img input (would copy game art). User makes concept from a text prompt instead.
- RD-H3 refs ready in `docs/design-refs/`: `back_hand_1.png` = DORSAL (label RD-H3, yellow cables), `front_hand_1.png` = PALM (black hex plates), `concept_hand_1.png` = 1536x1024 sheet. ChatGPT-made from our own text prompt. Crops differ in width/scale → align by height (wrist base → middle fingertip). Side view of the sheet is broken (pose mismatch) → ignore it.
- Hunyuan3D-2mv tried by user → ugly (expected for hard-surface). Dropped. New plan: Asset agent uses front/back as orthographic blueprint image planes in Blender, models parametric bpy parts to match, renders same camera via Blender MCP and compares (≤3 loops) → `cyber-hand-mk3.glb` (RD-H3). Compare vs RD-H1 in app.
- 2026-12-12: RD-H3 built (`cyber_hand_mk3.py` → `cyber-hand-mk3.glb`, 25k tris, 40 prims, 669 KB, left hand like mk2 = MIRROR 1). Layout matches ref (overlay renders in `assets-pipeline/renders/rd-h3/`), but surface still blocky/toy (boxy fingers, floating plates, flat hex plates). Files copied into main uncommitted (+CREDITS row). FE agent wiring RD-H3 into shop menu on main. User verdict: RD-H3 "đẹp hơn đáng kể" (RD-H1 ≈ PS1, RD-H3 ≈ PS2) → committed 9981144 (variant id `hexline`, not pushed). RD-H3 = new baseline. docs/design-refs/ still untracked (~5.6 MB; user hasn't decided whether to commit).

**Next: RD-H3 polish ("làm mềm, real hơn", PS2 → real)** — proposed 2026-12-12, user said note it, not started yet:
- A: bevel + weighted normals on all hard edges (biggest win; tris → ~40–50k).
- B: forms: tapered fingers, rounded phalanges, plates seated flush on the body (no floating layers), rounder cable runs (script-only, no runtime cost).
- C: baked detail: normal map (panel lines, cable braid, hex plate rim highlight) + AO in gaps + PBR roughness variation (+1–2 MB textures in glb).
- Recommended: round 1 = A+B via Asset agent (≤50k tris, ≤40 primitives, ≤3 render loops, overwrite cyber-hand-mk3.glb, old one stays in git for comparison); round 2 = C only if round 1 works. Metric: user compares old vs new RD-H3 in app at the same angle. Waiting for user "go" on round 1.
- Blender MCP: open Blender + N-panel "MCP for Blender" → Connect (localhost:9876) before starting.

**2026-12-13 (Surface): LOST WORK.** Repo at `D:\projects\Dreams\RipperDoc` is a fresh clone of origin (626a9bc). Commits 49d918c/171e65f/7afbafc/9981144 were never pushed → RD-H2, RD-H3 (`cyber_hand_mk2/3.py`, glbs), shop menu/product pages, `docs/design-refs/` are gone (searched D: + C:, no copies). Surface setup redone same day: Blender 5.3.1 (winget), blender-mcp addon enabled (telemetry off), MCP `blender` re-added (local), `npm ci` done. Refs go to `docs/design-refs/hand/`. Only this memory survives as spec.
**Rule from now:** Manager commits + pushes RipperDoc right after each accepted feature (agents still don't push).
**User vision (2026-12-13):** dream project = apply generative AI to medicine/biology, a bit "ảo" — e.g. designing artificial body parts. Cyberware hand is the first instance.
**Decision 2026-12-13:** user chose A (rebuild RD-H3 from refs, then polish A+B). Generative-from-scratch (B) rejected: user wants reference-based generation = RAG over images+meshes later. So every cyberware must be stored with metadata (ref imgs, glb, renders, params, tags, user rating) → future retrieval corpus (CLIP embeddings).
**2026-12-13 later:** RD-H3 rebuilt by Asset agent (`cyber_hand_mk3.py`, 34.5k tris, 39 prims, 608 KB, left hand, 16-node rig, `assets-pipeline/cyberware/rd-h3/meta.json` with `replaces` anatomy map). Committed+pushed 83b8fb9. Cost ~152k tokens / 15 min. Verdict: still PS2 (boxy rounded shells, flat cables, no black finger frame). Eevee crashes on Vega iGPU → Cycles CPU. `docs/design-refs/` NOT committed (repo is PUBLIC; Kerenzikov.png must never be committed). FE agent (sonnet, lean brief) wiring Organic ⇄ Hexline switch on `/organs/hand?variant=hexline`.
**Parked experiment (user agreed idea, said don't run yet — token cost):** "expert panel" (Bio + Mechanic + Designer agents write a design spec → Asset builds mk3b) vs single Asset agent, blind A/B. Make it cheaper before running (e.g. one agent writing all 3 role sections, sonnet).
**Panel experiment design (user decisions 2026-12-13):** flow = [0] measure tool → [1] Designer (only one that sees images) → inventory.json in anatomical-landmark terms → [2] Bio + [3] Mechanic (text-only, parallel) → [4] Designer merges → params.json + decisions.md → [5] Asset builds (IoU loop ≤3). 1 debate round. Manager only relays files. A **realism dial** (fantasy ↔ plausible, 1–5) is an input; V1 = low (cool > hợp lý). In V1 Bio/Mech objections are advisory: design is still built and shown, objections + reasons logged in decisions.md. Score both "đẹp" (user blind rating + IoU) and "hợp lý" (rubric checklist). Real app later → real agents (Claude API/Agent SDK), not now. Refactor (parts_lib + params.json + IoU scorer) launched first as prerequisite.
**Refactor done (2026-12-13, pushed):** `build_cyberware.py -- <params.json>` + `parts_lib.py` (11 part types, 50-line docstring summary) + `cyberware/SCHEMA.md` + `tools/compare_glb.py`, `tools/score_silhouette.py`. Rebuild identical (Hausdorff 0, verified by Manager). Baseline IoU RD-H3: dorsal 0.627 / palm 0.640 / side 0.635, mean **0.634**; model narrower than ref (aspect 0.44 vs 0.57). Cost 145k tokens (estimate was 100k). Waiting: user confirm panel experiment at realism 2 + separate judge agent.
**Eval idea parked (user 2026-12-13):** plausibility scoring not built. User doubts both AI judges and hand-made formulas for fictional parts; the real proof would be a "lab" = physics sim where the cyberware is powered and must open/close/grasp/throw (keywords: MuJoCo, grasp success rate, DexGraspNet). Later. Candidate script checks if ever needed: phalanx ratios vs anatomy, joint pivots at MCP/PIP/DIP, no floating parts, 90° flex without collision, fist closure, cables dorsal to joint axis (hidden from the panel).
**Panel experiment: YOLO (no plausibility judge).** Compare = user blind look + IoU + tokens. Output variant id `rd-h3b`, specs in `assets-pipeline/cyberware/rd-h3b/spec/`.
**Panel experiment result (2026-12-13):** blind test X=rd-h3, Y=rd-h3b → user: new one slightly better ("PS2 → PS2.5"). IoU 0.634 → 0.600 (deliberate proportion fixes). Cost ~491k tokens / ~45 min vs baseline ~152k / 15 min. User: idea good but early → parked as **draft PR #1** (branch `exp/panel-rd-h3b`, includes EXPERIMENT.md, mk3b glb, parts_lib new part types, FE `hexline-b` variant). main does NOT have mk3b.
**New priority (user):** Asset-agent infrastructure = simulation "lab" (robot/physics test bench) so cyberware can be built and tested for eval. Brainstorming next.
**Session end 2026-12-13:** ideas parked in `docs/IDEAS.md` (whole project vs subtopics Lab/Agents/Assets/App). Next session: start the MuJoCo lab, smallest step = open/close fist (pose tests) for RD-H3 + a real Menagerie robot hand as calibration; params.json → glb + MJCF from one source. Cable check parked.
