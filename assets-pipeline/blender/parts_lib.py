"""RipperDoc cyberware parts library (Blender bpy/bmesh, deterministic, no randomness).

Agents: read this docstring block + assets-pipeline/cyberware/SCHEMA.md, not the code.
Every part function = `part_<type>(b, spec)`; `spec` is one entry of params.json "parts"
(plain numbers/lists/strings). `b` is the Build context (materials, rig nodes, anatomy).

DESIGN FRAME (mm): X lateral (thumb side = +X), Y along fingers (wrist joint y=0), Z dorsal.
Export rotates 180 deg about Z and scales -> glTF: Y up = back of hand, +Z fingers, -Z wrist,
thumb at -X (LEFT hand), longest side = export.fit_longest, bbox centred.

COMMON PART KEYS (any part):
  type   part function name without "part_"            node  rig node to attach to (default "palm")
  mat    material name (from params "materials")       frame "palm" (identity, default) |
  xf     transform ops, applied left->right as            "mcp:<finger>" (MCP pivot, splayed) |
         matrix product: ["T",x,y,z] ["R",deg,"X|Y|Z"]     "thumb_cmc" (CMC pivot, splayed)
         ["S",x,y,z]                                   mirror_x  true -> also emit an X-mirrored copy
  bolts  [[x,y,z],...] bolt heads in the part frame       (mirrored copy first; T.x and R about Y/Z
  bolt_r bolt radius (default style.bolt.r)               are negated; part must be X-symmetric)

PART TYPES (geometry params; all lengths mm, angles deg):
  box               size [w(x),l(y),h(z)], bevel, segs. Centred at origin of frame@xf.
  tapered_box       y [y0,y1], w [w0,w1], t [t0,t1], zc [z0,z1] (centre height at each end), bevel, segs.
  elliptic_cylinder rx, rz, y [y0,y1] (axis along Y), segs, bevel, bevel_segs (only cap rims bevelled).
  sphere            r, segs (24), rings (12). Centred at origin of frame@xf (e.g. a ball housing centred
                    on the thumb CMC pivot: concentric with the pivot, so it never jams the joint).
  palm_chassis      outline from anatomy.palm_outline (CCW, XY), z [z0,z1], bevel, segs, min_angle.
                    Optional outline [[x,y]..] overrides anatomy.palm_outline (palm_plates too).
  wrist_connector   rx, rz, y0 (bottom). layers [{mat, inset[drx,drz], h, y (centre, rel. y0), segs,
                    bevel, bsegs}], pins {count, r, len, spacing, y, overlap, segs, bevel, bsegs, mat},
                    sectors {count, start, step, half_angle, inset, thick, y[a,b], bevel, bsegs, n, mats[],
                    window {size[3], bevel, segs, inset, y, mat}}  (curved armour ring + dark windows).
  cable_bundle      targets [{finger, local[x,y], z} | {point[x,y,z]}], spacing (x at wrist), radius,
                    radial_segments, step, strands, pitch, groove_depth,
                    path {y[], z[], blend[]}: control pts (x_wrist + (tgt.x-x_wrist)*blend, y, z) + target.
  dorsal_plate      polygon [[x,y]..] (convex CCW), scale, center [x,y], z [z0,z1], bevel, segs, inset,
                    recess, skirt {scale[sx,sy], top_drop, bevel, segs, mat}, plate_bolts [[x,y]],
                    bolt_r, bolt_drop, text {body, size, space_line, resolution, extrude, offset[3], mat}.
  metacarpals       fingers [names], base_y (abs. y of shell base), end_y (local), w [f0,f1] (x finger w),
                    t [t0,t1], top_z (abs. dorsal height), rise, bevel, segs, bolt_r, bolt_dz, mcp_band.
  palm_plates       seeds [[x,y]..] (Voronoi cells inside palm outline), outline_inset, gap, cell_inset,
                    z [z0,z1], bevel, segs, min_angle.
  finger_chains     fingers [names] -> nodes <f>_prox/_mid/_dist: shells, PIP/DIP bands, bolts.
                    Uses anatomy.fingers + style (taper, tip_thickness, shell, band, light_strip, bolt).

OPTIONAL "KNUCKLE" STYLE KEYS (RD-H3 v2 mechanics; defaults = v1 boxes, old params build the same):
  style.shell.ends        "box" (default) | "round": phalanx + thumb-meta shells get rounded YZ ends
                          (pill()), so a shell rotating about a hinge `gap` mm past its end does not sweep
                          into its neighbour. round_ratio (1.0 = half-circle ends), arc_segs (4 per quarter).
  style.band.shape        "box" (default) | "hub": joint housing = cylinder coaxial with the hinge (local X),
                          radius hub_ratio (0.75) * t/2, length w + pad, hub_segs (24). Coaxial = its overlap
                          with the rotating child never changes = it cannot jam the joint.
  style.light_strip.shape "box" (default) | "caps" (hub mode only; with "box" a hub gets no light):
                          red discs on both hub ends, radius cap_ratio (0.6) * hub radius, thickness
                          `length`, sticking out `protrude` (0.4) mm, cap_segs (16).
  thumb_chain       nodes thumb_meta/thumb_prox/thumb_dist. meta_y [start, end-offset], meta_taper
                    [f0,f1], taper [prox_base, ip, tip], tip_t, flex_scale (x rest_flex_deg).

OPTIONAL EXTRA JOINT AXES (RD-H3 v3 thumb opposition; no geometry change, rest pose unchanged):
  anatomy.thumb.dof [{joint, node, axis_palm [x,y,z] | axis [x,y,z]}, ...]: extra hinge DOF on an existing
                    rig node (e.g. thumb_meta), applied in list order BEFORE the node's own flex hinge
                    (local -X): node.local = rest @ R(q1,a1) @ R(q2,a2) @ ... @ R(flex,-X). axis_palm is given
                    in the design frame at rest and converted to the node's rest-local frame; axis = local.
                    Build.extra_dof() -> [(joint, node, local_axis)]. Used by lab/export_mjcf.py (extra
                    <joint>s) and build_cyberware.py (meta.json rig.dof, design + glTF local axes).

OPTIONAL TENDONS (RD-H3 v3.1, cables that drive the fingers; no "tendons" key = old build):
  params "tendons" {digits, extensor {arm [j1,j2,j3] (x t), insert, lead {default|<digit>: [x,y,z]},
                    guide {<digit>: [x,y,z]}}, flexors [{name, insert (segment 1..3), arm [..], at}],
                    eyelet {min, margin_deg}, back, drive {kp, kv, fmax}}
                    -> Build.tendon_routes(): ONE route list (sites + guide pulleys per cable) used by
                    part_tendons (glb cables) and lab/export_mjcf.py (MuJoCo spatial tendons + servos).
                    Build.digit(dg), joint1_frame(dg), joint_max(key) are helpers.
  tendons           visible extensor cables, one rigid piece per rig node + forward arc around the next
                    joint's guide pulley (fills the gap when the joint flexes). mats/radius [palm,seg1,seg2],
                    thumb_scale, radial, step, strands, pitch, groove_depth, arc_step, arc_extra, collar
                    {mat, mat_thumb, pad, len, segs}, ferrule {mat, r, len, segs}. Use with "collide": false.
  cable_bundle      target {"tendon": <digit>} = end exactly at that extensor's lead point.

OPTIONAL CLEAN-JOIN KEYS (RD-H3 v3.2; leave them out and the build is exactly v3):
  tendons.arc_split [s1,s2,s3]  share of each joint's pulley arc carried by the piece BEFORE the joint
                    (default 1 = all, v3). The rest is carried by the piece AFTER it, wrapping backward, so
                    at rest no long loose arc end forks off the cable: 0 = hidden in the metacarpal/chassis,
                    0.5 = two short halves under the cable. Also samples the straight runs evenly (no kinks).
                    Joint 3 must stay 1 (the distal node has no cable piece; use boss).
  tendons.crimp     {at, pad, len, segs, mat, mat_thumb}: the cable changes from mats/radius[1] to [2] inside
                    this sleeve at `at` (0..1) along segment 1, instead of bare at joint 2. Replaces collar.
  tendons.saddle    same keys as boss, on segment 2 just after joint 2: the cable passes through it and the
                    joint-2 arc (arc_split s2 = 1) is hidden inside at rest.
  tendons.palm_end  y (joint-1 frame) where the palm piece of a finger stops, hidden in the gland (needs s1 = 0).
  tendons.hidden_run {<digit>: [[x,y,z]..]}  drawn palm points after the lead (joint-1 frame) for a cable that runs
                    under the armour. Drawing only; the MuJoCo route keeps lead + guide.
  tendons.gland     {mat, y, pad, len, segs}: sleeve around the finger cables where they leave the
                    metacarpal front (y in the joint-1 frame).
  tendons.ferrule.digits [..]   only these digits get the bundle-end ferrule.
  tendons.boss      {mat, y [a,b], w, top [a,b], bottom, bevel, segs}: cable anchor on the back of the
                    distal shell; top = mm above the cable axis at y a / b. The cable runs straight into it.
  metacarpals.end_z (x t) centre height of the distal end above the MCP axis (default: level shell, `rise`).
  metacarpals.bolt_at (0.5) bolt position along the shell, 0 = base, 1 = knuckle end.
  metacarpals.hub_ratio   hub_ratio for the MCP hubs only (light caps keep their size).
  style.bolt.phalanx false = no bolt heads under the cable on the phalanges.  style.shell.round_fit (0.98)
                    = share of a short shell's length its two round ends may use (lower keeps a flat to bevel).
  tendons.flexor_wrist {anchor, tunnel, dx {<digit>: [anchor, tunnel]}, per digit tunnel override in `tunnels`}
                    (params "tendons" block, lab only): the hidden flexors start at the wrist connector and
                    pass the carpal tunnel before the palm (palm frame, mm).
  any part          "collide": false -> visual-only geoms in the MJCF (Build.cur_spec is set per part).

LOW-LEVEL BUILDERS (return a bmesh, design frame, pure):
  tbox(y0,y1,w0,w1,t0,t1,zc0,zc1,bev,segs)   rbox(sx,sy,sz,bev,segs)   ecyl(rx,rz,h,segs,bev,bsegs)
  pill(y0,y1,w0,w1,t0,t1,zc1,round_ratio,q,bev,segs)   ball(r,segs,rings)
  prism(poly,z0,z1)   sector(rx,rz,thick,a0,a1,y0,y1,n,bev,bsegs)   rope(points,r,radial,step,strands,pitch,depth)
  bevel(bm,off,segs,min_angle)   clip_poly(poly,n,c)   poly_offset_shrink(poly,d)   xf(ops)
PIPELINE: Build(params) -> build_parts(b) -> finalize(b) -> export_glb(b, path) -> glb_stats(path)
          render_check(b, out_dir, repo) (optional, Cycles CPU).
"""
import bpy
import bmesh
import json
import math
import os
import struct
from mathutils import Matrix, Vector


