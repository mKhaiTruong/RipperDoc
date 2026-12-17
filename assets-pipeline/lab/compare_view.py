"""Side-by-side "so kèo": Shadow Hand (LEFT of the screen) vs a RipperDoc hand (RIGHT), same motion.

  PY=assets-pipeline/lab/.venv/Scripts/python.exe
  $PY assets-pipeline/lab/compare_view.py                      # interactive viewer (loops forever)
  $PY assets-pipeline/lab/compare_view.py --hand assets-pipeline/lab/out/rd-h3-v3/hand.xml --pose pinch
  $PY assets-pipeline/lab/compare_view.py --record out_dir     # offscreen: one cycle as PNG frames
      [--hand assets-pipeline/lab/out/rd-h3/hand.xml] [--ref .../shadow_hand/left_hand.xml] [--fps 20]

Both hands are real scale, rotated so the fingers point up and the palm faces the camera, 0.3 m apart.
Viewer keys: SPACE = pause/resume, RIGHT ARROW = step 0.05 s while paused,
ENTER = note on the part under the mouse cursor, no click needed; type it in the terminal (see feedback.py)
(plus MuJoCo's own: T, H, C, F, J...; TAB / SHIFT+TAB show the side panels, hidden at start).
Motion (3 s cycle): open -> fist -> open, through each model's OWN position actuators, so jams are
visible. Fist = fingers 90 % of max flex, thumb 60 % (a full thumb collides with the index on both
hands; see run_tests.py M1). Contact points (and forces) are drawn: with parent/child contacts
excluded, every contact you see is a real collision between parts that should not touch.
--pose pinch: open -> thumb-index pinch -> open -> thumb-middle pinch (6 s), targets from the M4 test
(handlab.pinch_ik, computed per hand at start-up, a few seconds). Shadow's coupled J1/J2 tendon
actuator gets the sum of both targets, so its pinch is approximate in the viewer.
--drive tendon (RD hand only; Shadow keeps its own drive): the RD hand's joint motors of the flexion
hinges are switched off and its fingers move ONLY through the cable servos (export_mjcf "tendons":
yellow = extensor, cyan = flexors; a cable turns red as its tension rises). Thumb abduction/rotation
stay on their joint motors. Press T (transparent) to see the palmar flexors inside the shells.
  $PY assets-pipeline/lab/compare_view.py --hand assets-pipeline/lab/out/rd-h3-v3/hand.xml --drive tendon
--drive joint (default) = the old per-joint position motors; the tendons are then passive cables.
No ffmpeg/imageio here, so --record writes frame_###.png + sheet.png (6 frames, Shadow left / RD right).
"""
import math
import os
import sys
import time

import mujoco
import mujoco.viewer
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handlab as hl  # noqa: E402
import feedback as fb  # noqa: E402

CYCLE, GAP, HEIGHT = 3.0, 0.3, 0.25


def placement(xml, x):
    """(spec, root body, frame pos, frame quat) putting the hand centre at (x, 0, HEIGHT)."""
    m = mujoco.MjModel.from_xml_path(xml)
    fingers, palm, _, center, _ = hl.hand_axes(m, hl.profile(m))
    side = np.cross(palm, fingers)
    H = np.column_stack([side, palm, fingers])           # hand basis (right-handed)
    W = np.column_stack([[-1, 0, 0], [0, -1, 0], [0, 0, 1]])  # palm -> -Y (camera), fingers -> +Z
    Rm = W @ H.T
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, Rm.flatten())
    pos = np.array([x, 0, HEIGHT]) - Rm @ center
    spec = mujoco.MjSpec.from_file(xml)
    root = spec.worldbody.first_body()
    return spec, root, pos, q


