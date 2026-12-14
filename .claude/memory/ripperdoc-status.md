---
name: ripperdoc-status
description: READ FIRST — RipperDoc current state, active branch, what's waiting on the user, env gotchas. History lives in docs/cyberware/hand.md.
metadata:
  type: project
  modified: 2026-12-14
---

**Now (2026-12-14 late):** RD-H3 v3 accepted and merged into main (403d525): thumb opposition (M4 pinch), tendon drive (M5), viewer note mode (`compare_view.py`: double-click + ENTER → `assets-pipeline/lab/feedback.jsonl`; the click path was never tested by an agent). User: "very great progress", a few small nits.
**Next candidates:** (1) B polish, briefed from feedback.jsonl notes (black mesh cut at the finger base, yellow/black continuity, finger roots look like they hang under the palm, DIP hook); (2) FE agent wires v3 into the `hexline` app variant; (3) "fit-to-user" fast path; (4) **The Collector** = a black-market stall/catalog of finished cyberware (params + glb + lab report), which feeds both fit-to-user and the shop UI (see IDEAS). Shop style decided: game black-market stall. Steps A+Tendon cost ~200k + 237k tokens, 13 + 20 min.

**Where things are**
- Hand: everything (refs, pipeline, metrics, experiment log, lessons) is in `docs/cyberware/hand.md`. Read that first, and append a log row after every hand experiment.
- Side ideas: `docs/IDEAS.md`.
- main = docs + lab v0. Branches: `exp/rd-h3-v2` (v2, user: "a bit better, nothing special"), `exp/panel-rd-h3b` (draft PR #1, parked).

**Waiting on user (low priority):** thumbnail capture via `/dev/thumbs`.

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