# ============================================================================ math helpers
def T(x, y, z):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    return Matrix.Diagonal((x, y, z, 1.0))


def xf(ops):
    """ops: [["T",x,y,z] | ["R",deg,"X|Y|Z"] | ["S",x,y,z], ...] -> Matrix (left-to-right product)."""
    m = None
    for op in ops or []:
        k = op[0]
        o = T(*op[1:4]) if k == "T" else R(op[1], op[2]) if k == "R" else S(*op[1:4])
        m = o if m is None else m @ o
    return m if m is not None else Matrix()


def mirror_ops(ops):
    """X-mirror of a transform op list (for X-symmetric parts)."""
    out = []
    for op in ops or []:
        if op[0] == "T":
            out.append(["T", -op[1], op[2], op[3]])
        elif op[0] == "R" and op[2] in ("Y", "Z"):
            out.append(["R", -op[1], op[2]])
        else:
            out.append(list(op))
    return out


# ============================================================================ low-level builders
def bevel(bm, off, segs, min_angle=None):
    """Bevel all edges (min_angle None) or only edges sharper than min_angle deg."""
    if min_angle is None:
        edges = list(bm.edges)
    else:
        a = math.radians(min_angle)
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > a]
    if edges and off > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=off, offset_type='OFFSET', segments=segs,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    return bm


def tbox(y0, y1, w0, w1, t0, t1, zc0=0.0, zc1=0.0, bev=0.0, segs=3):
    """Tapered box along +Y (base y0 -> tip y1), rounded by a bevel."""
    bm = bmesh.new()
    v = []
    for (y, w, t, zc) in ((y0, w0, t0, zc0), (y1, w1, t1, zc1)):
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(bm.verts.new((sx * w / 2, y, zc + sz * t / 2)))
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bev, segs)


def pill(y0, y1, w0, w1, t0, t1, zc1=0.0, round_ratio=1.0, q=4, bev=0.0, segs=3, min_angle=35,
         fit=0.98):
    """Tapered shell along +Y whose YZ profile has rounded ends ("knuckle" ends): corner radius
    round_ratio * t/2 at each end (1.0 = full half-circle), shrunk to fit if the shell is short.
    q = arc segments per quarter circle. The end at y1 can droop by zc1. X edges rounded by bev
    (only edges sharper than min_angle, so the round profile is not bevelled again)."""
    r0, r1 = round_ratio * t0 / 2, round_ratio * t1 / 2
    if r0 + r1 > (y1 - y0) * fit:
        k = (y1 - y0) * fit / (r0 + r1)
        r0, r1 = r0 * k, r1 * k
    prof = []

    def arc(cy, cz, r, a0):
        for i in range(q + 1):
            a = math.radians(a0 + 90.0 * i / q)
            p = (cy + r * math.cos(a), cz + r * math.sin(a))
            if not prof or abs(p[0] - prof[-1][0]) + abs(p[1] - prof[-1][1]) > 1e-6:
                prof.append(p)
    arc(y0 + r0, t0 / 2 - r0, r0, 90)            # start, dorsal corner
    arc(y0 + r0, -(t0 / 2 - r0), r0, 180)        # start, palmar corner
    arc(y1 - r1, zc1 - (t1 / 2 - r1), r1, 270)   # end, palmar corner
    arc(y1 - r1, zc1 + (t1 / 2 - r1), r1, 0)     # end, dorsal corner
    if abs(prof[0][0] - prof[-1][0]) + abs(prof[0][1] - prof[-1][1]) < 1e-6:
        prof.pop()
    bm = bmesh.new()
    hw = lambda y: (w0 + (w1 - w0) * (y - y0) / (y1 - y0)) / 2  # noqa: E731
    lv = [bm.verts.new((-hw(y), y, z)) for y, z in prof]
    rv = [bm.verts.new((hw(y), y, z)) for y, z in prof]
    bm.faces.new(lv)
    bm.faces.new(list(reversed(rv)))
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lv[i], rv[i], rv[j], lv[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bev, segs, min_angle=min_angle)


