"""params.json -> MuJoCo MJCF of a cyberware hand (same source and same parts_lib as the glb build).

  "$B" -b --factory-startup --python assets-pipeline/lab/export_mjcf.py -- \
      assets-pipeline/cyberware/rd-h3/params.json [--out-dir assets-pipeline/lab/out/rd-h3]

Writes <out-dir>/hand.xml + <out-dir>/meshes/*.stl. Does NOT export or touch the glb / meta.json.

How it works: runs parts_lib.Build + build_parts exactly like build_cyberware.py, but wraps
Build.add so every part (shell, joint band, bolt, plate, cable...) is also kept as its own mesh,
in the local frame of its rig node. Then:
  - one MuJoCo body per rig node (palm fixed to world, <f>_prox/_mid/_dist, thumb_meta/_prox/_dist),
    body pos/quat = the node's local matrix (so qpos 0 = the glb rest pose, rest_flex_deg included);
  - one hinge per finger node at the node pivot, axis = -X local (positive = flex toward the palm):
    <f>_mcp/_pip/_dip, thumb_cmc/_mcp/_ip. Optional extra DOF from params anatomy.thumb.dof (e.g.
    thumb_cmc_abd, thumb_cmc_rot, see parts_lib docstring) become extra hinges in the same body,
    written BEFORE the flex hinge (MuJoCo applies joints of one body in order = same as the glb rig);
  - one mesh geom per part; MuJoCo collides with the convex hull of each part mesh. Parts whose
    largest side < SMALL_MM (bolt heads, light strips) are visual only;
  - one position actuator per hinge; contacts parent<->child are excluded (MuJoCo's default
    filterparent + explicit <exclude>), everything else collides.
  - optional params "tendons" (RD-H3 v3.1, routes from parts_lib Build.tendon_routes = the same numbers
    the glb cables use): one <spatial> tendon per cable (sites + guide-pulley wrap cylinders, hidden
    group 3) and one pull-only tendon servo per cable (<general>, ctrl = length change vs rest in m,
    0 = rest; force = kp*(ctrl + L0 - length) - kv*velocity, clamped to [-fmax, 0]).
    DRIVE SWITCH: the xml holds BOTH actuator sets (a_<joint> position motors, then t_<tendon> servos).
    Both hold the rest pose at ctrl 0. Lab code picks one at run time: handlab.set_drive(m, "joint" |
    "tendon") zeroes the other set (run_tests.py: M1-M4 joint drive, M5 tendon drive;
    compare_view.py --drive joint|tendon). Parts with "collide": false (the glb cables) are visual only.
Units: metres (mm * 0.001). Frame = params design frame (X thumb side, Y fingers, Z dorsal), not
the glTF frame. Deterministic: same params -> same files.

Joint ranges of extra DOF: lab.joint_range_deg[<joint name>] (default EXTRA_RANGE).
Joint ranges: params.json (schema v1) has no joint limits. Unless params has
lab.joint_range_deg {"mcp":[lo,hi], "pip":..., "dip":..., "thumb_cmc":..., "thumb_mcp":..., "thumb_ip":...},
DEFAULT_RANGES below are used (typical human active flexion, degrees relative to the rest pose).
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "assets-pipeline", "blender"))
import parts_lib as pl  # noqa: E402

MM = 0.001
SMALL_MM = 6.0  # parts smaller than this (largest bbox side) are visual only
DEFAULT_RANGES = {"mcp": [0, 90], "pip": [0, 100], "dip": [0, 80],
                  "thumb_cmc": [0, 50], "thumb_mcp": [0, 55], "thumb_ip": [0, 80]}
EXTRA_RANGE = [0, 45]
JOINT_OF = {"prox": "mcp", "mid": "pip", "dist": "dip"}
THUMB_JOINT_OF = {"thumb_meta": "thumb_cmc", "thumb_prox": "thumb_mcp", "thumb_dist": "thumb_ip"}


def capture_build(P):
    """Run the normal build, recording each Build.add call as (node, mat, verts[mm], tris)."""
    parts = []
    orig_add = pl.Build.add

    def add(self, nd, mat, bm, mtx=None):
        name = nd if isinstance(nd, str) else nd.name
        collide = getattr(self, "cur_spec", {}).get("collide", True)
        if mtx is not None:
            bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
        cp = bm.copy()
        bmesh.ops.triangulate(cp, faces=cp.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
        cp.verts.index_update()
        verts = [tuple(v.co) for v in cp.verts]
        tris = [tuple(v.index for v in f.verts) for f in cp.faces]
        cp.free()
        parts.append((name, mat, verts, tris, collide))
        return orig_add(self, nd, mat, bm, None)

    pl.Build.add = add
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        b = pl.Build(P)
        pl.build_parts(b)
    finally:
        pl.Build.add = orig_add
    return b, parts


def write_stl(path, verts, tris):
    with open(path, "wb") as fh:
        fh.write(b"ripperdoc lab part".ljust(80, b" "))
        fh.write(struct.pack("<I", len(tris)))
        for t in tris:
            a, b_, c = (verts[i] for i in t)
            u = [b_[k] - a[k] for k in range(3)]
            v = [c[k] - a[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            ln = math.sqrt(sum(x * x for x in n)) or 1.0
            fh.write(struct.pack("<12fH", *(x / ln for x in n), *(x * MM for x in a), *(x * MM for x in b_),
                                 *(x * MM for x in c), 0))


def f6(x):
    return "%.6g" % (0.0 if abs(x) < 1e-12 else x)


def wrap_len(a, b_, r, side):
    """Length of a tendon piece from point a to b_ (cylinder frame: axis X, mm) around a cylinder of
    radius r on side +1 (+Z) / -1 (-Z), MuJoCo style: wrap only if the straight YZ segment cuts the
    circle; axial (X) travel spread along the 2D path (helix)."""
    A, B = (a[1], a[2]), (b_[1], b_[2])
    dx = b_[0] - a[0]
    seg = (B[0] - A[0], B[1] - A[1])
    l2 = seg[0] ** 2 + seg[1] ** 2
    tt = max(0.0, min(1.0, -(A[0] * seg[0] + A[1] * seg[1]) / l2)) if l2 > 0 else 0.0
    cpt = (A[0] + tt * seg[0], A[1] + tt * seg[1])
    straight = math.sqrt(l2)
    if math.hypot(*cpt) >= r or math.hypot(*A) <= r or math.hypot(*B) <= r:
        return math.sqrt(straight ** 2 + dx ** 2)
    best = None
    for sgn in (1, -1):  # +1 = counter-clockwise in the (y, z) plane
        da, db = math.hypot(*A), math.hypot(*B)
        aa, ab = math.acos(r / da), math.acos(r / db)
        ta = math.atan2(A[1], A[0]) + sgn * aa
        tb = math.atan2(B[1], B[0]) - sgn * ab
        arc = (sgn * (tb - ta)) % (2 * math.pi)
        if arc > 2 * math.pi - 1e-6:
            arc = 0.0
        mid = ta + sgn * arc / 2
        score = math.sin(mid) * side  # MuJoCo: the side closest to the sidesite (+Z or -Z)
        L2 = math.sqrt(da * da - r * r) + math.sqrt(db * db - r * r) + r * arc
        if best is None or score > best[0]:
            best = (score, L2)
    best = best[1]
    L2 = best if best is not None else straight
    return math.sqrt(L2 ** 2 + dx ** 2)


def tendon_xml(b, P, routes):
    """-> (site/geom lines per node, tendon lines, actuator lines, info). All mm -> m."""
    TD = P["tendons"]
    dv = TD["drive"]
    per_node, tlines, alines, info = {}, [], [], {}
    world = lambda nd: b.world(b.by_name[nd])  # noqa: E731  rest world (palm) matrix of a node
    for rt in routes:
        nm = rt["name"]
        ext = rt["kind"] == "ext"
        items, pts = [], []
        for k, el in enumerate(rt["path"]):
            if el[0] == "site":
                _, nd, v = el
                sn = f"s_{nm}_{k}"
                per_node.setdefault(nd, []).append(
                    f'<site name="{sn}" pos="{f6(v.x * MM)} {f6(v.y * MM)} {f6(v.z * MM)}" size="0.0008" '
                    f'group="3"/>')
                items.append(f'      <site site="{sn}"/>')
                pts.append(("site", nd, v))
            else:
                _, nd, r, side = el
                gn, ss = f"w_{nm}_{k}", f"ss_{nm}_{k}"
                per_node.setdefault(nd, []).append(
                    f'<geom class="wrap" name="{gn}" size="{f6(r * MM)} 0.003"/>')
                per_node.setdefault(nd, []).append(
                    f'<site name="{ss}" pos="0 0 {f6(side * (r + 6) * MM)}" size="0.0005" group="3"/>')
                items.append(f'      <geom geom="{gn}" sidesite="{ss}"/>')
                pts.append(("wrap", nd, r, side))
        # rest length (analytic; handlab.tendon_rest_bias recomputes it exactly with MuJoCo at load)
        pieces = []
        i = 0
        while i < len(pts) - 1:
            a = pts[i]
            pa = world(a[1]) @ a[2]
            if pts[i + 1][0] == "wrap":
                _, wn, r, side = pts[i + 1]
                c = pts[i + 2]
                Wi = world(wn).inverted()
                pieces.append(wrap_len(Wi @ pa, Wi @ (world(c[1]) @ c[2]), r, side))
                i += 2
            else:
                c = pts[i + 1]
                pieces.append((world(c[1]) @ c[2] - pa).length)
                i += 1
        L0 = sum(pieces)
        L0 *= MM
        color = "0.95 0.72 0.1 1" if ext else "0.2 0.8 1 1"
        tlines.append(f'    <spatial name="{nm}" width="{0.0011 if ext else 0.0008}" rgba="{color}">')
        tlines += items
        tlines.append("    </spatial>")
        kp, kv, fm = dv["kp"], dv["kv"], dv["fmax"]
        alines.append(f'    <general name="t_{nm}" tendon="{nm}" gainprm="{kp}" biastype="affine" '
                      f'biasprm="{f6(kp * L0)} {-kp} {-kv}" forcelimited="true" forcerange="{-fm} 0"/>')
        info[nm] = {"rest_len_mm": round(L0 / MM, 2), "crosses": rt["crosses"], "kind": rt["kind"],
                    "arms_mm": [round(a, 2) for a in rt["arms"]]}
    return per_node, tlines, alines, info


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--out-dir")]
    if not pos:
        raise SystemExit("usage: blender -b --python export_mjcf.py -- <params.json> [--out-dir DIR]")
    params_path = os.path.abspath(pos[0])
    with open(params_path, encoding="utf-8") as fh:
        P = json.load(fh)
    out_dir = os.path.abspath(args[args.index("--out-dir") + 1]) if "--out-dir" in args else \
        os.path.join(HERE, "out", P["id"])
    mesh_dir = os.path.join(out_dir, "meshes")
    os.makedirs(mesh_dir, exist_ok=True)
    for fn in os.listdir(mesh_dir):
        if fn.endswith(".stl"):
            os.remove(os.path.join(mesh_dir, fn))

    ranges = dict(DEFAULT_RANGES)
    ranges.update(P.get("lab", {}).get("joint_range_deg", {}))
    b, parts = capture_build(P)
    extra = {}
    for jn, node, ax in b.extra_dof():
        extra.setdefault(node, []).append((jn, ax))

    # ---- assets + geoms per node
    assets, geoms = [], {nd.name: [] for nd in b.nodes}
    count = {}
    for node, mat, verts, tris, collide in parts:
        if not tris:
            continue
        i = count.get(node, 0)
        count[node] = i + 1
        name = f"{node}_{i:02d}_{mat}"
        write_stl(os.path.join(mesh_dir, name + ".stl"), verts, tris)
        assets.append(f'    <mesh name="{name}" file="meshes/{name}.stl"/>')
        ext = max(max(v[k] for v in verts) - min(v[k] for v in verts) for k in range(3))
        rgba = " ".join(f6(c) for c in P["materials"][mat]["color"])
        cls = "col" if ext >= SMALL_MM and collide else "vis"
        geoms[node].append(f'<geom class="{cls}" name="g_{name}" mesh="{name}" rgba="{rgba}"/>')

    # ---- bodies (nodes are created parent-first)
    children = {nd.name: [] for nd in b.nodes}
    for nd in b.nodes:
        if nd.parent:
            children[nd.parent.name].append(nd)
    joints, excludes = [], []

    def joint_name(nd):
        if nd.name in THUMB_JOINT_OF:
            return THUMB_JOINT_OF[nd.name]
        f, seg = nd.name.rsplit("_", 1)
        return f"{f}_{JOINT_OF[seg]}"

    def body_xml(nd, ind):
        loc, q, _ = nd.local.decompose()
        sp = " " * ind
        lines = [f'{sp}<body name="{nd.name}" pos="{f6(loc.x * MM)} {f6(loc.y * MM)} {f6(loc.z * MM)}" '
                 f'quat="{f6(q.w)} {f6(q.x)} {f6(q.y)} {f6(q.z)}">']
        if nd.parent is not None:
            jn = joint_name(nd)
            key = jn if jn.startswith("thumb") else jn.rsplit("_", 1)[1]
            for ej, ax in extra.get(nd.name, []):
                elo, ehi = ranges.get(ej, EXTRA_RANGE)
                lines.append(f'{sp}  <joint name="{ej}" axis="{f6(ax.x)} {f6(ax.y)} {f6(ax.z)}" '
                             f'range="{elo} {ehi}"/>')
                joints.append(ej)
            lo, hi = ranges[key]
            lines.append(f'{sp}  <joint name="{jn}" range="{lo} {hi}"/>')
            joints.append(jn)
            excludes.append((nd.parent.name, nd.name))
        lines += [f"{sp}  {g}" for g in geoms[nd.name]]
        for c in children[nd.name]:
            lines += body_xml(c, ind + 2)
        lines.append(f"{sp}</body>")
        return lines

    routes = b.tendon_routes()
    t_nodes, t_lines, t_acts, t_info = tendon_xml(b, P, routes) if routes else ({}, [], [], {})
    for nd, lines in t_nodes.items():
        geoms[nd] += lines
    root = b.by_name["palm"]
    body = body_xml(root, 4)
    # ctrl = target angle in radians (MuJoCo converts joint ranges to radians, not ctrl)
    acts = [f'    <position name="a_{j}" joint="{j}"/>' for j in joints]
    tendon_block = ("  <tendon>\n" + "\n".join(t_lines) + "\n  </tendon>\n") if t_lines else ""
    xml = f"""<!-- Generated by assets-pipeline/lab/export_mjcf.py from {os.path.relpath(params_path, REPO).replace(os.sep, '/')}
     ({P['id']} v{P['version']}). Do not edit by hand. Units: m, angles: deg. Frame: design frame
     (X thumb side, Y fingers, Z dorsal). Left hand. Joint ranges: {json.dumps(ranges)} -->
