---
name: ripperdoc-status
description: READ FIRST — RipperDoc current state, active branch, what's waiting on the user, env gotchas. History lives in docs/cyberware/hand.md.
metadata:
  type: project
  modified: 2026-12-14
---

**Now (2026-12-14):** V1 of the cyber hand = 3 sequential Asset-agent steps on branch **`exp/rd-h3-v3`** (from `exp/rd-h3-v2`), variant `rd-h3-v3` → `cyber-hand-mk3-v3.glb`:
1. A — thumb abduction + opposition joints, new lab test M4 pinch (running)
2. Tendon — yellow dorsal cables → MuJoCo tendons; pass = fist driven by tendons only
3. B — polish (bevels, weighted normals, tapered rounded phalanges, plates flush), lab must still pass, ≤50k tris
After each step: report numbers + viewer command, then launch the next. When V1 is accepted: merge into main, push, have the FE agent wire it into the `hexline` variant.

**Where things are**
- Hand: everything (refs, pipeline, metrics, experiment log, lessons) is in `docs/cyberware/hand.md`. Read that first, and append a log row after every hand experiment.
- Side ideas: `docs/IDEAS.md`.
- main = docs + lab v0. Branches: `exp/rd-h3-v2` (v2, user: "a bit better, nothing special"), `exp/panel-rd-h3b` (draft PR #1, parked).

**Waiting on user (old, low priority):** shop menu style (game shop vs fashion shop), thumbnail capture via `/dev/thumbs`.

**Rules**
- Commit + push right after each accepted feature: unpushed work was lost once (2026-12-13).
- The repo is PUBLIC. `docs/design-refs/cyberpunk2077_ref/` must never be committed and is never used as image-to-3D/img2img input.
- User vision: generative AI for medicine/biology (artificial body parts). Store every cyberware with metadata (refs, params, glb, lab report, rating) → future RAG3D corpus.

**Env gotchas**
- Blender 5.3.1 at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (not on PATH). Use Cycles CPU only: Eevee crashes on the Vega iGPU.
- Blender MCP: open Blender, then Connect in the N-panel "MCP for Blender" tab (localhost:9876).
- Lab venv: `assets-pipeline/lab/.venv`. Shadow Hand in `lab/vendor/menagerie` (gitignored).
- Agent worktrees have no node_modules → junction `frontend\node_modules`, and remove it with `cmd /c rmdir` before deleting the worktree.
- Agent cost: ~150–200k tokens per Asset run. Cap loops at ≤3.

Related: [[manager-role-no-code]], [[user-views-in-mujoco-no-renders]], [[docs-are-for-claude]].