def ball(r, segs=24, rings=12):
    """UV sphere centred at the origin."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    return bm


def rbox(sx, sy, sz, bev=0.0, segs=3):
    """Centred rounded box."""
    return tbox(-sy / 2, sy / 2, sx, sx, sz, sz, 0, 0, bev, segs)


def ecyl(rx, rz, h, segs=32, bev=0.0, bsegs=2):
    """Elliptic cylinder along Y centred at origin; only the cap rims are bevelled."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=1.0, radius2=1.0, depth=h)
    bmesh.ops.transform(bm, matrix=R(90, 'X') @ S(rx, rz, 1.0), verts=bm.verts)
    return bevel(bm, bev, bsegs, min_angle=50)


def prism(poly, z0, z1):
    """Extrude a CCW XY polygon between z0 and z1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in poly]
    hi = [bm.verts.new((x, y, z1)) for x, y in poly]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def sector(rx, rz, thick, a0, a1, y0, y1, n=8, bev=0.8, bsegs=2):
    """Curved armour panel: slice of an elliptic shell (angles deg around the Y axis)."""
    bm = bmesh.new()
    secs = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s_ = math.cos(a), math.sin(a)
        o = (rx * c, rz * s_)
        inn = ((rx - thick) * c, (rz - thick) * s_)
        secs.append([bm.verts.new((o[0], y0, o[1])), bm.verts.new((o[0], y1, o[1])),
                     bm.verts.new((inn[0], y1, inn[1])), bm.verts.new((inn[0], y0, inn[1]))])
    for a, b in zip(secs, secs[1:]):
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(list(reversed(secs[0])))
    bm.faces.new(secs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bevel(bm, bev, bsegs, min_angle=40)


def catmull(points, n_per=16):
    pts = [Vector(p) for p in points]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n_per):
            t = k / n_per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-2])
    return out


def rope(points, r, radial, step, strands, pitch, depth):
    """Braided rope: tube swept along a Catmull-Rom path with helical strand grooves."""
    dense = catmull(points)
    L = [0.0]
    for a, b in zip(dense, dense[1:]):
        L.append(L[-1] + (b - a).length)
    n = max(2, int(L[-1] / step) + 1)
    samples, j = [], 0
    for i in range(n):
        s = L[-1] * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        f = (s - L[j]) / max(1e-9, L[j + 1] - L[j])
        samples.append((s, dense[j].lerp(dense[j + 1], f)))
    bm = bmesh.new()
    rings = []
    nrm = None
    for i, (s, p) in enumerate(samples):
        a = samples[max(0, i - 1)][1]
        b = samples[min(n - 1, i + 1)][1]
        t = (b - a).normalized()
        if nrm is None:
            nrm = t.cross(Vector((1, 0, 0)))
            if nrm.length < 1e-3:
                nrm = t.cross(Vector((0, 0, 1)))
        nrm = (nrm - t * nrm.dot(t)).normalized()   # parallel transport
        bin_ = t.cross(nrm)
        ring = []
        for k in range(radial):
            th = 2 * math.pi * k / radial
            g = 0.5 - 0.5 * math.cos(strands * (th - 2 * math.pi * s / pitch))
            rr = r * (1.0 - depth * g * g)
            ring.append(bm.verts.new(p + (nrm * math.cos(th) + bin_ * math.sin(th)) * rr))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(radial):
            k2 = (k + 1) % radial
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def clip_poly(poly, n, c):
    """Keep the part of a convex polygon where dot(p, n) <= c."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        da = a[0] * n[0] + a[1] * n[1] - c
        db = b[0] * n[0] + b[1] * n[1] - c
        if da <= 0:
            out.append(a)
        if (da < 0) != (db < 0) and abs(da - db) > 1e-12:
            f = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def poly_offset_shrink(poly, d):
    """Shrink a convex CCW polygon by d (clip each edge inward)."""
    out = poly
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i + 1) % k]
        ex, ey = b[0] - a[0], b[1] - a[1]
        l = math.hypot(ex, ey)
        nx, ny = ey / l, -ex / l
        out = clip_poly(out, (nx, ny), nx * a[0] + ny * a[1] - d)
    return out


# ============================================================================ build context
class Node:
    def __init__(self, name, parent, local):
        self.name, self.parent, self.local = name, parent, local
        self.bm = bmesh.new()


