"""Shared helpers for the RipperDoc MuJoCo lab (run_tests.py, compare_view.py).

A "profile" maps a hand model to the joints the tests care about:
  flex[finger] = [mcp, pip, dip] joint names (thumb: [cmc, mcp, ip]), positive = flexion.
Two layouts are recognised automatically:
  - RipperDoc export (export_mjcf.py): joints <finger>_mcp/_pip/_dip, thumb_cmc/_mcp/_ip.
  - Menagerie shadow_hand (left or right, prefix lh_/rh_): FF/MF/RF/LF J3 (MCP), J2 (PIP), J1 (DIP);
    thumb THJ4 (CMC flex), THJ2 (MCP), THJ1 (IP). Shadow's other joints (wrist, abduction, THJ5/3,
    LFJ5) are held at 0 so the hand base stays still.
  extra_thumb = the other thumb hinges (opposition/abduction): RipperDoc thumb_* joints that are not
    flex joints (e.g. thumb_cmc_abd, thumb_cmc_rot from params anatomy.thumb.dof); Shadow THJ5 + THJ3.
    Fist tests hold them at 0; the pinch test (M4, pinch_ik) uses them.
"""
import math

import mujoco
import numpy as np

FINGERS = ["index", "middle", "ring", "little", "thumb"]
SHADOW = {"index": "FF", "middle": "MF", "ring": "RF", "little": "LF"}
KP, KD = 2.0, 0.04  # PD gains used by the tests (N*m/rad, N*m*s/rad), same for every hand


def profile(m, prefix=""):
    names = [m.joint(i).name for i in range(m.njnt)]
    has = lambda n: (prefix + n) in names  # noqa: E731
    flex = {}
    if has("index_mcp"):
        for f in FINGERS[:4]:
            flex[f] = [prefix + f"{f}_{j}" for j in ("mcp", "pip", "dip")]
        flex["thumb"] = [prefix + f"thumb_{j}" for j in ("cmc", "mcp", "ip")]
        extra = [n for n in names if n.startswith(prefix + "thumb_") and n not in flex["thumb"]]
        kind = "ripperdoc"
    else:
        side = "lh_" if has("lh_FFJ3") else "rh_" if has("rh_FFJ3") else None
        if side is None:
            raise ValueError("unknown hand layout (need <f>_mcp joints or shadow_hand lh_/rh_ joints)")
        p = prefix + side
        for f, s in SHADOW.items():
            flex[f] = [p + f"{s}J3", p + f"{s}J2", p + f"{s}J1"]
        flex["thumb"] = [p + "THJ4", p + "THJ2", p + "THJ1"]
        extra = [p + "THJ5", p + "THJ3"]
        kind = "shadow_hand"
    ids = {f: [m.joint(n).id for n in js] for f, js in flex.items()}
    return {"kind": kind, "flex": flex, "ids": ids, "extra_thumb": [m.joint(n).id for n in extra]}


def jrange(m, jid):
    lo, hi = m.jnt_range[jid]
    return float(lo), float(hi)


def hinge_ids(m, prefix=""):
    return [i for i in range(m.njnt) if m.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE
            and m.joint(i).name.startswith(prefix)]


def hold_targets(m, joints):
    """Default target per hinge: 0 clamped into its range."""
    t = {}
    for j in joints:
        lo, hi = jrange(m, j)
        t[j] = min(max(0.0, lo), hi) if m.jnt_limited[j] else 0.0
    return t


def pose(m, prof, frac=0.0, mcp_only_deg=None):
    """Flexion targets: frac * max flex for every flex joint, or only MCPs at mcp_only_deg."""
    t = {}
    for f, js in prof["ids"].items():
        for k, j in enumerate(js):
            lo, hi = jrange(m, j)
            if mcp_only_deg is not None:
                t[j] = min(math.radians(mcp_only_deg), hi) if (k == 0 and f != "thumb") else hold_zero(lo, hi)
            else:
                t[j] = hold_zero(lo, hi) + frac * (hi - hold_zero(lo, hi))
    return t


def hold_zero(lo, hi):
    return min(max(0.0, lo), hi)


