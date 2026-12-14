"""RipperDoc lab v0: fist open/close tests for a hand MJCF.

  assets-pipeline/lab/.venv/Scripts/python.exe assets-pipeline/lab/run_tests.py <hand.xml>
      [--name NAME] [--ref assets-pipeline/lab/vendor/menagerie/shadow_hand/left_hand.xml] [--no-render]

Writes assets-pipeline/lab/out/<name>/report.json (+ snap_open/mid/fist.png) and prints a table.
NAME defaults to the xml's folder name (shadow_hand for the menagerie file).

All hands are driven the same way: model actuators are switched off and every hinge gets the same
PD torque (handlab.KP/KD) toward a target. Targets ramp linearly for 1 s, then hold for 1 s.
  M1 fist closure   : every flexion joint -> 90 % of its max flex (4 fingers with the thumb at rest,
                      then the thumb alone). PASS if all end within 5 deg.
  M2 self-collision : during M1 and during a 90 deg MCP-only pose, contacts between NON-adjacent
                      bodies deeper than 1 mm. PASS if none.
  M3 range vs ref   : per finger, mean |max flex - ref max flex| over MCP/PIP/DIP. PASS if <= 15 deg
                      for index/middle/ring/little (the thumb is reported, not judged: its joints do
                      not map 1:1 to Shadow's 5-joint thumb).
  M4 pinch          : thumb tip <-> index tip (M4a) and middle tip (M4b): pinch_ik (handlab) searches
                      targets for the thumb hinges (flex + opposition/abduction) and the finger's flex
                      hinges, then the same PD ramp/hold drives them in the sim. PASS if the final
                      tip-to-tip distance <= 5 mm, no non-adjacent contact > 1 mm other than the
                      two touching tips, and no parent/child hull pair > 1 mm deeper than at rest
                      ("jam:", the sim ignores those contacts, a real build would not). Ring/little: distance reported as info. Also thumb ROM per joint.
  M5 tendon drive   : (hands with spatial tendons, export_mjcf "tendons") joint motors OFF, the fingers
                      move only through the tendon servos (pull-only cables; extra thumb DOF abd/rot are
                      held at 0 by the same joint PD as M1). Same choreography as M1 (4 fingers, then the
                      thumb alone): servo targets = tendon lengths of the M1 pose, ramp 1 s, hold 1 s
                      (M5a: every flexion joint within 5 deg of 90 % max + no non-adjacent contact > 1 mm),
                      then targets back to rest lengths, ramp 1 s, hold 1 s (M5b: within 5 deg of rest).
                      M5c (info): tendon length change rest -> full flex, lever arm sign/size over a sweep
                      (extensor must lengthen, flexors shorten at every joint they cross = never on the wrong
                      side of the axis), max bend at each guide, force-closure margin (4 cables / 3 joints).
  info clearance    : per joint, kinematic sweep 0 -> max with everything else still; first angle where
                      any one of the segment's collision hulls presses >1 mm deeper into one of its
                      parent's hulls than at rest (per pair, since v3) (= where the shell would jam in a real build; sim ignores parent/child contact).
"""
import json
import math
import os
import sys

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handlab as hl  # noqa: E402

DEFAULT_REF = os.path.join(HERE, "vendor", "menagerie", "shadow_hand", "left_hand.xml")
RAMP, HOLD = 1.0, 1.0
TOL_DEG, PEN_M, ROM_DEG, PINCH_MM = 5.0, 0.001, 15.0, 5.0
deg = math.degrees


def simulate(m, prof, final, snaps=None):
    """Ramp from hold pose to `final` targets, hold. Returns (max penetrations dict, data)."""
    d = mujoco.MjData(m)
    joints = hl.hinge_ids(m)
    start = hl.hold_targets(m, joints)
    for j, q in start.items():
        d.qpos[m.jnt_qposadr[j]] = q
    mujoco.mj_forward(m, d)
    goal = dict(start)
    goal.update(final)
    pens = {}
    n = int((RAMP + HOLD) / m.opt.timestep)
    for i in range(n):
        s = min(1.0, d.time / RAMP)
        hl.pd(m, d, {j: start[j] + s * (goal[j] - start[j]) for j in joints})
        mujoco.mj_step(m, d)
        if i % 5 == 0 or i == n - 1:
            for k, v in hl.penetrations(m, d, -PEN_M).items():
                pens[k] = max(pens.get(k, 0.0), v)
        if snaps is not None and i == int(0.5 * RAMP / m.opt.timestep):
            snaps["mid"] = d.qpos.copy()
    return pens, d