class Build:
    """Holds params, materials (in params order), rig nodes and helpers. Creates node "palm"."""

    def __init__(self, P):
        self.P = P
        self.A = P["anatomy"]
        self.ST = P["style"]
        self.mats, self.mat_order = {}, []
        for name, d in P["materials"].items():
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            col = tuple(d["color"])
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Metallic"].default_value = d["metallic"]
            bsdf.inputs["Roughness"].default_value = d["roughness"]
            if d.get("emission"):
                bsdf.inputs["Emission Color"].default_value = tuple(d["emission"])
                bsdf.inputs["Emission Strength"].default_value = d["emission_strength"]
            m.diffuse_color = col
            self.mats[name] = m
            self.mat_order.append(name)
        self.midx = {n: i for i, n in enumerate(self.mat_order)}
        self.nodes, self.by_name = [], {}
        self.node("palm", None, Matrix())

    def node(self, name, parent, local):
        nd = Node(name, self.by_name[parent] if isinstance(parent, str) else parent, local)
        self.nodes.append(nd)
        self.by_name[name] = nd
        return nd

    def world(self, nd):
        return (self.world(nd.parent) if nd.parent else Matrix()) @ nd.local

    def extra_dof(self):
        """Optional anatomy.thumb.dof -> [(joint, node, unit axis in the node's rest-local frame)]."""
        out = []
        for d in self.A.get("thumb", {}).get("dof", []):
            nd = self.by_name[d["node"]]
            if "axis" in d:
                a = Vector(d["axis"])
            else:
                a = self.world(nd).to_3x3().inverted() @ Vector(d["axis_palm"])
            out.append((d["joint"], d["node"], a.normalized()))
        return out

    def digit(self, dg):
        """Digit chain -> (node names [parent, seg1, seg2, seg3], thickness t, phalanx lengths L, joint keys).
        Joint j (1..3) sits at the origin of node j; its rest frame in node j-1 = by_name[node j].local."""
        if dg == "thumb":
            th = self.A["thumb"]
            return (["palm", "thumb_meta", "thumb_prox", "thumb_dist"], th["t"], th["L"],
                    ["thumb_cmc", "thumb_mcp", "thumb_ip"])
        f = self.A["fingers"][dg]
        return (["palm", f"{dg}_prox", f"{dg}_mid", f"{dg}_dist"], f["t"], f["L"], ["mcp", "pip", "dip"])

    def joint1_frame(self, dg):
        """Rest frame of a digit's first joint (MCP / thumb CMC) in the palm frame (= its first node's local,
        available before the chains are built)."""
        if dg == "thumb":
            th = self.A["thumb"]
            return self.frame("thumb_cmc") @ R(-th["palmar_tilt"], 'X') @ R(th["roll"], 'Y')
        return self.finger_frame(self.A["fingers"][dg])

    JOINT_MAX_DEFAULT = {"mcp": 90, "pip": 100, "dip": 80, "thumb_cmc": 50, "thumb_mcp": 55, "thumb_ip": 80}

    def joint_max(self, key):
        """Max flexion (deg) of a joint key (mcp/pip/dip/thumb_*): params lab.joint_range_deg or the default."""
        return self.P.get("lab", {}).get("joint_range_deg", {}).get(key, [0, self.JOINT_MAX_DEFAULT[key]])[1]

    def tendon_routes(self):
        """Optional params "tendons" (RD-H3 v3.1) -> one route list shared by the glb cables (part_tendons)
        and the MuJoCo spatial tendons (lab/export_mjcf.py). Each route = {name, digit, kind ("ext" | "flex"),
        crosses [joint keys], path [("site", node, Vector mm in node frame) | ("wrap", node, radius mm, side)]}.
        "wrap" = guide pulley: cylinder coaxial with the hinge at the origin of `node`, the tendon passes
        on side +1 (dorsal, +Z) or -1 (palmar). Extensor: wraps every joint (constant lever = radius).
        Flexors (inner side of the bend, no pulley can hold them there): eyelet sites before/after each joint
        at depth -arm and distance dy = max(eyelet.min, arm * tan((max flex + eyelet.margin_deg) / 2)) along
        the bone, so the two eyelets never meet or pass each other over the joint range (lever starts at
        arm and grows with flexion, always on the palmar side)."""
        TD = self.P.get("tendons")
        if not TD:
            return []
        out = []
        for dg in TD["digits"]:
            nodes, t, L, keys = self.digit(dg)
            loc = lambda j: self.by_name[nodes[j]].local  # noqa: E731  rest frame of joint j in node j-1
            E = TD["extensor"]
            e = [a * t for a in E["arm"]]
            lead = Vector(E["lead"].get(dg, E["lead"]["default"]))
            path = [("site", nodes[0], loc(1) @ lead)]
            gd = E.get("guide", {}).get(dg)  # optional palm guide between lead and joint 1 (joint-1 frame)
            if gd:
                path.append(("site", nodes[0], loc(1) @ Vector(gd)))
            for j in (1, 2, 3):
                path.append(("wrap", nodes[j], e[j - 1], 1))
                if j < 3:  # mid-phalanx guide, on the straight line between the two joint tops
                    top_next = loc(j + 1) @ Vector((0, 0, e[j]))
                    path.append(("site", nodes[j], (Vector((0, 0, e[j - 1])) + top_next) / 2))
            path.append(("site", nodes[3], Vector((0, E["insert"] * L[2], e[2]))))
            out.append({"name": f"{dg}_ext", "digit": dg, "kind": "ext", "crosses": keys, "path": path,
                        "arms": e})
            ey = TD["eyelet"]
            for fx in TD["flexors"]:
                n = fx["insert"]
                arms = [a * t for a in fx["arm"]]
                dys = [max(ey["min"], arms[j] * math.tan(math.radians(self.joint_max(keys[j]) + ey["margin_deg"]) / 2))
                       for j in range(n)]
                path = [("site", nodes[0], loc(1) @ Vector((0, -max(TD["back"], dys[0] + 3), -arms[0])))]
                fw = TD.get("flexor_wrist")
                if fw:  # gather at the wrist connector, through the carpal tunnel
                    dx = fw.get("dx", {}).get(dg, [0, 0])
                    tun = fw.get("tunnels", {}).get(dg, fw["tunnel"])
                    path = [("site", nodes[0], Vector(fw["anchor"]) + Vector((dx[0], 0, 0))),
                            ("site", nodes[0], Vector(tun) + Vector((dx[1], 0, 0)))] + path
                for j in range(1, n + 1):
                    path.append(("site", nodes[j - 1], loc(j) @ Vector((0, -dys[j - 1], -arms[j - 1]))))
                    path.append(("site", nodes[j], Vector((0, dys[j - 1], -arms[j - 1]))))
                path.append(("site", nodes[n], Vector((0, max(fx["at"] * L[n - 1], dys[n - 1] + 2), -arms[n - 1]))))
                out.append({"name": f"{dg}_{fx['name']}", "digit": dg, "kind": "flex", "crosses": keys[:n],
                            "path": path, "arms": arms})
        return out

    def add(self, nd, mat, bm, mtx=None):
        """Append a finished bmesh part to rig node nd (Node or name) with material mat."""
        nd = self.by_name[nd] if isinstance(nd, str) else nd
        if mtx is not None:
            bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.material_index = self.midx[mat]
        me = bpy.data.meshes.new("_tmp")
        bm.to_mesh(me)
        bm.free()
        nd.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def finger_frame(self, f):
        return T(*f["mcp"]) @ R(-f["splay"], 'Z')

    def frame(self, name):
        if not name or name == "palm":
            return Matrix()
        if name.startswith("mcp:"):
            return self.finger_frame(self.A["fingers"][name[4:]])
        if name == "thumb_cmc":
            th = self.A["thumb"]
            return T(*th["cmc"]) @ R(-th["splay"], 'Z')
        raise ValueError("unknown frame " + name)

    def bolt(self, nd, x, y, z, r=None, mtx=None):
        """Bolt head (short cylinder, axis +Z of mtx) at (x,y,z) in frame mtx."""
        bs = self.ST["bolt"]
        bm = ecyl(r if r is not None else bs["r"], r if r is not None else bs["r"],
                  bs["h"], segs=bs["segs"], bev=bs["bevel"], bsegs=1)
        m = T(x, y, z) @ R(-90, 'X')
        self.add(nd, bs["mat"], bm, (mtx @ m) if mtx is not None else m)

    def joint_band(self, nd, y, w, t, mtx=None, hub_ratio=None):
        """Joint housing band (+ light strip) of inner size w x t at local y (MCP/PIP/DIP/IP)."""
        bb, ls = self.ST["band"], self.ST["light_strip"]
        base = mtx if mtx is not None else Matrix()
        if bb.get("shape", "box") == "hub":
            # cylinder coaxial with the joint hinge (local X): rotating the child never changes how
            # the hub overlaps it, so the hub cannot jam the joint
            R_ = (hub_ratio or bb.get("hub_ratio", 0.75)) * t / 2
            hw = w + bb["pad"]
            self.add(nd, bb["mat"], ecyl(R_, R_, hw, bb.get("hub_segs", 24), bb["bevel"], bb["segments"]),
                     base @ T(0, y, 0) @ R(90, 'Z'))
            if ls.get("shape", "box") == "caps":
                rc = ls.get("cap_ratio", 0.6) * bb.get("hub_ratio", 0.75) * t / 2
                for sx in (-1, 1):
                    self.add(nd, ls["mat"], ecyl(rc, rc, ls["length"], ls.get("cap_segs", 16), ls["bevel"],
                                                 ls["segments"]),
                             base @ T(sx * (hw / 2 + ls.get("protrude", 0.4) - ls["length"] / 2), y, 0)
                             @ R(90, 'Z'))
            return
        w, t = w + bb["pad"], t + bb["pad"]
        self.add(nd, bb["mat"], rbox(w, bb["length"], t, bb["bevel"], bb["segments"]), base @ T(0, y, 0))
        self.add(nd, ls["mat"], rbox(w + ls["pad"], ls["length"], t + ls["pad"], ls["bevel"], ls["segments"]),
                 base @ T(0, y + ls["offset"], 0))

    def phalanx_shell(self, nd, L, w0, w1, t0, t1, tip=False):
        """Rounded tapered shell of a phalanx of length L (gap at joints; tip shells droop)."""
        sh = self.ST["shell"]
        if sh.get("ends", "box") == "round":
            g, rr, q = sh["gap"], sh.get("round_ratio", 1.0), sh.get("arc_segs", 4)
            if tip:
                b = sh["bevel_ratio"] * sh["tip_bevel_scale"] * min(w1, t1)
                bm = pill(g, L + sh["tip_overhang"], w0, w1, t0, t1, -t0 * sh["tip_droop"], rr, q, b,
                          sh["segments"])
            else:
                b = sh["bevel_ratio"] * min(w1, t1)
                bm = pill(g, L - g, w0, w1, t0, t1, 0, rr, q, b, sh["segments"], fit=sh.get("round_fit", 0.98))
            self.add(nd, sh["mat"], bm)
            return
        if tip:
            b = sh["bevel_ratio"] * sh["tip_bevel_scale"] * min(w1, t1)
            bm = tbox(sh["gap"], L + sh["tip_overhang"], w0, w1, t0, t1, 0, -t0 * sh["tip_droop"], b,
                      sh["segments"])
        else:
            b = sh["bevel_ratio"] * min(w1, t1)
            bm = tbox(sh["gap"], L - sh["gap"], w0, w1, t0, t1, 0, 0, b, sh["segments"])
        self.add(nd, sh["mat"], bm)


