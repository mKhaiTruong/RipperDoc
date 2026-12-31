# RipperDoc: Ideas

Parking lot for ideas. Status: 💭 idea · 🔬 experimenting · ✅ done · 🅿️ parked · ❌ dropped

## 🌍 Whole project

- 💭 **Vision**: generative AI × medicine/biology. Fictional cyberware first (fun app), real use later. Example: the same pipeline retrieving and adapting open prosthetic-hand designs instead of fictional parts.
- 💭 **RAG3D**: every cyberware is stored with ref images, params.json, glb, renders, tags, `replaces`, `feasibility` and user `rating` (in `meta.json`). When the library is big enough, retrieve similar parts with CLIP image/text embeddings, then vary their params. Keywords: CLIP embedding, Phidias reference-augmented 3D, part-based shape assembly, FAISS.
- ✅ **Anatomy-grounded cyberware**: each mechanical part maps to the anatomical structure it replaces (`replaces` in meta.json). Use it later in the app hover ("replaces: extensor tendons").
- 💭 **Realism dial (1–5)**: input to the design team. 1 = pure fiction, 2 = cool first but nothing obviously broken (V1), 5 = an engineer signs off. It sets how much Bio/Mechanic objections count.
- 💭 **Feasibility labels per part**: 🟢 real (an analogue exists) / 🟡 stretch / 🔴 fiction, each with a one-line reason. No percentages. Show them in the app. Check them later in the lab.
- ✅ **Process rule**: commit + push right after each accepted feature (lost RD-H2/H3 once because of unpushed commits).

## 🧪 Subtopic: Lab (physics simulation, MuJoCo)

- 💭 **Goal**: eval by observation. Plug the cyberware in and watch it: open/close, grasp, release, hold/lift, pinch, peace sign, throw, open a door, plug in a cable...
- 💭 **One source → two outputs**: params.json builds both the glb (visual, Blender) and the MJCF (physics: bodies, hinge joints, limits, actuators, simplified collision shapes).
- 💭 **Calibrate the lab with a real robot hand** from MuJoCo Menagerie: if the real hand passes and ours fails, the lab means something.
- 🅿️ **Cable check** (later, user: too much for now): model yellow cables as MuJoCo tendons. Check the length change across the joint range (no over-stretch) and the minimum bend radius (a multiple of the diameter).
- 💭 **Difficulty ladder**: poses (peace sign, fist) = easy scripted. Grasp/lift = scripted with simple control. Throw/door/plug = hard (needs careful control or RL). Start easy.
- 💭 **Output**: video/GIF per skill + auto pass/fail where it's free (e.g. object height after lift).
- 💭 Later: replay lab runs inside the app (three.js).

## 🤖 Subtopic: Agents / pipeline

- 🅿️ **Expert panel** (Designer + Bio + Mechanic → spec → Asset): slightly better (PS2 → PS2.5) at ~3× tokens. Draft PR #1, `EXPERIMENT.md`. Revisit after the lab exists.
- 💭 Cost cuts if revived: anatomy/mechanics knowledge files written once and reused, one agent for all roles, direct Claude API calls (no subagent startup cost), Workbench check renders.
- 🅿️ **Plausibility checklist scripts** (phalanx ratios, joint pivots, floating parts, 90° flex collision, fist closure, cable side of the joint axis). Superseded by the lab idea.
- 💭 Real app later: the agents become Claude API / Agent SDK services; role prompts carry over.

## 🎨 Subtopic: Assets

- 💭 RD-H3 polish round 2: baked normal map (panel lines, cable braid), AO, roughness variation.
- 💭 Blender MCP for interactive detail passes.
- ✅ params.json + parts_lib + silhouette IoU scorer (cheap iteration).

## 🖥️ Subtopic: App / UX

- 💭 Shop menu restyle (open question: game-shop vs fashion-shop style). Capture thumbnails via `/dev/thumbs`.
- 💭 Variant switch is a placeholder style; restyle later.

## 🔬 Lab ideas (2026-12-14)

- 💭 Yellow dorsal cables → real MuJoCo **tendons** that actually drive the fingers (cyberware that is plausible, Shadow-Hand style).
- 💭 **MyoSuite** (MyoHand/MyoArm, human musculoskeletal in MuJoCo) as "human-like" reference instead of a robot hand; fits the medicine dream.
- 💭 Massive parallel sim / RL (Isaac Lab, MJX / MuJoCo Playground) for learned grasping — later, on rented GPU (Colab / RunPod). Keyword: OpenAI Dactyl, domain randomization.
- ❌ "Shadow skeleton + RD-H3 skin": rejected after lab v0 — failures come from the shell geometry (thick fingers, no joint clearance), not the kinematics.