def disable_actuators(m):
    """Tests drive joints with their own PD (qfrc_applied), identical for every hand."""
    m.actuator_gainprm[:] = 0
    m.actuator_biasprm[:] = 0


def pd(m, d, targets):
    d.qfrc_applied[:] = 0
    for j, q in targets.items():
        a, v = m.jnt_qposadr[j], m.jnt_dofadr[j]
        d.qfrc_applied[v] = KP * (q - d.qpos[a]) - KD * d.qvel[v]


def body_of_geom(m, g):
    return m.body(m.geom_bodyid[g]).name


def adjacent(m, b1, b2):
    return m.body_parentid[b1] == b2 or m.body_parentid[b2] == b1


def penetrations(m, d, thresh=-0.001):
    """Contacts between non-adjacent bodies deeper than thresh (m). -> {(bodyA, bodyB): max depth m}."""
    out = {}
    for c in d.contact[:d.ncon]:
        b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
        if b1 == b2 or adjacent(m, b1, b2) or c.dist >= thresh:
            continue
        key = tuple(sorted((m.body(b1).name, m.body(b2).name)))
        out[key] = max(out.get(key, 0.0), -float(c.dist))
    return out


def hand_axes(m, prof):
    """World-frame (fingers_dir, palm_normal, lateral, centre) of the hand at qpos 0."""
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    base = lambda f: d.xanchor[prof["ids"][f][0]].copy()  # noqa: E731
    mcps = np.array([base(f) for f in ("index", "middle", "ring", "little")])
    tip_body = lambda f: m.jnt_bodyid[prof["ids"][f][2]]  # noqa: E731
    tips = np.array([d.xpos[tip_body(f)] for f in ("index", "middle", "ring", "little")])
    fingers = (tips - mcps).mean(0)
    fingers /= np.linalg.norm(fingers)
    lateral = mcps[0] - mcps[3]  # little -> index
    # palm normal = direction the middle fingertip moves when the MCP flexes
    j = prof["ids"]["middle"][0]
    p0 = d.xpos[tip_body("middle")].copy()
    d.qpos[m.jnt_qposadr[j]] += 0.2
    mujoco.mj_kinematics(m, d)
    palm = d.xpos[tip_body("middle")] - p0
    palm -= palm.dot(fingers) * fingers
    palm /= np.linalg.norm(palm)
    lateral -= lateral.dot(fingers) * fingers + lateral.dot(palm) * palm
    lateral /= np.linalg.norm(lateral)
    pts = np.vstack([mcps, tips, d.xpos[[m.jnt_bodyid[j] for j in prof["ids"]["thumb"]]]])
    return fingers, palm, lateral, pts.mean(0), float(np.ptp(pts, 0).max())


def look_cam(direction, center, dist):
    """Free camera at center - dist*direction, looking along direction."""
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    x, y, z = direction / np.linalg.norm(direction)
    cam.azimuth = math.degrees(math.atan2(y, x))
    cam.elevation = math.degrees(math.asin(max(-1.0, min(1.0, z))))
    cam.lookat[:] = center
    cam.distance = dist
    return cam


def write_png(path, img):
    import struct
    import zlib
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))
    chunk = lambda t, data: struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data))  # noqa: E731
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# ============================================================================ pinch (M4)
def col_geoms(m, body):
    return [g for g in range(m.ngeom) if m.geom_bodyid[g] == body and (m.geom_contype[g] or m.geom_conaffinity[g])]


def tip_point(m, body):
    """Fingertip point in the body frame: centre of the hull vertices within 1 mm of the extreme point
    along the segment direction (body origin = joint pivot -> centroid of its collision geometry)."""
    pts = []
    for g in col_geoms(m, body):
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, m.geom_quat[g])
        R = R.reshape(3, 3)
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            mid = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
        else:  # sphere / capsule: a few points on the axis ends
            r, h = m.geom_size[g][0], (m.geom_size[g][1] if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE else 0)
            v = np.array([[0, 0, h + r], [0, 0, -h - r], [r, 0, 0], [-r, 0, 0], [0, r, 0], [0, -r, 0]])
        pts.append(v @ R.T + m.geom_pos[g])
    pts = np.vstack(pts)
    axis = pts.mean(0)
    axis /= np.linalg.norm(axis)
    pr = pts @ axis
    return pts[pr >= pr.max() - 0.001].mean(0)