# ============================================================================ part functions
def _place(b, spec, ops):
    return b.frame(spec.get("frame")) @ xf(ops)


def _emit(b, spec, make):
    """Call make(matrix, ops) for the mirrored copy (if mirror_x) then the original; adds bolts."""
    variants = ([mirror_ops(spec.get("xf"))] if spec.get("mirror_x") else []) + [spec.get("xf")]
    for ops in variants:
        m = _place(b, spec, ops)
        make(m)
        for p in spec.get("bolts", []):
            b.bolt(spec.get("node", "palm"), p[0], p[1], p[2], spec.get("bolt_r"), m)


def part_box(b, s):
    _emit(b, s, lambda m: b.add(s.get("node", "palm"), s["mat"],
                                rbox(*s["size"], s.get("bevel", 0.0), s.get("segs", 3)), m))


def part_tapered_box(b, s):
    _emit(b, s, lambda m: b.add(s.get("node", "palm"), s["mat"],
                                tbox(s["y"][0], s["y"][1], s["w"][0], s["w"][1], s["t"][0], s["t"][1],
                                     s.get("zc", [0, 0])[0], s.get("zc", [0, 0])[1],
                                     s.get("bevel", 0.0), s.get("segs", 3)), m))


def part_elliptic_cylinder(b, s):
    y0, y1 = s["y"]
    _emit(b, s, lambda m: b.add(s.get("node", "palm"), s["mat"],
                                ecyl(s["rx"], s["rz"], y1 - y0, s.get("segs", 32), s.get("bevel", 0.0),
                                     s.get("bevel_segs", 2)), m @ T(0, (y0 + y1) / 2, 0)))


def part_sphere(b, s):
    _emit(b, s, lambda m: b.add(s.get("node", "palm"), s["mat"], ball(s["r"], s.get("segs", 24), s.get("rings", 12)),
                                m))


def part_palm_chassis(b, s):
    poly = [tuple(v) for v in s.get("outline", b.A["palm_outline"])]
    b.add(s.get("node", "palm"), s["mat"],
          bevel(prism(poly, s["z"][0], s["z"][1]), s["bevel"], s.get("segs", 3), min_angle=s.get("min_angle")),
          _place(b, s, s.get("xf")))


def part_wrist_connector(b, s):
    nd = s.get("node", "palm")
    RX, RZ, Y0 = s["rx"], s["rz"], s["y0"]
    base = _place(b, s, s.get("xf"))
    for ly in s["layers"]:
        b.add(nd, ly["mat"], ecyl(RX - ly["inset"][0], RZ - ly["inset"][1], ly["h"], ly["segs"], ly["bevel"],
                                  ly["bsegs"]), base @ T(0, Y0 + ly["y"], 0))
    pn = s["pins"]
    for i in range(pn["count"]):
        x = (i - (pn["count"] - 1) / 2) * pn["spacing"]
        b.add(nd, pn["mat"], ecyl(pn["r"], pn["r"], pn["len"], pn["segs"], pn["bevel"], pn["bsegs"]),
              base @ T(x, Y0 + pn["y"] - pn["len"] / 2 + pn["overlap"], 0))
    sc = s["sectors"]
    wd = sc["window"]
    for k in range(sc["count"]):
        c = sc["start"] + k * sc["step"]
        b.add(nd, sc["mats"][k % len(sc["mats"])],
              sector(RX - sc["inset"], RZ - sc["inset"], sc["thick"], c - sc["half_angle"], c + sc["half_angle"],
                     Y0 + sc["y"][0], Y0 + sc["y"][1], sc.get("n", 8), sc["bevel"], sc["bsegs"]), base)
        ph = math.radians(c)
        b.add(nd, wd["mat"], rbox(*wd["size"], wd["bevel"], wd["segs"]),
              base @ T((RX - wd["inset"]) * math.cos(ph), Y0 + wd["y"], (RZ - wd["inset"]) * math.sin(ph))
              @ R(math.degrees(math.atan2(math.cos(ph) / RX, math.sin(ph) / RZ)), 'Y'))


def part_cable_bundle(b, s):
    targets = []
    for tg in s["targets"]:
        if "point" in tg:
            targets.append(Vector(tg["point"]))
        elif "tendon" in tg:  # end exactly at the extensor's palm lead point (params "tendons")
            E = b.P["tendons"]["extensor"]
            targets.append(b.joint1_frame(tg["tendon"]) @ Vector(E["lead"].get(tg["tendon"], E["lead"]["default"])))
        else:
            f = b.A["fingers"][tg["finger"]]
            targets.append(b.finger_frame(f) @ Vector((tg["local"][0], tg["local"][1], tg["z"] - f["mcp"][2])))
    pth = s["path"]
    n = len(targets)
    for i, tgt in enumerate(targets):
        xw = (i - (n - 1) / 2) * s["spacing"]
        pts = [(xw + (tgt.x - xw) * bl if bl else xw, y, z) for y, z, bl in zip(pth["y"], pth["z"], pth["blend"])]
        pts.append(tuple(tgt))
        b.add(s.get("node", "palm"), s["mat"], rope(pts, s["radius"], s["radial_segments"], s["step"],
                                                    s["strands"], s["pitch"], s["groove_depth"]))


