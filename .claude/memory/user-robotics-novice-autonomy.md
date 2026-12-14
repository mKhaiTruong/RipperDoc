---
name: user-robotics-novice-autonomy
description: User has little robotics/sim knowledge; Manager decides technical details of the lab autonomously
metadata:
  type: feedback
---

User (2026-12-14): "tôi ko có nhiều kiến thức lắm đâu, so bạn sẽ phải tự chủ cũng tương đối". User is taking a simulation course (Isaac Lab, MuJoCo, DGX Spark, massive parallel sim) but hasn't finished it.

**Why:** robotics/physics-sim is new to them; they can judge visuals and results, not MJCF/actuator details.
**How to apply:** for the MuJoCo lab, pick technical choices (reference hand, collision proxies, thresholds) yourself and report them in plain words; ask the user only for things they can judge (looks, priorities, cost). Hardware: Surface = MuJoCo CPU only; Isaac Lab needs NVIDIA (G14 RTX 3060 laptop 6 GB is below Isaac Sim min) → rent cloud GPU (Colab for MJX, RunPod/Lambda for Isaac) only when massive sim/RL is needed. Related: [[ripperdoc-status]].