def clearance(m, prof):
    """Per joint: sweep 0 -> max (everything else at hold); first angle where ANY single parent/child
    hull pair presses > 1 mm deeper than at rest (strict per-pair check since v3; the v0 check used the
    min distance over all pairs, so a deep harmless rest overlap could hide a new contact)."""
    d = mujoco.MjData(m)
    joints = hl.hinge_ids(m)
    hold = hl.hold_targets(m, joints)
    out = {}
    for f, js in list(prof["ids"].items()) + [("thumb_extra", prof["extra_thumb"])]:
        for j in js:
            pairs = hl.parent_pairs(m, [m.jnt_bodyid[j]])
            base = hl.rest_distances(m, pairs)
            lo, hi = hl.jrange(m, j)
            q0 = hold[j]
            stop = None
            for a in np.arange(q0, hi + 1e-9, math.radians(1.0)):
                for jj, qq in hold.items():
                    d.qpos[m.jnt_qposadr[jj]] = qq
                d.qpos[m.jnt_qposadr[j]] = a
                mujoco.mj_kinematics(m, d)
                mujoco.mj_collision(m, d)  # updates geom frames for distance queries
                bad = hl.parent_overlap(m, d, pairs, base, PEN_M)
                if bad:
                    stop = round(deg(a), 1)
                    break
            out[m.joint(j).name] = {"max_deg": round(deg(hi), 1), "jam_deg": stop}
    return out


def render(m, qpos_list, names, out_dir, prof):
    try:
        m.vis.headlight.ambient[:] = 0.35
        m.vis.headlight.diffuse[:] = 0.7
        r = mujoco.Renderer(m, 480, 640)
    except Exception as e:  # noqa: BLE001
        return {"error": "offscreen renderer failed: %s" % e}
    fingers, palm, lateral, center, ext = hl.hand_axes(m, prof)
    direction = -0.8 * lateral - 0.55 * palm - 0.2 * fingers
    cam = hl.look_cam(direction, center, 2.2 * ext)
    d = mujoco.MjData(m)
    paths = {}
    for name, q in zip(names, qpos_list):
        d.qpos[:] = q
        mujoco.mj_forward(m, d)
        r.update_scene(d, camera=cam)
        img = r.render()
        p = os.path.join(out_dir, f"snap_{name}.png")
        hl.write_png(p, img)
        paths[name] = os.path.relpath(p, os.path.join(HERE, "..", "..")).replace("\\", "/")
    r.close()
    return paths


def simulate_tendon(mt, prof, close_q, L0):
    """Tendon drive (M5): servo ctrl ramps rest -> close_q lengths, hold, back to rest, hold.
    Returns (pens while closing, qpos closed, pens while opening, qpos open, servo forces at closed hold)."""
    d = mujoco.MjData(mt)
    joints = hl.hinge_ids(mt)
    hold = hl.hold_targets(mt, joints)
    for j, q in hold.items():
        d.qpos[mt.jnt_qposadr[j]] = q
    mujoco.mj_forward(mt, d)
    goal = hl.tendon_ctrl(mt, close_q, L0)
    extra = {j: hold[j] for j in prof["extra_thumb"]}
    ph = RAMP + HOLD
    n = int(2 * ph / mt.opt.timestep)
    pens = [{}, {}]
    q_closed = force_closed = None
    for i in range(n):
        t = d.time
        s = min(1.0, t / RAMP) if t < ph else max(0.0, 1.0 - (t - ph) / RAMP)
        for a, c in goal.items():
            d.ctrl[a] = s * c
        hl.pd(mt, d, extra)
        mujoco.mj_step(mt, d)
        k = 0 if d.time <= ph else 1
        if i % 5 == 0 or i == n - 1:
            for kk, v in hl.penetrations(mt, d, -PEN_M).items():
                pens[k][kk] = max(pens[k].get(kk, 0.0), v)
        if q_closed is None and d.time >= ph - 1e-9:
            q_closed = d.qpos.copy()
            force_closed = {mt.tendon(mt.actuator_trnid[a, 0]).name: round(-float(d.actuator_force[a]), 2)
                            for a in goal}
    return pens[0], q_closed, pens[1], d.qpos.copy(), force_closed