def part_dorsal_plate(b, s):
    nd = s.get("node", "palm")
    sc = s["scale"]
    poly = [(x * sc, y * sc) for x, y in s["polygon"]]
    cx, cy = s["center"]
    z0, z1 = s["z"]
    base = _place(b, s, s.get("xf"))
    sk = s["skirt"]
    skirt = [(x * sk["scale"][0], y * sk["scale"][1]) for x, y in poly]
    b.add(nd, sk["mat"], bevel(prism(skirt, z0, z1 - sk["top_drop"]), sk["bevel"], sk["segs"]), base @ T(cx, cy, 0))
    bm = bevel(prism(poly, z0, z1), s["bevel"], s["segs"])
    top = max(bm.faces, key=lambda f: (f.normal.z > 0.99) * f.calc_area())
    bmesh.ops.inset_region(bm, faces=[top], thickness=s["inset"], depth=-s["recess"], use_even_offset=True)
    b.add(nd, s["mat"], bm, base @ T(cx, cy, 0))
    for bx, by in s.get("plate_bolts", []):
        b.bolt(nd, cx + bx, cy + by, z1 - s["bolt_drop"], s["bolt_r"], base)
    tx = s.get("text")
    if tx:
        cu = bpy.data.curves.new("plate_text", 'FONT')
        cu.body = tx["body"]
        cu.align_x, cu.align_y = 'CENTER', 'CENTER'
        cu.size = tx["size"]
        cu.space_line = tx["space_line"]
        cu.resolution_u = tx["resolution"]
        cu.extrude = tx["extrude"]
        tob = bpy.data.objects.new("plate_text", cu)
        bpy.context.scene.collection.objects.link(tob)
        bpy.context.view_layer.update()
        tme = bpy.data.meshes.new_from_object(tob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        tbm = bmesh.new()
        tbm.from_mesh(tme)
        bpy.data.objects.remove(tob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(tme)
        o = tx["offset"]
        b.add(nd, tx["mat"], tbm, base @ T(cx + o[0], cy + o[1], z1 - s["recess"] + o[2]))


def part_metacarpals(b, s):
    nd = s.get("node", "palm")
    for key in s["fingers"]:
        f = b.A["fingers"][key]
        fr = b.finger_frame(f)
        dz = s["top_z"] - f["mcp"][2]
        y0 = -(f["mcp"][1] - s["base_y"])
        z1 = s["end_z"] * f["t"] if "end_z" in s else dz + s["rise"]
        b.add(nd, s["mat"], tbox(y0, s["end_y"], f["w"] * s["w"][0], f["w"] * s["w"][1], s["t"][0], s["t"][1],
                                 dz, z1, s["bevel"], s["segs"]), fr)
        at = s.get("bolt_at", 0.5)
        b.bolt(nd, 0, (y0 + s["end_y"]) / 2 if at == 0.5 else y0 + (s["end_y"] - y0) * at,
               (dz + (z1 - dz) * at if "end_z" in s else dz) + s["bolt_dz"], s["bolt_r"], fr)
        if s.get("mcp_band", True):
            b.joint_band(nd, 0, f["w"], f["t"], fr, s.get("hub_ratio"))


def part_palm_plates(b, s):
    outline = poly_offset_shrink([tuple(v) for v in s.get("outline", b.A["palm_outline"])], s["outline_inset"])
    seeds = s["seeds"]
    for i, a in enumerate(seeds):
        cell = outline
        for j, c in enumerate(seeds):
            if i == j:
                continue
            n = (c[0] - a[0], c[1] - a[1])
            ln = math.hypot(*n)
            m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            cell = clip_poly(cell, n, n[0] * m[0] + n[1] * m[1] - s["gap"] / 2 * ln)
        cell = poly_offset_shrink(cell, s["cell_inset"])
        b.add(s.get("node", "palm"), s["mat"],
              bevel(prism(cell, s["z"][0], s["z"][1]), s["bevel"], s["segs"], min_angle=s.get("min_angle")))


def part_finger_chains(b, s):
    TP = b.ST["taper"]
    fl = b.A["rest_flex_deg"]
    tt = b.ST["tip_thickness"]
    for key in s["fingers"]:
        f = b.A["fingers"][key]
        L1, L2, L3 = f["L"]
        w, t = f["w"], f["t"]
        prox = b.node(f"{key}_prox", "palm", b.finger_frame(f))
        mid = b.node(f"{key}_mid", prox, T(0, L1, 0) @ R(-fl, 'X'))
        dist = b.node(f"{key}_dist", mid, T(0, L2, 0) @ R(-fl, 'X'))
        b.phalanx_shell(prox, L1, w * TP[0], w * TP[1], t * TP[0], t * TP[1])
        b.joint_band(prox, L1, w * TP[1], t * TP[1])
        if b.ST["bolt"].get("phalanx", True):
            b.bolt(prox, 0, L1 * 0.5, t * (TP[0] + TP[1]) / 4 - b.ST["bolt"]["inset"])
        b.phalanx_shell(mid, L2, w * TP[1], w * TP[2], t * TP[1], t * TP[2])
        b.joint_band(mid, L2, w * TP[2], t * TP[2])
        if b.ST["bolt"].get("phalanx", True):
            b.bolt(mid, 0, L2 * 0.5, t * (TP[1] + TP[2]) / 4 - b.ST["bolt"]["inset"])
        b.phalanx_shell(dist, L3, w * TP[2], w * TP[3], t * TP[2], t * TP[3] * tt, tip=True)


def part_thumb_chain(b, s):
    th = b.A["thumb"]
    fl = b.A["rest_flex_deg"] * s["flex_scale"]
    L1, L2, L3 = th["L"]
    w, t = th["w"], th["t"]
    mt, tp = s["meta_taper"], s["taper"]
    sh = b.ST["shell"]
    tmeta = b.node("thumb_meta", "palm", b.frame("thumb_cmc") @ R(-th["palmar_tilt"], 'X') @ R(th["roll"], 'Y'))
    tprox = b.node("thumb_prox", tmeta, T(0, L1, 0) @ R(-fl, 'X'))
    tdist = b.node("thumb_dist", tprox, T(0, L2, 0) @ R(-fl, 'X'))
    if sh.get("ends", "box") == "round":
        b.add(tmeta, sh["mat"], pill(s["meta_y"][0], L1 + s["meta_y"][1], w * mt[0], w * mt[1], t * mt[0],
                                     t * mt[1], 0, sh.get("round_ratio", 1.0), sh.get("arc_segs", 4),
                                     sh["bevel_ratio"] * min(w * mt[1], t * mt[1]), sh["segments"]))
    else:
        b.add(tmeta, sh["mat"], tbox(s["meta_y"][0], L1 + s["meta_y"][1], w * mt[0], w * mt[1], t * mt[0],
                                     t * mt[1], 0, 0, sh["bevel_ratio"] * min(w * mt[1], t * mt[1]), sh["segments"]))
    b.joint_band(tprox, 0, w * mt[1], t * mt[1])
    b.phalanx_shell(tprox, L2, w * tp[0], w * tp[1], t * tp[0], t * tp[1])
    b.joint_band(tprox, L2, w * tp[1], t * tp[1])
    if b.ST["bolt"].get("phalanx", True):
        b.bolt(tprox, 0, L2 * 0.5, t * (tp[0] + tp[1]) / 4 - b.ST["bolt"]["inset"])
    b.phalanx_shell(tdist, L3, w * tp[1], w * tp[2], t * tp[1], t * s["tip_t"], tip=True)


def part_tendons(b, s):
    """Visible extensor cables that follow the rig (params "tendons", one source with the MJCF tendons).
    Per digit: the cable is cut into one rigid piece per rig node. A piece runs along its own segment and
    then wraps FORWARD around the next joint's guide pulley by that joint's max flex (arc radius = the
    tendon lever arm). At rest the arc hides under the next piece / inside the next shell; when the
    joint flexes by q, the first q degrees of arc fill the gap exactly (cable seen wrapping the pulley).
    Pieces: palm (lead from the bundle end to joint 1 + arc 1), seg1 (+ arc 2), seg2 (+ arc 3).
    Keys: mats [palm, seg1, seg2], radius [palm, seg1, seg2] (mm), thumb_scale (x radius on the thumb),
    radial, step, strands, pitch, groove_depth (rope look), arc_step (deg), arc_extra (deg past max flex),
    collar {mat, mat_thumb?, pad, len, segs} (guide collar at mid seg1), ferrule {mat, r, len, segs}
    (collar over the bundle end at the lead point). Set "collide": false: cables are visual in the lab
    (the MJCF tendons do the work)."""
    TD = b.P["tendons"]
    E = TD["extensor"]
    for dg in TD["digits"]:
        b.cur_digit = dg  # read by tools/check_cables.py
        nodes, t, L, keys = b.digit(dg)
        e = [a * t for a in E["arm"]]
        k = s.get("thumb_scale", 1.0) if dg == "thumb" else 1.0
        loc = lambda j: b.by_name[nodes[j]].local  # noqa: E731

        def arc(j):
            hi = b.joint_max(keys[j - 1]) + s.get("arc_extra", 5)
            n = max(2, int(math.ceil(hi / s.get("arc_step", 8))))
            return [loc(j) @ R(-hi * i / n, 'X') @ Vector((0, 0, e[j - 1])) for i in range(1, n + 1)]

        split = s.get("arc_split")
        cr = s.get("crimp")

        def fwd(j):  # arc carried by the piece before joint j
            if not split or split[j - 1] >= 1:
                return arc(j)
            hi = split[j - 1] * b.joint_max(keys[j - 1]) + s.get("arc_extra", 5)
            n = max(1, int(math.ceil(hi / s.get("arc_step", 8))))
            return [loc(j) @ R(-hi * i / n, 'X') @ Vector((0, 0, e[j - 1])) for i in range(1, n + 1)]

        def back(j):  # arc carried by the piece after joint j, wrapping backward (first point = its end)
            if split[j - 1] >= 1:
                return []
            hi = (1 - split[j - 1]) * b.joint_max(keys[j - 1]) + s.get("arc_extra", 5)
            n = max(1, int(math.ceil(hi / s.get("arc_step", 8))))
            return [R(hi * i / n, 'X') @ Vector((0, 0, e[j - 1])) for i in range(n, 0, -1)]

        def run(p, q):  # evenly sampled straight run, about the arc spacing (Catmull-Rom stays kink-free)
            n = max(2, int(round((q - p).length / (e[1] * math.radians(s.get("arc_step", 8))))))
            return [p.lerp(q, i / n) for i in range(n + 1)]

        lead = loc(1) @ Vector(E["lead"].get(dg, E["lead"]["default"]))
        top1 = loc(1) @ Vector((0, 0, e[0]))
        gd = E.get("guide", {}).get(dg)
        mid = [loc(1) @ Vector(gd)] if gd else [lead.lerp(top1, 0.5)]
        if not split:
            pieces = [(nodes[0], [lead] + mid + [top1] + arc(1), 0)]
            for j in (1, 2):
                p0 = Vector((0, 0, e[j - 1]))
                p1 = loc(j + 1) @ Vector((0, 0, e[j]))
                pieces.append((nodes[j], [p0, p0.lerp(p1, 0.5), p1] + arc(j + 1), j))
        else:
            hr = s.get("hidden_run", {}).get(dg)
            if hr:  # palm cable that dives under the armour instead of following the guide point
                pts = [lead] + [loc(1) @ Vector(p) for p in hr]
            elif "palm_end" in s and split[0] == 0:  # stop inside the gland: the piece after joint 1 takes over
                inv = loc(1).inverted()
                f = (s["palm_end"] - (inv @ lead).y) / ((inv @ top1).y - (inv @ lead).y)
                pts = run(lead, lead.lerp(top1, f))
            else:
                pts = ([lead] + run(mid[0], top1) if gd else run(lead, top1)) + fwd(1)
            pieces = [(nodes[0], pts, 0)]
            for j in (1, 2):
                p0 = Vector((0, 0, e[j - 1]))
                p1 = loc(j + 1) @ Vector((0, 0, e[j]))
                if j == 1 and cr:  # colour / gauge change inside the crimp sleeve
                    pc = p0.lerp(p1, cr["at"])
                    pieces.append((nodes[j], back(j) + run(p0, pc), 1))
                    pieces.append((nodes[j], run(pc, p1) + fwd(j + 1), 2))
                else:
                    pieces.append((nodes[j], back(j) + run(p0, p1) + fwd(j + 1), j))
        for nd, pts, i in pieces:
            b.add(nd, s["mats"][i], rope(pts, s["radius"][i] * k, s["radial"], s["step"], s["strands"],
                                         s["pitch"], s["groove_depth"]))
        fe = s.get("ferrule")
        if fe and dg in fe.get("digits", TD["digits"]):
            d = (mid[0] - lead).normalized()
            b.add(nodes[0], fe["mat"], ecyl(fe["r"] * k, fe["r"] * k, fe["len"], fe["segs"], 0.3, 1),
                  T(*lead) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4())
        gl = s.get("gland")
        if gl and dg != "thumb":
            d = (top1 - lead).normalized()
            p = lead + d * ((gl["y"] - (loc(1).inverted() @ lead).y) / (loc(1).to_3x3().inverted() @ d).y)
            r = s["radius"][0] * k + gl["pad"]
            b.add(nodes[0], gl["mat"], ecyl(r, r, gl["len"], gl["segs"], 0.5, 2),
                  T(*p) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4())
        for j, bo in ((3, s.get("boss")), (2, s.get("saddle"))):
            if not bo:
                continue
            top = [e[j - 1] + z * k for z in bo["top"]]
            bot = bo["bottom"] * t
            b.add(nodes[j], bo["mat"], tbox(bo["y"][0], bo["y"][1] * k, bo["w"] * k, bo["w"] * k, top[0] - bot,
                                            top[1] - bot, (top[0] + bot) / 2, (top[1] + bot) / 2, bo["bevel"],
                                            bo["segs"]))
        co = cr or s.get("collar")
        if co:
            p0, p1 = Vector((0, 0, e[0])), loc(2) @ Vector((0, 0, e[1]))
            d = (p1 - p0).normalized()
            r = s["radius"][1] * k + co["pad"]
            mat = co.get("mat_thumb", co["mat"]) if dg == "thumb" else co["mat"]
            b.add(nodes[1], mat, ecyl(r, r, co["len"], co["segs"], 0.3, 1),
                  T(*p0.lerp(p1, co.get("at", 0.5))) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4())


def build_parts(b):
    """Run every entry of params "parts" in order (dispatch on "type")."""
    g = globals()
    for spec in b.P["parts"]:
        fn = g.get("part_" + spec["type"])
        if fn is None:
            raise ValueError("unknown part type: " + spec["type"])
        b.cur_spec = spec  # read by lab/export_mjcf.py ("collide": false -> visual-only geoms)
        fn(b, spec)


# ============================================================================ objects / export
def finalize(b):
    """Triangulate node meshes, create objects + hierarchy, rotate/scale to the glTF frame, centre,
    smooth + WeightedNormal. Sets b.obj, b.M, b.center, b.lo_mm/hi_mm, b.lo/hi, b.scale."""
    ex = b.P["export"]
    b.obj = {}
    for nd in b.nodes:
        used = sorted({f.material_index for f in nd.bm.faces})
        remap = {g: i for i, g in enumerate(used)}
        for f in nd.bm.faces:
            f.material_index = remap[f.material_index]
        bmesh.ops.triangulate(nd.bm, faces=nd.bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
        me = bpy.data.meshes.new(nd.name)
        nd.bm.to_mesh(me)
        nd.bm.free()
        for g in used:
            me.materials.append(b.mats[b.mat_order[g]])
        ob = bpy.data.objects.new(nd.name, me)
        bpy.context.scene.collection.objects.link(ob)
        b.obj[nd.name] = ob
    for nd in b.nodes:
        ob = b.obj[nd.name]
        if nd.parent:
            ob.parent = b.obj[nd.parent.name]
            ob.matrix_parent_inverse = Matrix()
        ob.matrix_basis = nd.local
    bpy.context.view_layer.update()
    b.lo_mm, b.hi_mm = world_bbox(b)
    size = b.hi_mm - b.lo_mm
    b.scale = ex["fit_longest"] / max(size)
    b.M = S(b.scale, b.scale, b.scale) @ R(ex["rotate_z_deg"], 'Z')
    Minv = b.M.inverted()
    for nd in b.nodes:
        ob = b.obj[nd.name]
        ob.data.transform(b.M)
        ob.matrix_basis = b.M @ ob.matrix_basis @ Minv
    bpy.context.view_layer.update()
    lo, hi = world_bbox(b)
    b.center = (lo + hi) / 2
    b.obj["palm"].location -= b.center
    bpy.context.view_layer.update()
    b.lo, b.hi = lo, hi
    wn_p = ex["weighted_normal"]
    for ob in b.obj.values():
        ob.data.shade_smooth()
        wn = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        wn.mode = 'FACE_AREA'
        wn.weight = wn_p["weight"]
        wn.keep_sharp = True
        wn.thresh = wn_p["thresh"]


def world_bbox(b):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in b.obj.values():
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def export_glb(b, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in b.obj.values():
        ob.select_set(True)
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
              export_yup=True, export_texcoords=False, export_normals=True, export_tangents=False,
              export_materials='EXPORT', export_cameras=False, export_lights=False,
              export_animations=False, export_skins=False, export_morph=False, export_extras=False)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError as e:
        print("export option fallback:", e)
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                                  export_apply=True, export_yup=True)


def glb_stats(path):
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jlen])
    prims = tris = 0
    for mesh in j["meshes"]:
        for pr in mesh["primitives"]:
            prims += 1
            if "indices" in pr:
                tris += j["accessors"][pr["indices"]]["count"] // 3
            else:
                tris += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
    return {"triangles": tris, "primitives": prims, "nodes": len(j["nodes"]),
            "materials": len(j.get("materials", [])), "textures": len(j.get("textures", [])),
            "bytes": len(data)}


