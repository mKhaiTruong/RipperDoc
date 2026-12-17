# feedback.jsonl (agents: read this)
The user points the mouse at a part in `compare_view.py` (no click), presses ENTER, types a note in the terminal. One JSON line per note.
Fields: ts, hand ("shadow"/"ours"/null), geom, body, world_point, pose (fist|pinch), cycle_phase (0..1, fist at 0.5),
drive, joints_deg (that hand only), hand_xml, note. `geom: null` = general note.
How to use:
1. Read only lines of hand "ours" without a `resolved` field; group by `geom`/`body`, use pose + joints_deg to see the context.
2. Fix them (hand_xml tells which variant); "shadow" notes are "like this" references.
3. Mark done by rewriting that line with `"resolved": "<commit or variant>"` (keep the rest). Never delete lines.
