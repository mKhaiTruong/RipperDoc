---
name: user-views-in-mujoco-no-renders
description: Don't render/screenshot images for the user to judge; give a runnable python command that opens the MuJoCo viewer
metadata:
  type: feedback
---

User (2026-12-14): "bạn ko cần phải tạo ảnh, chụp ảnh cho tốn token, cứ ghi ra file python để tôi chạy, tôi nhìn thẳng trong mujoco hay hơn".

**Why:** reading/generating images costs tokens, and the user judges better interactively in the MuJoCo viewer than from static sheets.
**How to apply:** write commands for the user with Windows backslash paths (`assets-pipeline\lab\.venv\Scripts\python.exe ...`), as the user runs them in PowerShell/cmd (user asked 2026-12-14). For lab/visual comparisons, don't `--record` sheets or Read PNGs. Give the user a one-line command (e.g. `assets-pipeline/lab/.venv/Scripts/python.exe assets-pipeline/lab/compare_view.py --hand <hand.xml>`) or have the agent add a viewer script. Briefs to agents: no comparison PNGs unless asked; numbers + a viewer command instead (Blender renders only if the agent itself needs them for its loop). Related: [[ripperdoc-status]], [[user-robotics-novice-autonomy]].