# ============================================================================ render check
def render_check(b, out_dir, repo):
    """Cycles-CPU renders dorsal/palm/side/three_quarter (+ compare_*.png vs params render.refs,
    ours mirrored). Returns list of written paths (repo-relative)."""
    import numpy as np
    rc = b.P.get("render", {})
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = rc.get("samples", 24)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = False
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.42, 0.43, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = world
    for name, rot, energy in (("key", (-50, 0, 35), 3.2), ("fill", (60, 0, -140), 1.4),
                              ("rim", (-120, 0, 170), 1.6)):
        ld = bpy.data.lights.new(name, 'SUN')
        ld.energy = energy
        ld.angle = math.radians(8)
        lo_ = bpy.data.objects.new(name, ld)
        lo_.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(lo_)
    W, H = 560, 1024
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    size_mm = b.hi_mm - b.lo_mm
    ymid = (b.lo_mm.y + b.hi_mm.y) / 2
    cam_d.ortho_scale = size_mm.y * b.scale / (950 / 1024)

    def d2w(v):
        return (b.M @ Vector(v)) - b.center

    def look(pos, tgt, up):
        pos, tgt, up = d2w(pos), d2w(tgt), (b.M.to_3x3() @ Vector(up)).normalized()
        fwd = (tgt - pos).normalized()
        right = fwd.cross(up).normalized()
        up2 = right.cross(fwd)
        cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, up2, -fwd)).transposed().to_4x4()
        cam_d.clip_end = 5000

    views = {"dorsal": ((0, ymid, 600), (0, ymid, 0), (0, 1, 0)),
             "palm": ((0, ymid, -600), (0, ymid, 0), (0, 1, 0)),
             "side": ((600, ymid, 0), (0, ymid, 0), (0, 1, 0)),
             "three_quarter": ((330, ymid - 140, 480), (0, ymid, 0), (0, 1, 0))}
    out = []
    for vname, (pos, tgt, up) in views.items():
        look(pos, tgt, up)
        p = os.path.join(out_dir, f"{vname}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(p)

    def load(path):
        im = bpy.data.images.load(path)
        a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(im.size[1], im.size[0], 4)

    def save(arr, path, max_side=1024):
        h, w = arr.shape[:2]
        im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
        im.pixels.foreach_set(arr.astype(np.float32).ravel())
        s_ = min(1.0, max_side / max(w, h))
        if s_ < 1.0:
            im.scale(int(w * s_), int(h * s_))
        im.filepath_raw = path
        im.file_format = 'PNG'
        im.save()

    cache = {}
    for vname, (ref_rel, x0) in rc.get("compare", {}).items():
        ref_p = os.path.join(repo, ref_rel)
        if not os.path.isfile(ref_p):
            continue
        ref = cache.setdefault(ref_p, load(ref_p))
        ours = load(os.path.join(out_dir, f"{vname}.png"))[:, ::-1]
        crop = ref[:, x0:x0 + W]
        if crop.shape[1] < W:
            crop = np.pad(crop, ((0, 0), (0, W - crop.shape[1]), (0, 0)), constant_values=1.0)
        p = os.path.join(out_dir, f"compare_{vname}.png")
        save(np.concatenate([crop, ours], axis=1), p)
        out.append(p)
    return sorted(os.path.relpath(p, repo).replace("\\", "/") for p in out)