## Feedback loop (user ↔ Claude)
- ✅ done: pick-and-note tool in the MuJoCo viewer (point at a part, ENTER, type note -> `assets-pipeline/lab/feedback.jsonl`, see `lab/FEEDBACK.md`).

## Speed / cost (user 2026-12-14: "khách phải ngồi đợi hay về nhà?")
- 💭 **Fit-to-user fast path:** design once with agents (slow, expensive R&D), then fit per customer with no LLM: hand photo → landmarks (MediaPipe Hands) → scale params.json → build_cyberware + export_mjcf + run_tests. Target: minutes, ~0 tokens. Baseline = the current agent run (~200k tok / 15–50 min).
- 💭 **The Collector (ripperdoc stall)** (user 2026-12-14): one "black-market stall" that holds every finished cyberware as a ready-to-fit product: params.json + meta.json + glb + lab report (M1–M5) + rating + price/flavor text. It serves two uses: (a) the fit-to-user fast path picks a product from it and rescales it, with no redesign; (b) the app shop menu displays it like an NPC vendor counter. Seed = the existing `assets-pipeline/cyberware/<id>/` folders (rd-h3, rd-h3-v2, rd-h3-v3). First step: a generated `cyberware/COLLECTOR.json` index (id, name, status, lab pass, glb, thumb) + a stall-style shop page. This also answers the old "game shop vs fashion shop" question → **game black-market stall**.
- 💭 **Malfunction > dead** (user 2026-12-14): a Collector product that is DEAD (does not work) scores low, but one that MALFUNCTIONS (still works, with quirks) scores higher. Nothing is 100% perfect, and it fits the cyberpunk vibe. Real-engineering twin = **fault injection / graceful degradation**: in the lab, snap one tendon, weaken a servo, add joint friction or sensor noise, then re-run M1–M5 and measure what still works. Each product gets a "quirks" list (e.g. "ring finger lags 0.3 s, thumb twitches") shown in the stall + a robustness score. Keywords: fault injection, graceful degradation, domain randomization.

## Toward real use (user 2026-12-17: focus on ML, the user's strength; bio/mechanics only as needed)
- 🔬 **EMG → hand** (`poc/2026-12-17-emg-gesture/`; **full Kaggle run done, read 2026-12-31: GO with Random Forest**, macro-F1 0.909; CNN 0.863; TinyMyo 0.919 but only +0.009 and 5.8 % false moves at rest, limit 5 %. **Next: the demo**, recorded signal → RD-H3 moves in MuJoCo. Results still only on Kaggle: copy them into `runs/` and update the card first): recorded forearm muscle signals → gesture classifier → RD-H3 moves in MuJoCo. Data: Ninapro DB5 on Kaggle (academic use, cite, never commit data), 10 subjects, ~5 gestures, one model per subject. Baseline = RMS / waveform length + LDA or Random Forest; try = small 1D-CNN, fine-tuned TinyMyo (HuggingFace, CC BY-ND: do not share tuned weights). Metric = macro-F1 on unseen repetitions + latency; fix the GO threshold before running. Known hard part, left for later: cross-subject. A research demo, not a medical device.
- 🅿️ **Medical image → 3D** (fit a hand to a person): start from CT (TotalSegmentator, 3D Slicer). X-ray → 3D is ill-posed, needs paired data and a GPU.
- 💭 **Learn from InVesalius** (2026-12-31, spare time; [repo](https://github.com/invesalius/invesalius3), Python): open-source CT/MRI → 3D surface app. Steps: (1) install it, open a sample CT, build one 3D surface; (2) read how it goes mask → surface → mesh export; (3) its 2026 projects included a light TotalSegmentator integration, the same path as "Medical image → 3D" above. GPL-2.0: read it to learn, do not copy code into this repo without checking the license.
- 💭 **Texture/lighting step** (one bounded experiment after v3.2 is in the web app): the glb has 0 textures. Bake normal + AO + roughness, tune lighting / tone mapping; make it a reusable pipeline step.
- 💭 **Ref consistency gap** (user 2026-12-17, parked): the ref sheet looks cleaner and more consistent than v3.2. IoU only compares outlines, so it cannot see this. First step later: list concrete differences (shared bevels, panel gaps, repeated shapes, material split) and turn them into checks.