def build(hand_xml, ref_xml):
    top = mujoco.MjSpec()
    top.modelname = "lab_compare"
    top.visual.global_.offwidth, top.visual.global_.offheight = 800, 480
    top.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    top.option.impratio = 10  # Shadow's setting
    top.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    top.worldbody.add_light(pos=[0, -0.6, 1.0], dir=[0, 0.5, -1], diffuse=[0.8, 0.8, 0.8])
    top.worldbody.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, size=[1, 1, 0.01], rgba=[0.25, 0.27, 0.3, 1],
                           contype=0, conaffinity=0)
    top.worldbody.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, 0.35, 0.3], size=[0.6, 0.005, 0.3],
                           rgba=[0.18, 0.2, 0.24, 1], contype=0, conaffinity=0)
    keep = []
    for xml, x, pre in ((ref_xml, -GAP / 2, "ref_"), (hand_xml, GAP / 2, "rd_")):
        spec, root, pos, q = placement(xml, x)
        keep.append(spec)
        fr = top.worldbody.add_frame(pos=pos, quat=q)
        fr.attach_body(root, pre, "")
    m = top.compile()
    m.vis.headlight.ambient[:] = 0.35
    m.vis.headlight.diffuse[:] = 0.6
    m.vis.map.force = 0.003  # short force arrows (jam forces are large)
    m.opt.gravity[:] = 0  # hands are bolted in place; only joints and contacts matter here
    return m


def pinch_poses(m, sources):
    """[index pinch, middle pinch] target dicts for the combined model, from pinch_ik on each hand alone."""
    out = []
    for finger in ("index", "middle"):
        tg = {}
        for xml, pre in sources:
            mm = mujoco.MjModel.from_xml_path(xml)
            q, info = hl.pinch_ik(mm, hl.profile(mm), finger)
            print(f"pinch {finger:6s} {os.path.basename(os.path.dirname(xml)) or xml}: "
                  f"kinematic tip gap {info['kin_tip_dist_mm']} mm")
            tg.update({m.joint(pre + mm.joint(j).name).id: v for j, v in q.items()})
        out.append(tg)
    return out


def setup_drive(m, mode):
    """RD hand ("rd_" actuators): mode joint -> tendon servos off; mode tendon -> flexion joint motors off,
    tendon servos aim at rest at ctrl 0 (exact rest lengths). Returns the RD tendon servo ids."""
    rd_t = [a for a in hl.tendon_acts(m) if m.actuator(a).name.startswith("rd_")
            and m.wrap_type[m.tendon_adr[m.actuator_trnid[a, 0]]] != mujoco.mjtWrap.mjWRAP_JOINT]
    if not rd_t:
        if mode == "tendon":
            raise SystemExit("--drive tendon: this hand has no tendons (export it from params with a 'tendons' block)")
        return []
    L0 = hl.rest_tendon_lengths(m)
    for a in rd_t:
        m.actuator_biasprm[a, 0] = -m.actuator_biasprm[a, 1] * L0[m.actuator_trnid[a, 0]]
    if mode == "joint":
        off = rd_t
    else:
        extra = set(hl.profile(m, "rd_")["extra_thumb"])
        off = [a for a in hl.joint_acts(m) if m.actuator(a).name.startswith("rd_")
               and m.actuator_trnid[a, 0] not in extra]
    for a in off:
        m.actuator_gainprm[a, :] = 0
        m.actuator_biasprm[a, :] = 0
    return rd_t if mode == "tendon" else []


