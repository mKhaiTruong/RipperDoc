# Experiment: expert panel spec vs single Asset agent (2026-12-13)

**Question:** does a design panel (Designer sees refs → Bio + Mechanic review text-only → Designer merges) produce a better cyber hand than the Asset agent working alone from the refs?

Realism dial 2/5 (cool first, nothing obviously broken; Bio/Mech objections advisory, logged in `spec/decisions.md`).

| | Baseline RD-H3 (Asset alone) | RD-H3b (panel + Asset) |
|---|---|---|
| User blind test (renders X/Y) | — | slightly better ("PS2 → PS2.5") |
| Silhouette IoU mean (dorsal/palm/side) | **0.634** (0.627/0.640/0.635) | 0.600 (0.564/0.582/0.654) — spec deliberately fixes proportions away from the concept art |
| Flex self-check at spec limits | not checked | 4 fingers clean; thumb minor contacts; full fist needs thumb to move aside |
| Tris / primitives / size | 34.5k / 39 / 623 KB | 22.0k / 34 / 578 KB |
| Feasibility labels | — | Bio 19 real / 2 stretch / 5 fiction; Mech 21 / 2 / 3 |
| Tokens | ~152k | ~491k (Designer 104k, Bio 69k, Mech 69k, Asset 249k) |
| Wall time | ~15 min | ~45 min |

**Verdict:** small visual win at ~3× cost. Idea judged good but early: there is no real eval for "hợp lý" yet. Parked on this branch; priority moves to Asset infrastructure (simulation "lab" for eval).

Files: `spec/` (inventory, bio_review, mech_review, design_spec, decisions), `params.json`, `meta.json`, `frontend/public/models/cyber-hand-mk3b.glb`, `assets-pipeline/renders/blind/`.
Cost-cutting ideas if revived: anatomy/mechanics knowledge files written once (reuse), one agent for all roles, direct API calls instead of subagents, Workbench check renders.