def tendon_info(mt, prof):
    """M5c: length change, lever arm signs, guide bends, force-closure margins."""
    d = mujoco.MjData(mt)
    joints = hl.hinge_ids(mt)
    hold = hl.hold_targets(mt, joints)
    L0 = hl.rest_tendon_lengths(mt)
    full = hl.pose(mt, prof, frac=1.0)
    Lf = hl.tendon_lengths_at(mt, full)
    tnames = [mt.tendon(t).name for t in range(mt.ntendon)]
    out = {"length_change_full_flex_mm": {n: round((Lf[t] - L0[t]) * 1000, 2) for t, n in enumerate(tnames)}}
    jname = {j: mt.joint(j).name for j in joints}
    arms, bends, wrong, closure = {}, {}, [], {}
    for f, js in prof["ids"].items():
        tids = [t for t, n in enumerate(tnames) if n.startswith(f + "_")]
        sweeps = [{j: s * hl.jrange(mt, j)[1] for j in js} for s in np.linspace(0, 1, 11)]
        for jj in js:
            sweeps += [{jj: s * hl.jrange(mt, jj)[1]} for s in np.linspace(0, 1, 11)]
        for k, tg in enumerate(sweeps):
            for j, q in {**hold, **tg}.items():
                d.qpos[mt.jnt_qposadr[j]] = q
            M, hs = hl.tendon_moments(mt, d)
            for t in tids:
                ext = tnames[t].endswith("_ext")
                for j in js:
                    a = M[t, hs.index(j)] * 1000  # mm/rad = lever arm in mm
                    if abs(a) < 1e-6:
                        continue  # joint not crossed by this tendon
                    key = f"{tnames[t]}@{jname[j]}"
                    lo, hi = arms.get(key, (1e9, -1e9))
                    arms[key] = (min(lo, a), max(hi, a))
                    if (ext and a < 0.5) or (not ext and a > -0.5):
                        wrong.append({"tendon": tnames[t], "joint": jname[j], "arm_mm": round(a, 2),
                                      "pose": {jname[x]: round(deg(q), 1) for x, q in tg.items()}})
                pts, lab = hl.tendon_path(mt, d, t)
                for i in range(1, len(pts) - 1):
                    u, v = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
                    if np.linalg.norm(u) < 1e-7 or np.linalg.norm(v) < 1e-7:
                        continue
                    if lab[i] != "site" and lab[i] == lab[i + 1]:
                        # entering a pulley: deflection from the incoming line to the outgoing line
                        if i + 2 >= len(pts):
                            continue
                        v = pts[i + 2] - pts[i + 1]
                        name = lab[i]
                    elif lab[i] != "site":
                        continue
                    else:
                        name = "site@" + str(int(np.argmin([np.linalg.norm(d.site_xpos[sid] - pts[i])
                                                            for sid in range(mt.nsite)])))
                        name = mt.site(int(name.split("@")[1])).name
                    ang = deg(math.acos(max(-1.0, min(1.0, u.dot(v) / np.linalg.norm(u) / np.linalg.norm(v)))))
                    bends[name] = max(bends.get(name, 0.0), ang)
            if k in (0, 10):  # rest and full flex: force closure of the digit's cables over its 3 flex joints
                A = np.array([[M[t, hs.index(j)] for j in js] for t in tids])  # cables x joints
                _, _, vt = np.linalg.svd(A.T)
                fv = vt[-1] * np.sign(vt[-1].sum())
                closure[f"{f}_{'rest' if k == 0 else 'full'}"] = round(float(fv.min() / np.abs(fv).max()), 3)
    out["lever_arm_mm_range"] = {k: [round(v[0], 2), round(v[1], 2)] for k, v in sorted(arms.items())}
    out["wrong_side_or_slack_arm"] = wrong[:20]
    out["wrong_side_count"] = len(wrong)
    out["max_bend_deg"] = {k: round(v, 1) for k, v in sorted(bends.items())}
    out["force_closure_margin"] = closure
    return out


def max_flex(m, prof):
    return {f: [deg(hl.jrange(m, j)[1]) for j in js] for f, js in prof["ids"].items()}


