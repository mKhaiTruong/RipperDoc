"""Shared helpers for the RipperDoc MuJoCo lab (run_tests.py, compare_view.py).

A "profile" maps a hand model to the joints the tests care about:
  flex[finger] = [mcp, pip, dip] joint names (thumb: [cmc, mcp, ip]), positive = flexion.
Two layouts are recognised automatically:
  - RipperDoc export (export_mjcf.py): joints <finger>_mcp/_pip/_dip, thumb_cmc/_mcp/_ip.
  - Menagerie shadow_hand (left or right, prefix lh_/rh_): FF/MF/RF/LF J3 (MCP), J2 (PIP), J1 (DIP);
    thumb THJ4 (CMC flex), THJ2 (MCP), THJ1 (IP). Shadow's other joints (wrist, abduction, THJ5/3,
    LFJ5) are held at 0 so the hand base stays still.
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
        kind = "ripperdoc"
    else:
        side = "lh_" if has("lh_FFJ3") else "rh_" if has("rh_FFJ3") else None
        if side is None:
            raise ValueError("unknown hand layout (need <f>_mcp joints or shadow_hand lh_/rh_ joints)")
        p = prefix + side
        for f, s in SHADOW.items():
            flex[f] = [p + f"{s}J3", p + f"{s}J2", p + f"{s}J1"]
        flex["thumb"] = [p + "THJ4", p + "THJ2", p + "THJ1"]
        kind = "shadow_hand"
    ids = {f: [m.joint(n).id for n in js] for f, js in flex.items()}
    return {"kind": kind, "flex": flex, "ids": ids}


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
