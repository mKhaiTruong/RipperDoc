"""Note mode helpers for compare_view.py: turn a viewer selection into one JSON line in feedback.jsonl."""
import json
import math
import os
import time

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FEEDBACK = os.path.join(HERE, "feedback.jsonl")
HELP = ("NOTE MODE: double-click a part -> press ENTER -> type the note in this terminal.\n"
        "          (empty line = cancel; nothing selected = general note; ENTER because N is MuJoCo's 'constraint' toggle)\n"
        "          notes are saved to assets-pipeline/lab/feedback.jsonl")


def cam_pos(cam):
    az, el = math.radians(cam.azimuth), math.radians(cam.elevation)
    fwd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    return np.asarray(cam.lookat) - cam.distance * fwd


def find_geom(m, d, body, point, cam=None):
    """Geom under the selected point: ray from the camera side, else the nearest geom of the body."""
    if cam is not None:
        o = cam_pos(cam)
        vec = point - o
        vec /= np.linalg.norm(vec)
        gid = np.zeros(1, dtype=np.int32)
        start = point - vec * 0.02  # start just in front of the point so only the clicked surface counts
        mujoco.mj_ray(m, d, start, vec, None, 1, -1, gid)
        if gid[0] >= 0 and m.geom_bodyid[gid[0]] == body:
            return int(gid[0])
    gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] == body]
    if not gs:
        return None
    return min(gs, key=lambda g: np.linalg.norm(d.geom_xpos[g] - point))


def save_note(m, d, body, point, note, hand_xml, drive, pose, cam=None, path=FEEDBACK):
    """body < 1 or None = nothing selected (general note). Returns the record."""
    gname = bname = hand = None
    if body is not None and body > 0:
        g = find_geom(m, d, body, np.asarray(point), cam)
        bname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(body))
        if g is not None:
            gname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom#{g}"
        hand = "shadow" if (bname or "").startswith("ref_") else "ours"
    joints = {}
    for j in range(m.njnt):
        if m.jnt_type[j] in (mujoco.mjtJoint.mjJNT_HINGE, mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_BALL):
            if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE:
                n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or f"j{j}"
                if hand is None or n.startswith("ref_") == (hand == "shadow"):
                    joints[n] = round(math.degrees(float(d.qpos[m.jnt_qposadr[j]])), 1)
    t = float(d.time)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "hand_xml": hand_xml, "hand": hand, "geom": gname,
           "body": bname, "world_point": None if body is None or body < 1 else [round(float(x), 4) for x in point],
           "pose": pose, "time_s": round(t, 3), "cycle_phase": round((t % 3.0) / 3.0, 3), "drive": drive,
           "joints_deg": joints, "note": note}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"saved: {gname} — {note}")
    return rec
