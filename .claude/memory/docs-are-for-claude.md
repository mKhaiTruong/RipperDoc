---
name: docs-are-for-claude
description: Project docs/memory are mainly read by Claude, not the user — restructure them freely for tidiness and low token cost
metadata:
  type: feedback
---

User (2026-12-14): most docs and memory in RipperDoc are read by Claude, not by the user, so Claude may reorganize, trim and restructure them freely without asking.

**Why:** the user wants lower token cost and tidy context. Auto-loaded memory (`@` lines) is paid for on every turn.
**How to apply:** keep `@`-loaded memory short (current state only). Move history to `docs/cyberware/hand.md` or similar on-demand docs. Delete duplicates. Write docs in a form agents can read quickly (tables, file pointers). Related: [[ripperdoc-status]].