<mujoco model="{P['id']}">
  <compiler angle="degree" meshdir="." autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast"/>
  <default>
    <joint type="hinge" axis="-1 0 0" damping="0.05" armature="0.0005"/>
    <position kp="0.5" dampratio="1"/>
    <mesh inertia="convex"/>
    <default class="col">
      <geom type="mesh" density="1500" contype="1" conaffinity="1" group="0"/>
    </default>
    <default class="vis">
      <geom type="mesh" contype="0" conaffinity="0" density="0" group="1"/>
    </default>
    <default class="wrap">
      <geom type="cylinder" quat="0.707107 0 0.707107 0" contype="0" conaffinity="0" density="0" group="3"
            rgba="0.5 0.5 0.5 0.3"/>
    </default>
  </default>
  <asset>
{chr(10).join(assets)}
  </asset>
  <worldbody>
    <light pos="0 0.1 0.6" dir="0 0 -1"/>
{chr(10).join(body)}
  </worldbody>
  <contact>
{chr(10).join(f'    <exclude body1="{a}" body2="{c}"/>' for a, c in excludes)}
  </contact>
{tendon_block}  <actuator>
{chr(10).join(acts)}
{chr(10).join(t_acts)}
  </actuator>
</mujoco>
"""
    xml_path = os.path.join(out_dir, "hand.xml")
    with open(xml_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    print("MJCF_EXPORT", json.dumps({"xml": xml_path, "parts": len(assets), "joints": joints,
                                     "ranges_deg": ranges, "ranges_from_params": "lab" in P,
                                     "tendons": t_info}))


main()