def tips(m, prof):
    """{finger: (distal body id, tip point in body frame)}."""
    out = {}
    for f, js in prof["ids"].items():
        b = m.jnt_bodyid[js[2]]
        out[f] = (b, tip_point(m, b))
    return out


def world_pt(d, body, local):
    return d.xpos[body] + d.xmat[body].reshape(3, 3) @ local


def parent_pairs(m, bodies):
    """Collision-geom pairs (child geom, parent geom) for the given child bodies (parent != world)."""
    out = []
    for b in bodies:
        p = m.body_parentid[b]
        if p == 0:
            continue
        out += [(g1, g2) for g1 in col_geoms(m, b) for g2 in col_geoms(m, p)]
    return out


def parent_overlap(m, d, pairs, base, thresh=0.001):
    """Parent/child pairs are excluded from contacts (sim), so a segment could pass through its
    parent's shell. -> [(extra depth m, child geom, parent geom)] for pairs pressing > thresh deeper
    than at rest (base = {pair: rest distance}). Needs d kinematics + mj_collision (geom frames)."""
    out = []
    for pr in pairs:
        x = mujoco.mj_geomDistance(m, d, pr[0], pr[1], 0.05, None)
        if x < 0 and x < base[pr] - thresh:
            out.append((base[pr] - x, pr[0], pr[1]))
    return sorted(out, reverse=True)


def rest_distances(m, pairs):
    d = mujoco.MjData(m)
    for j, q in hold_targets(m, hinge_ids(m)).items():
        d.qpos[m.jnt_qposadr[j]] = q
    mujoco.mj_kinematics(m, d)
    return {pr: mujoco.mj_geomDistance(m, d, pr[0], pr[1], 0.05, None) for pr in pairs}


def pinch_joints(prof, finger):
    return list(prof["ids"]["thumb"]) + list(prof["extra_thumb"]) + list(prof["ids"][finger])


PINCH_GAP = 0.0015  # m, tip-to-tip standoff aimed for by pinch_ik


