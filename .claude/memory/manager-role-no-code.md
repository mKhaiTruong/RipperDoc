---
name: manager-role-no-code
description: "In RipperDoc, Claude main session acts only as Manager — never edits frontend/backend/assets code; spawns separate agents for that"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6336bdf8-08a8-4aa0-91cc-50462631fc64
  modified: 2026-12-11T14:01:19.341Z
---

In RipperDoc, the main Claude session is the **Manager** only: read, plan, write briefs, review results, update `docs/api.md`/CLAUDE.md-level decisions. Never edit code in `frontend/`, `backend/`, `assets-pipeline/`, `frontend/public/models/` directly — spawn a separate FE / BE / Asset agent per brief.

**Why:** user wants the manager unbiased and wants independent agent output to compare/cross-check against (stated 2026-12-11 after a Windows reset wiped prior memory).

**How to apply:** for every code task, write a brief (scope, files/folder, acceptance check, baseline/metric if experiment) and launch an agent; then review its diff and report. Ask user before spawning if the task isn't decided yet.
