"""Note mode helpers for compare_view.py: the part under the mouse cursor -> one JSON line in feedback.jsonl.

The passive viewer does not give Python the cursor, so it is read from Windows (ctypes, read-only) for the
viewer window of THIS process. Not on Windows: no cursor, so every note is a general note.
"""
import ctypes
import json
import math
import os
import sys
import time

import mujoco
import numpy as np

WINDOWS = os.name == "nt"
if WINDOWS:
    import msvcrt
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32")
    user32.WindowFromPoint.argtypes, user32.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND

HERE = os.path.dirname(os.path.abspath(__file__))
FEEDBACK = os.path.join(HERE, "feedback.jsonl")
HELP = ("NOTE MODE: point the mouse at a part (its name shows in the 3D window) -> press ENTER, no click needed\n"
        "          -> the part turns magenta -> type the note in THIS terminal, ENTER to save.\n"
        "          (empty line = cancel; not pointing at a hand = general note)\n"
        "          ENTER works from the 3D window and from this terminal; SPACE / RIGHT ARROW need the 3D window focused.\n"
        "          notes are saved to assets-pipeline/lab/feedback.jsonl")
MAGENTA = (1.0, 0.0, 1.0)  # not used by either hand


def find_window():
    """This process's own viewer window (by pid: another viewer may have the same title), or None."""
    if not WINDOWS:
        return None
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(h, _):
        h, pid, cls = wintypes.HWND(h), wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        user32.GetClassNameW(h, cls, 64)
        if pid.value == os.getpid() and cls.value.startswith("GLFW") and user32.IsWindowVisible(h):
            found.append(h.value)
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def cursor(hwnd):
    """Cursor in window pixels (x from the left, y from the BOTTOM, like the viewer's viewport), or None if it
    is outside the window or over another window in front. GLFW makes the process DPI aware: no scaling needed."""
    if hwnd is None:
        return None
    p, r = wintypes.POINT(), wintypes.RECT()
    user32.GetCursorPos(ctypes.byref(p))
    if user32.WindowFromPoint(p) != hwnd:
        return None
    user32.ScreenToClient(wintypes.HWND(hwnd), ctypes.byref(p))
    user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r))
    return p.x, r.bottom - 1 - p.y


def enter_in_terminal():
    """True if ENTER was pressed in the terminal (it keeps the focus after a note). Eats other waiting keys."""
    hit = False
    while WINDOWS and sys.stdin.isatty() and msvcrt.kbhit():
        hit |= msvcrt.getwch() == "\r"
    return hit


def pick(m, d, v, scn, cur):
    """(body, geom, world point) of the hand part drawn at cursor(), or None (background, floor, no cursor).
    scn: any MjvScene of this model; only its camera is used."""
    vp = v.viewport
    if cur is None or not vp or vp.width <= 0 or vp.height <= 0:
        return None
    x, y = (cur[0] + 0.5 - vp.left) / vp.width, (cur[1] + 0.5 - vp.bottom) / vp.height
    if not (0 < x < 1 and 0 < y < 1):
        return None
    pt = np.zeros(3)
    gid, flex, skin = (np.full((1, 1), -1, dtype=np.int32) for _ in range(3))
    with v.lock():
        mujoco.mjv_updateCamera(m, d, v.cam, scn)
        body = mujoco.mjv_select(m, d, v.opt, vp.width / vp.height, x, y, scn, pt, gid, flex, skin)
    return (body, int(gid[0, 0]), pt) if body > 0 else None


def geom_name(m, g):
    return m.geom(g).name or f"geom#{g}"


def save_note(m, d, body, point, note, hand_xml, drive, pose, geom=None, path=FEEDBACK):
    """body < 1 or None = nothing selected (general note). Returns the record."""
    gname = bname = hand = None
    if body is not None and body > 0:
        bname = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, int(body))
        if geom is not None:
            gname = geom_name(m, geom)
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