def pinch_ik(m, prof, finger, iters=250, seeds=None):
    """Kinematic search for a thumb-tip <-> fingertip pinch. Moves only the thumb hinges (flex + extra)
    and the finger's 3 flex hinges; everything else at its hold target. Damped least squares on the
    tip-to-tip vector + a push-apart row for every non-adjacent contact deeper than 0.5 mm (the two
    tips included: they must touch, not overlap, or the sim pushes them apart again) and for every
    parent/child hull pair pressing > 0.5 mm deeper than at rest (finite-difference gradient), so the
    pose is reachable by a real build, not only in the sim (which ignores parent/child contact).
    Seeds: every joint at lo + s*(hi-lo) for s in seeds. Returns (targets {jid: q}, info)."""
    seeds = seeds or [(a, c) for a in (0.15, 0.4, 0.65, 0.9) for c in (0.3, 0.55)]
    tp = tips(m, prof)
    bt, lt = tp["thumb"]
    bf, lf = tp[finger]
    pinch_pair = tuple(sorted((m.body(bt).name, m.body(bf).name)))
    J = pinch_joints(prof, finger)
    thumb_set = set(prof["ids"]["thumb"]) | set(prof["extra_thumb"])
    rng = {j: jrange(m, j) for j in J}
    hold = hold_targets(m, hinge_ids(m))
    d = mujoco.MjData(m)
    dof = [m.jnt_dofadr[j] for j in J]
    jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
    moved = sorted({m.jnt_bodyid[j] for j in J})
    ppairs = parent_pairs(m, moved)
    pbase = rest_distances(m, ppairs)
    col = {J.index(j): j for j in J}

    def parent_rows(q):
        """FD rows for parent/child pairs deeper than rest - 0.5 mm (only the child's own joints matter)."""
        rows, rhs = [], []
        bad = parent_overlap(m, d, ppairs, pbase, 0.0005)
        for depth, g1, g2 in bad:
            b = m.geom_bodyid[g1]
            row = np.zeros(len(J))
            x0 = mujoco.mj_geomDistance(m, d, g1, g2, 0.05, None)
            for k, j in col.items():
                if m.jnt_bodyid[j] != b:
                    continue
                q2 = q.copy()
                q2[k] += 1e-3
                setq(q2)
                row[k] = (mujoco.mj_geomDistance(m, d, g1, g2, 0.05, None) - x0) / 1e-3
            setq(q)
            rows.append(row[None] * 3.0)
            rhs.append(np.array([(depth - 0.0005 + 0.0005) * 3.0]))
        return rows, rhs

    def setq(q):
        for jj, qq in hold.items():
            d.qpos[m.jnt_qposadr[jj]] = qq
        for j, qq in zip(J, q):
            d.qpos[m.jnt_qposadr[j]] = qq
        mujoco.mj_fwdPosition(m, d)

    def bad_contacts(skip_pinch=True):
        out = []
        for c in d.contact[:d.ncon]:
            b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            if b1 == b2 or adjacent(m, b1, b2):
                continue
            if skip_pinch and tuple(sorted((m.body(b1).name, m.body(b2).name))) == pinch_pair:
                continue
            out.append(c)
        return out

    def jac(body, pt):
        mujoco.mj_jac(m, d, jp, jr, pt, body)
        return jp[:, dof].copy()

    best = None
    for a, c in seeds:
        q = np.array([rng[j][0] + (a if j in thumb_set else c) * (rng[j][1] - rng[j][0]) for j in J])
        for _ in range(iters):
            setq(q)
            pt, pf = world_pt(d, bt, lt), world_pt(d, bf, lf)
            e = pf - pt  # aim GAP short of touching: tips meet without pressing (no contact fight in the sim)
            rows, rhs = [jac(bt, pt) - jac(bf, pf)], [e * max(0.0, 1 - PINCH_GAP / max(np.linalg.norm(e), 1e-9))]
            for cc in bad_contacts(skip_pinch=False):
                if cc.dist > -0.0005:
                    continue
                n = cc.frame[:3]
                b1, b2 = m.geom_bodyid[cc.geom1], m.geom_bodyid[cc.geom2]
                rows.append((n @ (jac(b2, cc.pos) - jac(b1, cc.pos)))[None] * 3.0)
                rhs.append(np.array([(-cc.dist + 0.001) * 3.0]))
            pr_, ph_ = parent_rows(q)
            rows += pr_
            rhs += ph_
            A, bvec = np.vstack(rows), np.concatenate(rhs)
            dq = A.T @ np.linalg.solve(A @ A.T + 1e-4 * np.eye(len(bvec)), bvec)
            dq = np.clip(dq, -0.05, 0.05)
            q = np.array([min(max(qq, rng[j][0]), rng[j][1]) for j, qq in zip(J, q + dq)])
        setq(q)
        dist = float(np.linalg.norm(world_pt(d, bt, lt) - world_pt(d, bf, lf)))
        pen = max([-c.dist for c in bad_contacts()] + [x[0] for x in parent_overlap(m, d, ppairs, pbase, 0.0)]
                  + [0.0])
        score = dist + 10 * max(0.0, pen - 0.0005)
        if best is None or score < best[0]:
            best = (score, q.copy(), dist, pen)
    _, q, dist, pen = best
    return {j: float(qq) for j, qq in zip(J, q)}, {"kin_tip_dist_mm": round(dist * 1000, 2),
                                                  "kin_max_pen_mm": round(pen * 1000, 2),
                                                  "pinch_pair": list(pinch_pair)}


# ============================================================================ tendon drive (M5, v3.1)
# export_mjcf.py writes BOTH actuator sets: a_<joint> position motors and t_<tendon> pull-only tendon
# servos (ctrl = length change vs rest, m). set_drive picks one at run time.
def tendon_acts(m):
    return [a for a in range(m.nu) if m.actuator_trntype[a] == mujoco.mjtTrn.mjTRN_TENDON]