def main():
    args = sys.argv[1:]
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--name", "--ref"))]
    if not pos:
        raise SystemExit(__doc__)
    xml = os.path.abspath(pos[0])
    name = args[args.index("--name") + 1] if "--name" in args else \
        ("shadow_hand" if "shadow_hand" in xml else os.path.basename(os.path.dirname(xml)))
    ref_xml = os.path.abspath(args[args.index("--ref") + 1]) if "--ref" in args else DEFAULT_REF
    out_dir = os.path.join(HERE, "out", name)
    os.makedirs(out_dir, exist_ok=True)

    m = mujoco.MjModel.from_xml_path(xml)
    hl.disable_actuators(m)
    prof = hl.profile(m)
    rep = {"model": name, "xml": os.path.relpath(xml, os.path.join(HERE, "..", "..")).replace("\\", "/"),
           "layout": prof["kind"], "mujoco": mujoco.__version__, "pd_gains": [hl.KP, hl.KD],
           "ramp_s": RAMP, "hold_s": HOLD}

    # rest pose sanity
    rest_pens, _ = simulate(m, prof, {})
    rep["rest_penetrations"] = {f"{a}|{b}": round(v * 1000, 2) for (a, b), v in rest_pens.items()}

    # M1 + M2a. Two closures: the 4 fingers (thumb at rest), then the thumb alone (fingers open).
    # Closing everything at once makes the thumb collide with the index finger (even on Shadow),
    # which tests choreography, not the design.
    snaps = {}
    final = hl.pose(m, prof, frac=0.9)
    thumb = set(prof["ids"]["thumb"])
    pens1, d = simulate(m, prof, {j: q for j, q in final.items() if j not in thumb}, snaps)
    pens1t, dt = simulate(m, prof, {j: q for j, q in final.items() if j in thumb})
    for k, v in pens1t.items():
        pens1[k] = max(pens1.get(k, 0.0), v)
    joints = {}
    ok1 = True
    for f, js in prof["ids"].items():
        for j in js:
            q = (dt if j in thumb else d).qpos[m.jnt_qposadr[j]]
            err = deg(q - final[j])
            ok1 &= abs(err) <= TOL_DEG
            joints[m.joint(j).name] = {"target_deg": round(deg(final[j]), 1), "final_deg": round(deg(q), 1),
                                       "err_deg": round(err, 1)}
    rep["M1_fist_closure"] = {"pass": bool(ok1), "tol_deg": TOL_DEG, "joints": joints,
                              "max_abs_err_deg": round(max(abs(v["err_deg"]) for v in joints.values()), 1),
                              "protocol": "fingers close with thumb at rest; thumb closes alone with fingers open"}
    fist_q = d.qpos.copy()

    # M2b: 90 deg MCP-only
    pens2, _ = simulate(m, prof, hl.pose(m, prof, mcp_only_deg=90))
    fmt = lambda p: [{"bodies": list(k), "max_depth_mm": round(v * 1000, 2)}  # noqa: E731
                     for k, v in sorted(p.items(), key=lambda kv: -kv[1])]
    rep["M2_self_collision"] = {"pass": not pens1 and not pens2, "threshold_mm": PEN_M * 1000,
                                "fist_closure": fmt(pens1), "mcp90": fmt(pens2),
                                "count": len(pens1) + len(pens2)}

    # M3
    mine = max_flex(m, prof)
    rm = mujoco.MjModel.from_xml_path(ref_xml)
    ref = max_flex(rm, hl.profile(rm))
    per = {}
    for f in hl.FINGERS:
        diffs = [abs(a - b) for a, b in zip(mine[f], ref[f])]
        per[f] = {"max_flex_deg": [round(x, 1) for x in mine[f]], "ref_deg": [round(x, 1) for x in ref[f]],
                  "mean_abs_diff_deg": round(sum(diffs) / 3, 1), "judged": f != "thumb"}
    ok3 = all(v["mean_abs_diff_deg"] <= ROM_DEG for f, v in per.items() if v["judged"])
    rep["M3_rom_vs_ref"] = {"pass": ok3, "ref": os.path.basename(os.path.dirname(ref_xml)), "tol_deg": ROM_DEG,
                            "fingers": per}

    # M4 pinch
    m4 = {}
    for f in ("index", "middle", "ring", "little"):
        tgt, info = hl.pinch_ik(m, prof, f)
        pens, dp = simulate(m, prof, tgt)
        mujoco.mj_forward(m, dp)
        tp = hl.tips(m, prof)
        dist = float(np.linalg.norm(hl.world_pt(dp, *tp["thumb"]) - hl.world_pt(dp, *tp[f])))
        pens = {k: v for k, v in pens.items() if list(k) != info["pinch_pair"]}
        # parent/child hulls (ignored by the sim) must not press > 1 mm deeper than at rest
        pp = hl.parent_pairs(m, sorted({m.jnt_bodyid[j] for j in tgt}))
        mujoco.mj_collision(m, dp)
        for depth, g1, g2 in hl.parent_overlap(m, dp, pp, hl.rest_distances(m, pp), PEN_M):
            k = ("jam:" + hl.body_of_geom(m, g1), hl.body_of_geom(m, g2))
            pens[k] = max(pens.get(k, 0.0), depth)
        judged = f in ("index", "middle")
        m4[f] = {"judged": judged, "tip_dist_mm": round(dist * 1000, 2),
                 "pass": bool(dist * 1000 <= PINCH_MM and not pens) if judged else None,
                 "collisions": fmt(pens), **info,
                 "targets_deg": {m.joint(j).name: round(deg(q), 1) for j, q in tgt.items()},
                 "final_deg": {m.joint(j).name: round(deg(dp.qpos[m.jnt_qposadr[j]]), 1) for j in tgt}}
    thumb_rom = {m.joint(j).name: [round(deg(x), 1) for x in hl.jrange(m, j)]
                 for j in list(prof["ids"]["thumb"]) + list(prof["extra_thumb"])}
    rep["M4_pinch"] = {"pass_a_index": m4["index"]["pass"], "pass_b_middle": m4["middle"]["pass"],
                       "tol_mm": PINCH_MM, "fingers": m4, "thumb_rom_deg": thumb_rom,
                       "protocol": "pinch_ik targets (thumb flex+extra, finger flex), PD ramp 1 s + hold 1 s"}

    rep["info_joint_clearance"] = clearance(m, prof)

    # M5 tendon drive (needs tendons + tendon servos in the xml)
    mt = mujoco.MjModel.from_xml_path(xml)
    if hl.tendon_acts(mt):
        l0_check = hl.tendon_rest_bias(mt)
        hl.set_drive(mt, "tendon", prof, keep_extra=False)  # extra thumb DOF: test PD (like M1)
        for a in hl.joint_acts(mt):
            mt.actuator_gainprm[a, :] = 0
            mt.actuator_biasprm[a, :] = 0
        L0 = hl.rest_tendon_lengths(mt)
        res, ok_a, ok_b, pens_c, pens_o, forces = {}, True, True, {}, {}, {}
        for phase, sel in (("fingers", lambda j: j not in thumb), ("thumb", lambda j: j in thumb)):
            tgt = {j: q for j, q in final.items() if sel(j)}
            pc, qc, po, qo, fc = simulate_tendon(mt, prof, tgt, L0)
            for k, v in pc.items():
                pens_c[k] = max(pens_c.get(k, 0.0), v)
            for k, v in po.items():
                pens_o[k] = max(pens_o.get(k, 0.0), v)
            forces.update({k: v for k, v in fc.items() if k.split("_")[0] in
                           ({"thumb"} if phase == "thumb" else {"index", "middle", "ring", "little"})})
            for j, q in tgt.items():
                a = qc[m.jnt_qposadr[j]]
                o = qo[m.jnt_qposadr[j]]
                rest = hl.hold_targets(m, [j])[j]
                ea, eb = deg(a - q), deg(o - rest)
                ok_a &= abs(ea) <= TOL_DEG
                ok_b &= abs(eb) <= TOL_DEG
                res[m.joint(j).name] = {"target_deg": round(deg(q), 1), "closed_deg": round(deg(a), 1),
                                        "err_closed_deg": round(ea, 1), "opened_deg": round(deg(o), 1),
                                        "err_open_deg": round(eb, 1)}
        rep["M5_tendon_drive"] = {
            "pass_a_fist": bool(ok_a and not pens_c), "pass_b_open": bool(ok_b and not pens_o),
            "tol_deg": TOL_DEG, "joints": res,
            "max_abs_err_closed_deg": round(max(abs(v["err_closed_deg"]) for v in res.values()), 1),
            "max_abs_err_open_deg": round(max(abs(v["err_open_deg"]) for v in res.values()), 1),
            "collisions_closing": fmt(pens_c), "collisions_opening": fmt(pens_o),
            "servo_tension_at_fist_N": forces,
            "rest_length_export_vs_exact_mm": {k: list(v) for k, v in l0_check.items()},
            "protocol": "joint motors off; tendon servos (pull only) ramp to the M1 pose lengths 1 s, hold 1 s, "
                        "back to rest 1 s, hold 1 s; fingers then thumb; thumb abd/rot held by joint PD",
            "M5c_info": tendon_info(mt, prof)}

    if "--no-render" not in args:
        q0 = np.zeros(m.nq)
        for j, q in hl.hold_targets(m, hl.hinge_ids(m)).items():
            q0[m.jnt_qposadr[j]] = q
        rep["snapshots"] = render(m, [q0, snaps.get("mid", q0), fist_q], ["open", "mid", "fist"], out_dir, prof)

    with open(os.path.join(out_dir, "report.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rep, fh, indent=2)
        fh.write("\n")

    P = lambda b: "PASS" if b else "FAIL"  # noqa: E731
    print(f"== {name} ({prof['kind']})")
    print(f"M1 fist closure : {P(ok1)}  max |err| {rep['M1_fist_closure']['max_abs_err_deg']} deg")
    worst = [f"{k}={v['final_deg']}/{v['target_deg']}" for k, v in joints.items() if abs(v["err_deg"]) > TOL_DEG]
    if worst:
        print("    missed:", ", ".join(worst))
    print(f"M2 self-collision: {P(rep['M2_self_collision']['pass'])}  {rep['M2_self_collision']['count']} pair(s)")
    for k in ("fist_closure", "mcp90"):
        for e in rep["M2_self_collision"][k][:6]:
            print(f"    [{k}] {e['bodies'][0]} x {e['bodies'][1]}: {e['max_depth_mm']} mm")
    print(f"M3 ROM vs ref   : {P(ok3)}  " + "  ".join(f"{f}={v['mean_abs_diff_deg']}" for f, v in per.items()))
    print("M4 pinch       : " + "  ".join(
        f"{f}={v['tip_dist_mm']}mm" + (f"[{P(v['pass'])}]" if v["judged"] else "(info)")
        + (f" coll={len(v['collisions'])}" if v["collisions"] else "") for f, v in m4.items()))
    print("    thumb ROM deg:", thumb_rom)
    if "M5_tendon_drive" in rep:
        r5 = rep["M5_tendon_drive"]
        c5 = r5["M5c_info"]
        print(f"M5a tendon fist : {P(r5['pass_a_fist'])}  max |err| {r5['max_abs_err_closed_deg']} deg, "
              f"{len(r5['collisions_closing'])} collision(s)")
        bad = [f"{k}={v['closed_deg']}/{v['target_deg']}" for k, v in r5["joints"].items()
               if abs(v["err_closed_deg"]) > TOL_DEG]
        if bad:
            print("    missed:", ", ".join(bad))
        print(f"M5b tendon open : {P(r5['pass_b_open'])}  max |err| {r5['max_abs_err_open_deg']} deg, "
              f"{len(r5['collisions_opening'])} collision(s)")
        print("M5c length change full flex (mm):", c5["length_change_full_flex_mm"])
        print("    wrong-side/slack lever arms:", c5["wrong_side_count"],
              " force-closure margin:", c5["force_closure_margin"])
        mb = c5["max_bend_deg"]
        print("    max bend at guides (deg): worst", sorted(mb.items(), key=lambda kv: -kv[1])[:6])
    jam = {k: v["jam_deg"] for k, v in rep["info_joint_clearance"].items() if v["jam_deg"] is not None}
    print("clearance (jam angle deg):", jam if jam else "none within range")
    if rep["rest_penetrations"]:
        print("rest penetrations (mm):", rep["rest_penetrations"])
    print("snapshots:", rep.get("snapshots"))


if __name__ == "__main__":
    main()