def controller(m, pinch_sources=None, rd_tendon=()):
    profs = [hl.profile(m, "ref_"), hl.profile(m, "rd_")]
    joints = hl.hinge_ids(m)
    hold = hl.hold_targets(m, joints)
    fist = dict(hold)
    for p in profs:
        tgt = hl.pose(m, p, frac=0.9)
        for j in p["ids"]["thumb"]:
            lo, hi = hl.jrange(m, j)
            tgt[j] = hl.hold_zero(lo, hi) + 0.6 / 0.9 * (tgt[j] - hl.hold_zero(lo, hi))
        fist.update(tgt)
    poses = [fist]
    if pinch_sources:
        poses = [{**hold, **p} for p in pinch_poses(m, pinch_sources)]

    # spatial tendon servos: ctrl = length change; precompute rest -> goal per pose, ramp with s
    L0 = hl.rest_tendon_lengths(m)
    goal_dl = [{a: float(hl.tendon_lengths_at(m, p)[m.actuator_trnid[a, 0]] - L0[m.actuator_trnid[a, 0]])
                for a in rd_tendon} for p in poses]
    base_rgba = {a: m.tendon_rgba[m.actuator_trnid[a, 0]].copy() for a in rd_tendon}

    def act_target(a, tg):
        if m.actuator_trntype[a] == mujoco.mjtTrn.mjTRN_JOINT:
            return tg[m.actuator_trnid[a, 0]]
        if m.actuator_trntype[a] == mujoco.mjtTrn.mjTRN_TENDON:
            t = m.actuator_trnid[a, 0]
            adr, n = m.tendon_adr[t], m.tendon_num[t]
            if m.wrap_type[adr] != mujoco.mjtWrap.mjWRAP_JOINT:
                return 0.0  # spatial tendon servo (RD cables): driven only in --drive tendon (rd_set)
            return sum(m.wrap_prm[w] * tg[m.wrap_objid[w]] for w in range(adr, adr + n))
        return 0.0

    rd_set = set(rd_tendon)

    def ctrl(d, t):
        s = 0.5 - 0.5 * math.cos(2 * math.pi * t / CYCLE)
        goal = poses[int(t // CYCLE) % len(poses)]
        tg = {j: hold[j] + s * (goal[j] - hold[j]) for j in joints}
        k = int(t // CYCLE) % len(poses)
        for a in rd_tendon:
            d.ctrl[a] = s * goal_dl[k][a]
            ten = m.actuator_trnid[a, 0]
            w = min(1.0, -float(d.actuator_force[a]) / 15.0)  # red as tension rises (15 N = full red)
            m.tendon_rgba[ten, :3] = (1 - w) * base_rgba[a][:3] + w * np.array([1.0, 0.1, 0.05])
        for a in range(m.nu):
            if a in rd_set:
                continue
            v = act_target(a, tg)
            if m.actuator_ctrllimited[a]:
                v = min(max(v, m.actuator_ctrlrange[a, 0]), m.actuator_ctrlrange[a, 1])
            d.ctrl[a] = v
    return ctrl, hold


def main():
    args = sys.argv[1:]
    get = lambda k, dflt: os.path.abspath(args[args.index(k) + 1]) if k in args else dflt  # noqa: E731
    hand = get("--hand", os.path.join(HERE, "out", "rd-h3", "hand.xml"))
    ref = get("--ref", os.path.join(HERE, "vendor", "menagerie", "shadow_hand", "left_hand.xml"))
    m = build(hand, ref)
    d = mujoco.MjData(m)
    pinch = "--pose" in args and args[args.index("--pose") + 1] == "pinch"
    drive = args[args.index("--drive") + 1] if "--drive" in args else "joint"
    rd_tendon = setup_drive(m, drive)
    ctrl, hold = controller(m, [(ref, "ref_"), (hand, "rd_")] if pinch else None, rd_tendon)
    for j, q in hold.items():
        d.qpos[m.jnt_qposadr[j]] = q
    mujoco.mj_forward(m, d)
    cam = hl.look_cam(np.array([0, 1, -0.25]), np.array([0, 0, HEIGHT]), 0.75)

    if "--record" in args:
        out = get("--record", os.path.join(HERE, "out", "compare"))
        os.makedirs(out, exist_ok=True)
        fps = int(args[args.index("--fps") + 1]) if "--fps" in args else 20
        opt = mujoco.MjvOption()
        opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTPOINT] = True  # force arrows hide the hands in stills
        m.vis.scale.contactwidth, m.vis.scale.contactheight = 0.3, 0.15
        r = mujoco.Renderer(m, 480, 800)
        frames, n = [], int(CYCLE * fps)
        for k in range(n + 1):
            while d.time < k / fps:
                ctrl(d, d.time)
                mujoco.mj_step(m, d)
            r.update_scene(d, camera=cam, scene_option=opt)
            img = r.render().copy()
            hl.write_png(os.path.join(out, "frame_%03d.png" % k), img)
            frames.append(img)
        r.close()
        pick = [frames[int(i * n / 5)] for i in range(6)]  # 0 .. 100 % of the cycle (fist at 50 %)
        sheet = np.vstack([np.hstack(pick[:3]), np.hstack(pick[3:])])
        hl.write_png(os.path.join(out, "sheet.png"), sheet)
        print("COMPARE_RECORD", out, f"{n + 1} frames + sheet.png (left = Shadow, right = RipperDoc hand)")
        return

    # Passive viewer: this loop steps the sim, so the viewer's own pause does nothing.
    # SPACE = pause/resume, RIGHT ARROW = step 0.05 s while paused,
    # ENTER = note on the part under the cursor (see feedback.py).
    # The cursor is read inside on_key, so the pick is where it was when ENTER went down.
    state = {"paused": False, "step": 0, "note": False, "cursor": None, "hwnd": None}

    def on_key(key):
        if key == 32:  # GLFW_KEY_SPACE
            state["paused"] = not state["paused"]
        elif key == 262:  # GLFW_KEY_RIGHT
            state["step"] += int(0.05 / m.opt.timestep)
        elif key in (257, 335):  # GLFW_KEY_ENTER / KP_ENTER: note mode (N is MuJoCo's "constraint" toggle)
            state["note"], state["cursor"] = True, fb.cursor(state["hwnd"])

    with mujoco.viewer.launch_passive(m, d, key_callback=on_key, show_left_ui=False, show_right_ui=False) as v:
        state["hwnd"] = fb.find_window()
        v.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTPOINT] = True
        v.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTFORCE] = True
        v.cam.type, v.cam.azimuth, v.cam.elevation = cam.type, cam.azimuth, cam.elevation
        v.cam.lookat[:], v.cam.distance = cam.lookat, cam.distance
        title = (mujoco.mjtFont.mjFONT_NORMAL, mujoco.mjtGridPos.mjGRID_TOPLEFT,
                 "LEFT: Shadow Hand (reference)", "RIGHT: " + os.path.basename(os.path.dirname(hand))
                 + ("  [TENDON drive: cables only, T = transparent]" if drive == "tendon" else ""))

        def label(text):
            v.set_texts([title, (mujoco.mjtFont.mjFONT_BIG, mujoco.mjtGridPos.mjGRID_BOTTOM, text, "")])

        print(fb.HELP)
        pose_name = "pinch" if pinch else "fist"
        pick_scn = mujoco.MjvScene(m, 1)
        shown, next_hover = None, 0.0
        frame_steps = max(1, round(1 / 60 / m.opt.timestep))
        t0 = time.time()
        while v.is_running():
            if time.time() >= next_hover:  # ~10 Hz: name of the part under the cursor
                next_hover = time.time() + 0.1
                hit = fb.pick(m, d, v, pick_scn, fb.cursor(state["hwnd"]))
                text = (m.body(hit[0]).name if hit else "(no part under the mouse)") + "\nENTER = write a note"
                if text != shown:
                    label(text)
                    shown = text
                if fb.enter_in_terminal():
                    on_key(257)
            if state["note"]:
                was = state["paused"]
                body, geom, pt = fb.pick(m, d, v, pick_scn, state["cursor"]) or (None, None, None)
                name = m.body(body).name if body else "no part = GENERAL NOTE"
                mine = m.geom_bodyid == (body or -1)
                rgba = m.geom_rgba[mine].copy()
                m.geom_rgba[mine, :3] = fb.MAGENTA
                label(f"SELECTED: {name}\nTYPE THE NOTE IN THE TERMINAL")
                v.sync()  # the viewer thread draws this while input() blocks the loop
                print("selected:", name, f"({fb.geom_name(m, geom)})" if body else "")
                try:
                    txt = input("note> ").strip()
                except EOFError:
                    txt = ""
                finally:
                    m.geom_rgba[mine] = rgba
                if txt:
                    fb.save_note(m, d, body, pt, txt, hand, drive, pose_name, geom)
                else:
                    print("cancelled")
                # drop keys pressed in the 3D window meanwhile; resume without fast-forwarding
                state.update(paused=was, step=0, note=False)
                shown, t0 = None, time.time() - d.time
            if state["paused"] and state["step"] <= 0:
                v.sync()
                time.sleep(0.02)
                t0 = time.time() - d.time  # resume without fast-forwarding
                continue
            # one screen frame of physics per sync: syncing every 2 ms step is too slow for real time at full width
            n = min(state["step"], frame_steps) if state["paused"] else frame_steps
            for _ in range(n):
                ctrl(d, d.time)
                mujoco.mj_step(m, d)
            if state["paused"]:
                state["step"] -= n
            v.sync()
            lag = d.time - (time.time() - t0)
            if lag > 0:
                time.sleep(lag)


if __name__ == "__main__":
    main()
