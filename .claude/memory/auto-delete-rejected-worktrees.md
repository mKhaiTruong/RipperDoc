---
name: auto-delete-rejected-worktrees
description: Auto-delete agent worktrees/branches whose result the user rejected or that failed — no need to ask
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6336bdf8-08a8-4aa0-91cc-50462631fc64
  modified: 2026-12-11T15:23:09.633Z
---

When an agent's result (worktree + its `worktree-agent-*` branch) is rejected by the user or fails the experiment, delete it right away without asking.

**Why:** user wants the repo clean; failed approaches are dropped, not salvaged (see [[cyber-v1-shader-overlay-failed]]).

**How to apply:** remove the `frontend\node_modules` junction first with `cmd /c rmdir` (so nothing follows it into the main node_modules), then `git worktree remove --force` + `git branch -D`. Mention the deletion in the report.
