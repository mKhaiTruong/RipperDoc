"""Numeric "clean joins" check of a cyberware hand with tendon cables (no renders, ~10 s).

  blender -b --factory-startup --python assets-pipeline/tools/check_cables.py -- <params.json> [--json out.json]

Builds the parts in memory (no glb), poses the digits at 0 / 45 / 90 % of max flex and compares the
drawn extensor cables with the ideal tendon path (line -> arc on the guide pulley -> line ...).
A point is "visible" when it is outside every non-cable solid. Lengths in mm. Lower is better
except sleeve_rim_visible. Keys of the printed CABLE_CHECK json:
  gap_max             largest distance from a visible point of the ideal path to the nearest cable centreline
  fork_len, fork_max  visible cable that leaves the ideal path by > 0.5 mm at MCP/PIP (length per pose summed
                      over the digits, worst offset; the thumb's palm lead is not counted): the loose stubs that make a cable look broken
  bare_color_changes  digits whose yellow -> black change is not covered by a sleeve
  sleeve_rim_visible  share of the palm sleeve's front rim outside the metacarpal, per finger (1 = complete ring)
  plate_overhang      how far palm plates stick out past the palm chassis (cut edge at the finger
                      base, y > 66)
  root_step           metacarpal top (distal end) minus proximal shell top, per finger
  root_below_chassis  dorsal chassis top minus proximal shell top, per finger (> 0 = finger hangs lower)
  dip_bend            total turning angle (deg) of the visible cable at DIP, rest pose, per digit
  dip_hook            worst visible offset from the ideal path at DIP, rest pose
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
import parts_lib as pl  # noqa: E402

ropes, parts = {}, []
DIRS = [Vector(v).normalized() for v in ((.31, .47, .83), (-.72, .22, -.41), (.13, -.91, .27))]


def capture(P):
    o_rope, o_add = pl.rope, pl.Build.add

    def rope(points, r, radial, *a):
        bm = o_rope(points, r, radial, *a)
        bm.verts.ensure_lookup_table()  # ring centres of the real mesh (rings are created in order)
        n = len(bm.verts) // radial
        ropes[id(bm)] = ([sum((bm.verts[i * radial + k].co for k in range(radial)), Vector()) / radial
                          for i in range(n)], r)
        return bm

    def add(self, nd, mat, bm, mtx=None):
        c = bm.copy()
        if mtx is not None:
            bmesh.ops.transform(c, matrix=mtx, verts=c.verts)
        parts.append({"node": nd if isinstance(nd, str) else nd.name, "mat": mat, "type": self.cur_spec["type"],
                      "digit": getattr(self, "cur_digit", None), "rope": ropes.pop(id(bm), None),
                      "bvh": BVHTree.FromBMesh(c), "v": [v.co.copy() for v in c.verts]})
        c.free()
        o_add(self, nd, mat, bm, mtx)
    pl.rope, pl.Build.add = rope, add
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b = pl.Build(P)
    pl.build_parts(b)
    return b


def inside(bvh, p):
    votes = 0
    for d in DIRS:
        n, o = 0, p.copy()
        while n < 60:
            h = bvh.ray_cast(o, d)
            if h[0] is None:
                break
            n += 1
            o = h[0] + d * 1e-4
        votes += n % 2
    return votes >= 2


def resample(pts, step=0.3):
    out = [pts[0]]
    for a, c in zip(pts, pts[1:]):
        k = max(1, int(math.ceil((c - a).length / step)))
        out += [a.lerp(c, i / k) for i in range(1, k + 1)]
    return out


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    P = json.load(open(a[0], encoding="utf-8"))
    b = capture(P)
    E, digits = P["tendons"]["extensor"], P["tendons"]["digits"]
    fingers = [d for d in digits if d != "thumb"]
    solids = [p for p in parts if p["rope"] is None]
    cables = [p for p in parts if p["rope"] and p["type"] == "tendons"]
    res = {"id": P["id"], "gap_max": 0.0, "fork_len": {}, "fork_max": 0.0}

    def world(frac):
        W = {}
        for nd in b.nodes:
            m = nd.local.copy()
            for dg in digits:
                nodes, _, _, keys = b.digit(dg)
                if nd.name in nodes[1:]:
                    m = m @ pl.R(-frac * b.joint_max(keys[nodes.index(nd.name) - 1]), 'X')
            W[nd.name] = (W[nd.parent.name] if nd.parent else Matrix()) @ m
        return W

    for frac in (0.0, 0.45, 0.9):
        W = world(frac)
        inv = {n: m.inverted() for n, m in W.items()}
        vis = lambda p: not any(inside(s["bvh"], inv[s["node"]] @ p) for s in solids)  # noqa: E731
        fork = 0.0
        for dg in digits:
            nodes, t, L, keys = b.digit(dg)
            e = [x * t for x in E["arm"]]
            loc = [None] + [b.by_name[nodes[j]].local for j in (1, 2, 3)]
            gd = E.get("guide", {}).get(dg)
            ideal = [loc[1] @ Vector(gd or E["lead"].get(dg, E["lead"]["default"]))]
            for j in (1, 2, 3):
                q = frac * b.joint_max(keys[j - 1])
                ideal += [W[nodes[j - 1]] @ loc[j] @ pl.R(-q * i / 20, 'X') @ Vector((0, 0, e[j - 1]))
                          for i in range(21)]
            n_gap = len(resample(ideal))
            ideal = resample(ideal + [W[nodes[3]] @ Vector((0, E["insert"] * L[2], e[2]))])
            mine = [c for c in cables if c["digit"] == dg]
            cl = []
            for c in mine:
                for p in resample(c["rope"][0]):
                    cl.append((W[c["node"]] @ p, c["node"] == nodes[2] and p.y > L[1] - 1.0, c))
                if frac == 0 and c["node"] == nodes[2]:  # real ring-to-ring turning of the visible DIP cable
                    rp = [q for q in c["rope"][0]]
                    bend = sum(math.degrees((y - x).angle(z - y)) for x, y, z in zip(rp, rp[1:], rp[2:])
                               if y.y > L[1] - 4.0 and vis(W[nodes[2]] @ y))
                    res.setdefault("dip_bend", {})[dg] = round(bend, 1)
            for p in ideal[:n_gap:2]:
                if vis(p):
                    res["gap_max"] = max(res["gap_max"], min((p - q[0]).length for q in cl))
            hook = 0.0
            for p, dip, c in cl:
                off = min((p - q).length for q in ideal)
                if not dip:
                    if off > 0.5 and not (c["node"] == "palm" and dg == "thumb") and vis(p):
                        fork += 0.3
                        res["fork_max"] = max(res["fork_max"], off)
                elif frac == 0 and vis(p):
                    hook = max(hook, off)
            if frac == 0:
                res["dip_hook"] = round(max(res.get("dip_hook", 0.0), hook), 2)
                ys = [c for c in mine if c["mat"] != "cable_yellow"]
                y_first = ys[0]["rope"][0][0]
                res["bare_color_changes"] = res.get("bare_color_changes", 0) + int(vis(W[ys[0]["node"]] @ y_first))
        res["fork_len"][f"{int(frac * 100)}%"] = round(fork, 1)
    W = world(0.0)
    res["gap_max"], res["fork_max"] = round(res["gap_max"], 2), round(res["fork_max"], 2)
    # ---- finger base: sleeve, plates, root step
    palm = [s for s in solids if s["node"] == "palm"]
    chassis = [s for s in palm if s["type"] == "palm_chassis"]
    res["sleeve_rim_visible"], res["root_step"], res["root_below_chassis"] = {}, {}, {}
    top_ch = max(v.z for s in chassis for v in s["v"])
    for dg in fingers:
        fr = W[f"{dg}_prox"]
        fi = fr.inverted()
        sl = [s for s in palm if s["type"] == "tendons" and s["digit"] == dg]
        for s in sl[:1]:
            ys = [(fi @ v).y for v in s["v"]]
            rim = [v for v, y in zip(s["v"], ys) if y > max(ys) - 0.6]
            oth = [o for o in palm if o is not s]
            res["sleeve_rim_visible"][dg] = round(sum(not any(inside(o["bvh"], v) for o in oth) for v in rim)
                                                  / len(rim), 2)
        shell = [s for s in solids if s["node"] == f"{dg}_prox" and s["mat"] == "shell_grey"][0]
        stop = max((fr @ v).z for v in shell["v"])
        best = None
        for s in palm:
            if s["type"] == "metacarpals" and s["mat"] == "shell_grey":
                lv = [(fi @ v) for v in s["v"]]
                if abs(sum(v.x for v in lv) / len(lv)) < 3:
                    ym = max(v.y for v in lv)
                    best = max((fr @ v).z for v in lv if v.y > ym - 4)
        res["root_step"][dg] = round(best - stop, 1)
        res["root_below_chassis"][dg] = round(top_ch - stop, 1)
    ov = 0.0
    for s in palm:
        if s["type"] == "palm_plates":
            for v in s["v"]:
                if v.y < 66:
                    continue
                p = Vector((v.x, v.y, max(v.z, -12.9)))
                if not any(inside(c["bvh"], p) for c in chassis):
                    ov = max(ov, min(c["bvh"].find_nearest(p)[3] for c in chassis))
    res["plate_overhang"] = round(ov, 2)
    print("CABLE_CHECK", json.dumps(res))
    if "--json" in a:
        json.dump(res, open(a[a.index("--json") + 1], "w", encoding="utf-8"), indent=2)


main()
