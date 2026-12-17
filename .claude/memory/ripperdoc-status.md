---
name: ripperdoc-status
description: READ FIRST — RipperDoc current state, active branch, what's waiting on the user, env gotchas. History lives in docs/cyberware/hand.md.
metadata:
  type: project
  modified: 2026-12-17
---

**Now (2026-12-17):** RD-H3 v3.2 (`rd-h3-v3-2`, clean joins) accepted and merged into main; user sees it as about the same as v3. Next = EMG POC (see IDEAS). Before that: RD-H3 v3 (403d525): thumb opposition (M4 pinch), tendon drive (M5), viewer note mode (`compare_view.py`: point the mouse at a part + ENTER → `assets-pipeline/lab/feedback.jsonl`; no click since 2026-12-17). User: "very great progress", a few small nits.
**Next candidates:** (1) **EMG → hand POC** (`poc/2026-12-17-emg-gesture/`: RF 0.909 = preliminary GO; waiting for the user to run `kaggle_emg.ipynb` and send back summary.json/md; then the MuJoCo replay demo; Ninapro DB5, user's choice 2026-12-17: focus on ML, their strength); (2) FE agent wires v3.2 (app still uses the v1 glb) into the `hexline` app variant; (3) "fit-to-user" fast path; (4) **The Collector** = a black-market stall/catalog of finished cyberware (params + glb + lab report), which feeds both fit-to-user and the shop UI (see IDEAS). Shop style decided: game black-market stall. Steps A+Tendon cost ~200k + 237k tokens, 13 + 20 min.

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