def joint_acts(m):
    return [a for a in range(m.nu) if m.actuator_trntype[a] == mujoco.mjtTrn.mjTRN_JOINT]


def rest_tendon_lengths(m):
    d = mujoco.MjData(m)
    for j, q in hold_targets(m, hinge_ids(m)).items():
        d.qpos[m.jnt_qposadr[j]] = q
    mujoco.mj_fwdPosition(m, d)
    return d.ten_length.copy()


def tendon_rest_bias(m):
    """Set each tendon servo's rest length L0 exactly (MuJoCo path at the rest pose), so ctrl 0 = rest.
    Returns {tendon: (exported L0 mm, exact L0 mm)} (export_mjcf computes L0 analytically)."""
    L = rest_tendon_lengths(m)
    out = {}
    for a in tendon_acts(m):
        t = m.actuator_trnid[a, 0]
        kp = -m.actuator_biasprm[a, 1]
        if kp <= 0:
            continue
        out[m.tendon(t).name] = (round(m.actuator_biasprm[a, 0] / kp * 1000, 2), round(L[t] * 1000, 2))
        m.actuator_biasprm[a, 0] = kp * L[t]
    return out


def set_drive(m, mode, prof=None, keep_extra=True):
    """mode "joint": zero the tendon servos (tendons stay as passive cables, no force).
    mode "tendon": zero the joint motors of the flexion hinges (and of the extra thumb DOF unless
    keep_extra). Call tendon_rest_bias(m) first for the tendon mode."""
    if mode == "joint":
        off = tendon_acts(m)
    elif mode == "tendon":
        prof = prof or profile(m)
        extra = set(prof["extra_thumb"]) if keep_extra else set()
        off = [a for a in joint_acts(m) if m.actuator_trnid[a, 0] not in extra]
    else:
        raise ValueError("drive must be joint|tendon")
    for a in off:
        m.actuator_gainprm[a, :] = 0
        m.actuator_biasprm[a, :] = 0
    return off


def tendon_lengths_at(m, targets):
    """Tendon lengths (m) at a pose: hold pose + targets {jid: q}."""
    d = mujoco.MjData(m)
    for j, q in {**hold_targets(m, hinge_ids(m)), **targets}.items():
        d.qpos[m.jnt_qposadr[j]] = q
    mujoco.mj_fwdPosition(m, d)
    return d.ten_length.copy()


def tendon_ctrl(m, targets, L0=None):
    """{actuator id: ctrl} (length change vs rest) that makes every tendon servo aim at `targets` pose."""
    L0 = rest_tendon_lengths(m) if L0 is None else L0
    L = tendon_lengths_at(m, targets)
    return {a: float(L[m.actuator_trnid[a, 0]] - L0[m.actuator_trnid[a, 0]]) for a in tendon_acts(m)}


def tendon_moments(m, d, eps=1e-4):
    """d(length)/d(q) for every tendon x hinge (m/rad), finite differences at d's current qpos."""
    q0 = d.qpos.copy()
    mujoco.mj_fwdPosition(m, d)
    L0 = d.ten_length.copy()
    hs = hinge_ids(m)
    M = np.zeros((m.ntendon, len(hs)))
    for k, j in enumerate(hs):
        d.qpos[:] = q0
        d.qpos[m.jnt_qposadr[j]] += eps
        mujoco.mj_fwdPosition(m, d)
        M[:, k] = (d.ten_length - L0) / eps
    d.qpos[:] = q0
    mujoco.mj_fwdPosition(m, d)
    return M, hs


def tendon_path(m, d, t):
    """World points of tendon t's path + labels (site name or wrap geom name)."""
    pts, lab = [], []
    for w in range(d.ten_wrapadr[t], d.ten_wrapadr[t] + d.ten_wrapnum[t]):
        obj = int(np.ravel(d.wrap_obj)[w])
        pts.append(d.wrap_xpos.reshape(-1, 3)[w].copy())
        lab.append(m.geom(obj).name if obj >= 0 else "site")
    return pts, lab
