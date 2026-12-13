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
  palm_chassis      outline from anatomy.palm_outline (CCW, XY), z [z0,z1], bevel, segs, min_angle.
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
  thumb_chain       nodes thumb_meta/thumb_prox/thumb_dist. meta_y [start, end-offset], meta_taper
                    [f0,f1], taper [prox_base, ip, tip], tip_t, flex_scale (x rest_flex_deg).
 -- faceted hard-surface types (rd-h3b+; flat faces + 1-segment chamfers) --
  facet_plate       poly [[x,y]] (any simple polygon, plate XY, thickness +Z), z [z0,z1], chamfer,
                    panel {inset, depth} (stepped panel line), dome + dome_rim, rivets [[x,y]] + rivet
                    {mat,r,h,segs}, posts {pts[[x,y]], r, z0, mat}, skirt {offset, z, mat}, text {body,
                    size, extrude, offset[3], mat, space_line, resolution}. mirror_x supported.
  facet_box         size [x,y,z] centred + same keys as facet_plate (rivets, mirror_x ...).
  strip             points [[x,y]] polyline rail, w, z [z0,z1], chamfer.
  facet_ring        n flats on ellipse rx (X) / rz (Z), rot (deg), y [y0,y1] (axis Y), chamfer,
                    windows {faces[], per_face, size[along,y], depth, proud, y, margin, chamfer, mat}.
  tube              r_out, r_in, y [y0,y1], segs, chamfer (annulus along Y).
  ropes             paths [[[x,y,z]..]..], radius, radial_segments, step, strands, pitch, groove_depth.
  ball              r, subdiv (icosphere) at xf.
  voronoi_plates    outline [[x,y]] (convex CCW, own key), seeds, gap, wide [[i,j,gap]] (flex-line
                    gutters), cell_inset, z, chamfer, panel/dome, outward (-1 = faces -Z), rivets+rivet.
  finger_rig        section {...} (see _digit) + fingers {name: {mcp, fan (deg about Z, + = ulnar/-X),
                    piv [PIP,DIP,TIP], w [base,tip], bands [{length,width,lines,palmar_clip}] x3,
                    shells [[start,len] prox, mid], cap [start,len], spine [[a0,a1] x3]}} (axis mm from
                    MCP). Nodes <f>_prox/_mid/_dist; each joint band (octagonal drum, pins, red line)
                    belongs to the DISTAL node; black spine ends in a round knuckle (knuckle_r).
  thumb_rig         cmc, dir, roll_meta (sets the CMC hinge axis), roll_prox (rest of the axial roll),
                    L [meta,prox,dist], w [[a,width]..], rest_flex [cmc,mcp,ip], bands [MCP,IP], shells,
                    cap, spine, meta {spine, palmar}, section. Nodes thumb_meta/thumb_prox/thumb_dist.
  section keys: t, dorsal_z, palmar_z, spine_z, spine_w, spine_bevel, knuckle_r, top, bottom,
                palmar_w, end_chamfer, palmar_chamfer, palmar_short(_start), palmar_end_scale,
                edge_bevel, shell_mat/palmar_mat/frame_mat, band {r, chamfer, pin{r,proud}, light{mat,
                inset, thick, h, proud, sep}}, rivet {mat,r,h,proud}, tip {slope_start, nose, nose_t,
                nose_w, face_t, face_w, droop}.
VERTEX COLOURS: a material entry {"base": <real material>, "vc": [r,g,b]} is an alias: faces use the
  base material and get COLOR_0 = vc (linear). Real materials with "vertex_color": true read COLOR_0.
  Lets several finishes share one primitive per node. Without aliases nothing changes.

LOW-LEVEL BUILDERS (return a bmesh, design frame, pure):
  tbox(y0,y1,w0,w1,t0,t1,zc0,zc1,bev,segs)   rbox(sx,sy,sz,bev,segs)   ecyl(rx,rz,h,segs,bev,bsegs)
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
        self.alias = {}   # vertex-colour aliases: name -> (base material, linear rgba)
        for name, d in P["materials"].items():
            if "base" in d:
                self.alias[name] = (d["base"], tuple(d["vc"]) + ((1.0,) if len(d["vc"]) == 3 else ()))
                continue
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            col = tuple(d["color"])
            bsdf.inputs["Base Color"].default_value = col
            if d.get("vertex_color"):
                ca = m.node_tree.nodes.new("ShaderNodeVertexColor")
                ca.layer_name = "Col"
                m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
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

    def add(self, nd, mat, bm, mtx=None):
        """Append a finished bmesh part to rig node nd (Node or name) with material mat."""
        nd = self.by_name[nd] if isinstance(nd, str) else nd
        if mtx is not None:
            bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if self.alias:
            base, vc = self.alias.get(mat, (mat, (1.0, 1.0, 1.0, 1.0)))
            if mat not in self.alias and "vc" in self.P["materials"][mat]:
                vc = tuple(self.P["materials"][mat]["vc"]) + (1.0,)
            lay = bm.loops.layers.float_color.get("Col") or bm.loops.layers.float_color.new("Col")
            for f in bm.faces:
                for lp in f.loops:
                    lp[lay] = vc
            mat = base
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

    def joint_band(self, nd, y, w, t, mtx=None):
        """Joint housing band (+ light strip) of inner size w x t at local y (MCP/PIP/DIP/IP)."""
        bb, ls = self.ST["band"], self.ST["light_strip"]
        base = mtx if mtx is not None else Matrix()
        w, t = w + bb["pad"], t + bb["pad"]
        self.add(nd, bb["mat"], rbox(w, bb["length"], t, bb["bevel"], bb["segments"]), base @ T(0, y, 0))
        self.add(nd, ls["mat"], rbox(w + ls["pad"], ls["length"], t + ls["pad"], ls["bevel"], ls["segments"]),
                 base @ T(0, y + ls["offset"], 0))

    def phalanx_shell(self, nd, L, w0, w1, t0, t1, tip=False):
        """Rounded tapered shell of a phalanx of length L (gap at joints; tip shells droop)."""
        sh = self.ST["shell"]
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


def part_palm_chassis(b, s):
    poly = [tuple(v) for v in b.A["palm_outline"]]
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
        b.add(nd, s["mat"], tbox(y0, s["end_y"], f["w"] * s["w"][0], f["w"] * s["w"][1], s["t"][0], s["t"][1],
                                 dz, dz + s["rise"], s["bevel"], s["segs"]), fr)
        b.bolt(nd, 0, (y0 + s["end_y"]) / 2, dz + s["bolt_dz"], s["bolt_r"], fr)
        if s.get("mcp_band", True):
            b.joint_band(nd, 0, f["w"], f["t"], fr)


def part_palm_plates(b, s):
    outline = poly_offset_shrink([tuple(v) for v in b.A["palm_outline"]], s["outline_inset"])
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
        b.bolt(prox, 0, L1 * 0.5, t * (TP[0] + TP[1]) / 4 - b.ST["bolt"]["inset"])
        b.phalanx_shell(mid, L2, w * TP[1], w * TP[2], t * TP[1], t * TP[2])
        b.joint_band(mid, L2, w * TP[2], t * TP[2])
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
    b.add(tmeta, sh["mat"], tbox(s["meta_y"][0], L1 + s["meta_y"][1], w * mt[0], w * mt[1], t * mt[0], t * mt[1],
                                 0, 0, sh["bevel_ratio"] * min(w * mt[1], t * mt[1]), sh["segments"]))
    b.joint_band(tprox, 0, w * mt[1], t * mt[1])
    b.phalanx_shell(tprox, L2, w * tp[0], w * tp[1], t * tp[0], t * tp[1])
    b.joint_band(tprox, L2, w * tp[1], t * tp[1])
    b.bolt(tprox, 0, L2 * 0.5, t * (tp[0] + tp[1]) / 4 - b.ST["bolt"]["inset"])
    b.phalanx_shell(tdist, L3, w * tp[1], w * tp[2], t * tp[1], t * s["tip_t"], tip=True)


# ============================================================================ faceted parts (rd-h3b+)
# Hard-surface helpers: flat faces + 1-segment chamfers (no rounded boxes). Added for rd-h3b; the
# rd-h3 part types above are untouched.
def loft(stations, cap=True):
    """Loft along Y: stations [(y, [(x,z),...]), ...], every profile has the same point count."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, z in pts] for y, pts in stations]
    n = len(rings[0])
    for a, c in zip(rings, rings[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def chamfer(bm, off, min_angle=25):
    """Flat 45-degree chamfer (1 segment) on edges sharper than min_angle."""
    return bevel(bm, off, 1, min_angle=min_angle)


def poly_offset(poly, d):
    """Mitred offset of a simple polygon (any winding); d > 0 grows it."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sgn = 1.0 if area > 0 else -1.0
    out = []
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e0, e1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n0 = Vector((e0.y, -e0.x)) * sgn
        n1 = Vector((e1.y, -e1.x)) * sgn
        m = n0 + n1
        m = m / max(0.2, m.length)
        k = d / max(0.3, m.dot(n1))
        out.append((p1.x + m.x * k, p1.y + m.y * k))
    return out


def facet_plate_bm(poly, z0, z1, cham=0.0, panel=None, dome=0.0, dome_rim=2.0):
    """Chamfered plate: polygon prism (XY, any simple polygon) z0..z1; optional stepped panel
    (panel {inset, depth}: inset the top face, sink it by depth) and dome (inset the top face by
    dome_rim, raise the centre facet by dome)."""
    bm = prism([tuple(p) for p in poly], z0, z1)
    if cham > 0:
        chamfer(bm, cham)
    if panel or dome:
        bm.normal_update()
        top = max(bm.faces, key=lambda f: (f.normal.z > 0.99) * f.calc_area())
        if panel:
            bmesh.ops.inset_region(bm, faces=[top], thickness=panel["inset"], depth=-panel.get("depth", 0.0),
                                   use_even_offset=True)
        if dome:
            bmesh.ops.inset_region(bm, faces=[top], thickness=dome_rim, depth=0.0, use_even_offset=True)
            bmesh.ops.translate(bm, vec=(0, 0, dome), verts=list(top.verts))
    return bm


def drum_bm(length, r, width, cham=0.0, clip=None):
    """Joint collar: side profile (Y-Z) = octagon inside a circle of radius r, |y| <= length/2;
    extruded along X over width. Pivot at origin. clip: palmar half cut flat at z = -clip (a short
    collar's palmar half would otherwise swing into the proximal shells when the joint flexes)."""
    h = length / 2
    pts = []
    for y in (-h, -h / 3, h / 3, h):
        pts.append((y, math.sqrt(max(0.0, r * r - y * y))))
    if clip:
        poly = pts + [(h, -clip), (-h, -clip)]
    else:
        poly = pts + [(y, -z) for y, z in reversed(pts)]
    bm = prism(poly, -width / 2, width / 2)
    bmesh.ops.transform(bm, matrix=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
                        verts=bm.verts)
    return chamfer(bm, cham) if cham else bm


def ngon_ring_pts(n, rx, rz, rot):
    return [(rx * math.cos(math.radians(rot + 360 * k / n)), rz * math.sin(math.radians(rot + 360 * k / n)))
            for k in range(n)]


def _disc(b, nd, mat, r, h, segs, mtx, bev=0.0):
    """Short cylinder along local +Z (rivet / dimple / pin), base at z=0."""
    bm = ecyl(r, r, h, segs=segs, bev=bev, bsegs=1)
    b.add(nd, mat, bm, mtx @ T(0, 0, h / 2) @ R(-90, 'X'))


def _variants(s):
    return ([mirror_ops(s.get("xf"))] if s.get("mirror_x") else []) + [s.get("xf")]


def part_facet_plate(b, s):
    """See docstring: polygon plate with chamfer, panel step, dome, rivets, posts, skirt, text."""
    nd = s.get("node", "palm")
    z0, z1 = s["z"]
    rv = s.get("rivet", {})
    for ops in _variants(s):
        m = _place(b, s, ops)
        b.add(nd, s["mat"], facet_plate_bm(s["poly"], z0, z1, s.get("chamfer", 0.0), s.get("panel"),
                                           s.get("dome", 0.0), s.get("dome_rim", 2.0)), m)
        top = z1 - (s.get("panel") or {}).get("depth", 0.0) + s.get("dome", 0.0)
        for p in s.get("rivets", []):
            _disc(b, nd, rv.get("mat", s["mat"]), rv.get("r", 1.2), rv.get("h", 1.0), rv.get("segs", 8),
                  m @ T(p[0], p[1], top - rv.get("h", 1.0) * 0.4), rv.get("bevel", 0.2))
        po = s.get("posts")
        if po:
            for p in po["pts"]:
                bm = ecyl(po["r"], po["r"], z0 - po["z0"] + 0.5, segs=po.get("segs", 8), bev=0.0)
                b.add(nd, po["mat"], bm, m @ T(p[0], p[1], (z0 + po["z0"]) / 2) @ R(-90, 'X'))
        sk = s.get("skirt")
        if sk:
            b.add(nd, sk["mat"], facet_plate_bm(poly_offset(s["poly"], sk["offset"]), sk["z"][0], sk["z"][1],
                                                sk.get("chamfer", 0.0)), m)
        tx = s.get("text")
        if tx:
            b.add(nd, tx["mat"], _text_bm(tx), m @ T(tx["offset"][0], tx["offset"][1], top + tx["offset"][2]))


def _text_bm(tx):
    cu = bpy.data.curves.new("plate_text", 'FONT')
    cu.body = tx["body"]
    cu.align_x, cu.align_y = 'CENTER', 'CENTER'
    cu.size = tx["size"]
    cu.space_line = tx.get("space_line", 1.0)
    cu.resolution_u = tx.get("resolution", 2)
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
    bmesh.ops.translate(tbm, vec=(0, 0, tx["extrude"]), verts=tbm.verts)
    return tbm


def part_facet_box(b, s):
    """Box size [x,y,z] centred, flat chamfer. (Like box, but 1-segment chamfer.)"""
    sx, sy, sz = s["size"]
    poly = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
    s2 = dict(s, poly=poly, z=[-sz / 2, sz / 2])
    part_facet_plate(b, s2)


def part_strip(b, s):
    """Rail along a polyline (XY) of width w between z0..z1: one chamfered box per segment."""
    pts = s["points"]
    z0, z1 = s["z"]
    for ops in _variants(s):
        m = _place(b, s, ops)
        for a, c in zip(pts, pts[1:]):
            a, c = Vector(a), Vector(c)
            d = c - a
            ang = math.degrees(math.atan2(-d.x, d.y))
            bm = facet_plate_bm([(-s["w"] / 2, -s["w"] / 2), (s["w"] / 2, -s["w"] / 2),
                                 (s["w"] / 2, d.length + s["w"] / 2), (-s["w"] / 2, d.length + s["w"] / 2)],
                                z0, z1, s.get("chamfer", 0.0))
            b.add(s.get("node", "palm"), s["mat"], bm, m @ T(a.x, a.y, 0) @ R(ang, 'Z'))


def part_facet_ring(b, s):
    """Faceted ring/prism along Y: n flats on an ellipse (rx, rz), rot = angle of the first vertex.
    windows {faces[], per_face, size[along, y], depth, y, gap, mat}: dark inset panels on flats."""
    nd = s.get("node", "palm")
    m = _place(b, s, s.get("xf"))
    y0, y1 = s["y"]
    pts = ngon_ring_pts(s["n"], s["rx"], s["rz"], s.get("rot", 0.0))   # (x, z) pairs
    bm = prism(pts, y0, y1)                      # extrude along Z, then swap Y <-> Z
    bmesh.ops.transform(bm, matrix=Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
                        verts=bm.verts)
    if s.get("chamfer"):
        chamfer(bm, s["chamfer"])
    b.add(nd, s["mat"], bm, m)
    wd = s.get("windows")
    if wd:
        n = s["n"]
        for fi in wd["faces"]:
            pa, pb = Vector(pts[fi % n]), Vector(pts[(fi + 1) % n])
            e = pb - pa
            ln = e.length
            nrm = Vector((e.y, -e.x)).normalized()
            if nrm.dot((pa + pb) / 2) < 0:
                nrm = -nrm
            k = wd.get("per_face", 1)
            step = (ln - 2 * wd.get("margin", 0.0)) / k
            tg = e.normalized()
            # plate local: X along the flat, Y along the ring axis, Z = outward normal (design XZ plane)
            rot = Matrix(((tg.x, 0, nrm.x, 0), (0, 1, 0, 0), (tg.y, 0, nrm.y, 0), (0, 0, 0, 1)))
            if rot.determinant() < 0:
                rot = rot @ S(-1, 1, 1)
            sx, sy = wd["size"]
            for j in range(k):
                c = pa + tg * (wd.get("margin", 0.0) + step * (j + 0.5))
                wb = facet_plate_bm([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)],
                                    -wd["depth"], wd.get("proud", 0.3), wd.get("chamfer", 0.0))
                b.add(nd, wd["mat"], wb, m @ T(c.x, wd["y"], c.y) @ rot)


def part_tube(b, s):
    """Annular cylinder along Y (r_out, r_in, y [y0,y1]), flat chamfer on rims."""
    nd = s.get("node", "palm")
    segs = s.get("segs", 32)
    y0, y1 = s["y"]
    bm = bmesh.new()
    rings = []
    for r_, y in ((s["r_out"], y0), (s["r_out"], y1), (s["r_in"], y1), (s["r_in"], y0)):
        rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / segs), y, r_ * math.sin(2 * math.pi * k / segs)))
                      for k in range(segs)])
    for a, c in zip(rings, rings[1:] + rings[:1]):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if s.get("chamfer"):
        chamfer(bm, s["chamfer"], min_angle=50)
    b.add(nd, s["mat"], bm, _place(b, s, s.get("xf")))


def part_ropes(b, s):
    """Braided ropes along explicit control-point paths [[x,y,z],...] (Catmull-Rom)."""
    for pts in s["paths"]:
        b.add(s.get("node", "palm"), s["mat"], rope(pts, s["radius"], s["radial_segments"], s["step"],
                                                    s["strands"], s["pitch"], s["groove_depth"]),
              _place(b, s, s.get("xf")))


def part_ball(b, s):
    """Icosphere (radius r, subdiv) at xf."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=s.get("subdiv", 2), radius=s["r"])
    b.add(s.get("node", "palm"), s["mat"], bm, _place(b, s, s.get("xf")))


def part_voronoi_plates(b, s):
    """Palm tiling: Voronoi cells of seeds [[x,y]] inside a convex outline [[x,y]] (own key),
    gap (mm) between cells, wide [[i,j,gap]] overrides (flex lines), cell_inset, z [z0,z1],
    chamfer, panel/dome like facet_plate; outward -1 = the plate faces -Z (palm side)."""
    outline = [tuple(v) for v in s["outline"]]
    seeds = s["seeds"]
    wide = {(min(i, j), max(i, j)): g for i, j, g in s.get("wide", [])}
    z0, z1 = s["z"]
    flip = s.get("outward", 1) < 0
    for i, a in enumerate(seeds):
        cell = outline
        for j, c in enumerate(seeds):
            if i == j:
                continue
            n = (c[0] - a[0], c[1] - a[1])
            ln = math.hypot(*n)
            mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            g = wide.get((min(i, j), max(i, j)), s["gap"])
            cell = clip_poly(cell, n, n[0] * mid[0] + n[1] * mid[1] - g / 2 * ln)
        cell = poly_offset_shrink(cell, s.get("cell_inset", 0.0))
        if len(cell) < 3:
            continue
        if flip:   # build facing +Z then mirror Z so the panel/dome face points -Z
            bm = facet_plate_bm(cell, -z1, -z0, s.get("chamfer", 0.0), s.get("panel"), s.get("dome", 0.0),
                                s.get("dome_rim", 2.0))
            bmesh.ops.transform(bm, matrix=S(1, 1, -1), verts=bm.verts)
        else:
            bm = facet_plate_bm(cell, z0, z1, s.get("chamfer", 0.0), s.get("panel"), s.get("dome", 0.0),
                                s.get("dome_rim", 2.0))
        b.add(s.get("node", "palm"), s["mat"], bm, _place(b, s, s.get("xf")))
    rv = s.get("rivet")
    if rv:
        for p in s.get("rivets", []):
            if flip:
                _disc(b, s.get("node", "palm"), rv["mat"], rv["r"], rv["h"], rv.get("segs", 8),
                      T(p[0], p[1], z0 + rv["h"] * 0.4) @ S(1, 1, -1))
            else:
                _disc(b, s.get("node", "palm"), rv["mat"], rv["r"], rv["h"], rv.get("segs", 8),
                      T(p[0], p[1], z1 - rv["h"] * 0.4))


# ---------------------------------------------------------------- faceted digits (fingers + thumb)
def _prof_dorsal(w, z0, z1, top=0.7):
    ch = min(w * (1 - top) / 2, (z1 - z0) * 0.75)
    h = w / 2
    return [(-h, z0), (h, z0), (h, z1 - ch), (h - ch, z1), (-(h - ch), z1), (-h, z1 - ch)]


def _prof_palmar(w, z0, z1, bottom=0.8):
    ch = min(w * (1 - bottom) / 2, (z1 - z0) * 0.6)
    h = w / 2
    return [(-(h - ch), z0), (h - ch, z0), (h, z0 + ch), (h, z1), (-h, z1), (-h, z0 + ch)]


def _prof_full(w, zb, zt, top=0.7, bottom=0.8):
    ct, cb, h = w * (1 - top) / 2, w * (1 - bottom) / 2, w / 2
    return [(-(h - cb), zb), (h - cb, zb), (h, zb + cb), (h, zt - ct), (h - ct, zt), (-(h - ct), zt),
            (-h, zt - ct), (-h, zb + cb)]


def _shrink(pts, sx, sz, cx=0.0, cz=0.0):
    return [(cx + (x - cx) * sx, cz + (z - cz) * sz) for x, z in pts]


def _digit(b, D, nodes, piv, wf, sec):
    """One digit. nodes[i] owns the joint at piv[i] (abs. position along the digit axis, MCP=0);
    piv[-1] = tip. D: per-digit dict (bands, shells, cap). wf(a) = width at axis position a.
    Geometry of node i is written in its local frame (origin at piv[i])."""
    zt = sec["t"] / 2
    dz0, dz1 = sec["dorsal_z"]
    pz0, pz1 = sec["palmar_z"]
    sz0, sz1 = sec["spine_z"]
    ec, pch, psh = sec["end_chamfer"], sec["palmar_chamfer"], sec["palmar_short"]
    bev = sec.get("edge_bevel", 0.0)
    frame_m, shell_m, palm_m = sec["frame_mat"], sec["shell_mat"], sec["palmar_mat"]
    bd = sec["band"]
    rv = sec["rivet"]
    for i, nd in enumerate(nodes):
        p0 = piv[i]
        p1 = piv[i + 1]
        # ---- joint band owned by this node (distal side of the joint), centred on its pivot
        jb = D["bands"][i]
        if jb:
            L, bw, r = jb["length"], jb["width"], jb.get("r", bd["r"])
            b.add(nd, frame_m, drum_bm(L, r, bw, bd.get("chamfer", 0.0), jb.get("palmar_clip")))
            pn = bd["pin"]
            for sgn in (-1, 1):
                bm = ecyl(pn["r"], pn["r"], pn["proud"] + 1.0, segs=pn.get("segs", 10), bev=pn.get("bevel", 0.3),
                          bsegs=1)
                b.add(nd, frame_m, bm, T(sgn * (bw / 2 + (pn["proud"] - 1.0) / 2), 0, 0) @ R(-90, 'Z'))
            lt = bd["light"]
            ztop = math.sqrt(max(0.0, r * r - (L / 6) ** 2))
            ys = [0.0] if jb.get("lines", 1) == 1 else [-lt["sep"] / 2, lt["sep"] / 2]
            for y in ys:
                b.add(nd, lt["mat"], rbox(bw - lt["inset"], lt["thick"], lt["h"], 0.0, 1),
                      T(0, y, ztop - lt["h"] / 2 + lt["proud"]))
        # ---- spine (black core), continuous into the next band
        sp = D["spine"][i]
        a0, a1 = sp
        kr = sec.get("knuckle_r", 0.0)
        if kr and i + 1 < len(nodes) and abs(a1 - p1) < 1e-6:
            # round hinge knuckle at the next pivot (rotation-invariant), box stops short of it
            a1 = p1 - kr
            bm = ecyl(kr, kr, wf(p1) * sec["spine_w"], segs=sec.get("knuckle_segs", 12), bev=0.0)
            b.add(nd, frame_m, bm, T(0, p1 - p0, 0) @ R(-90, 'Z'))
        b.add(nd, frame_m, tbox(a0 - p0, a1 - p0, wf(a0) * sec["spine_w"], wf(a1) * sec["spine_w"],
                                sz1 - sz0, sz1 - sz0, (sz0 + sz1) / 2, (sz0 + sz1) / 2, sec["spine_bevel"], 1))
        # ---- dorsal + palmar shells
        sh = D["shells"][i]
        if sh:
            s0, s1 = sh[0], sh[0] + sh[1]
            y0, y1 = s0 - p0, s1 - p0
            st = []
            for y, a, k in ((y0, s0, 1), (y0 + ec, s0 + ec, 0), (y1 - ec, s1 - ec, 0), (y1, s1, 1)):
                pr = _prof_dorsal(wf(a), dz0, dz1, sec["top"])
                st.append((y, _shrink(pr, 1 - 2 * ec / wf(a), 1 - ec / (dz1 - dz0), 0, dz0) if k else pr))
            b.add(nd, shell_m, chamfer(loft(st), bev) if bev else loft(st))
            q0, q1 = s0 + sec.get("palmar_short_start", psh), s1 - psh
            pes = sec.get("palmar_end_scale", 0.2)
            st = []
            for y, a, k in ((q0 - p0, q0, 1), (q0 - p0 + pch, q0 + pch, 0), (q1 - p0 - pch, q1 - pch, 0),
                            (q1 - p0, q1, 1)):
                pr = _prof_palmar(wf(a) * sec["palmar_w"], pz0, pz1, sec["bottom"])
                st.append((y, _shrink(pr, 0.94, pes, 0, pz1) if k else pr))
            b.add(nd, palm_m, chamfer(loft(st), bev) if bev else loft(st))
            if rv:
                _disc(b, nd, rv["mat"], rv["r"], rv["h"], rv.get("segs", 8),
                      T(0, (y0 + y1) / 2, dz1 - rv["h"] + rv.get("proud", 0.2)), rv.get("bevel", 0.0))
    # ---- tip cap on the last node
    cp = D["cap"]
    nd = nodes[-1]
    p0 = piv[len(nodes) - 1]
    c0, Lc = cp[0], cp[1]
    y0, y1 = c0 - p0, c0 + Lc - p0
    tc = sec["tip"]
    st = []
    for f, zs, ws in ((0.0, None, None), (ec / Lc, 1.0, 1.0), (tc["slope_start"], 1.0, 1.0),
                      (1 - tc["nose"] / Lc, tc["nose_t"], tc["nose_w"]), (1.0, tc["face_t"], tc["face_w"])):
        a = c0 + f * Lc
        w = wf(min(a, piv[-1]))
        full = _prof_full(w, -zt, zt, sec["top"], sec["bottom"])
        if zs is None:
            pr = _shrink(full, 1 - 2 * ec / w, 1 - ec / zt)
        else:
            dr = tc.get("droop", 0.0) if zs < 1.0 else 0.0
            pr = [(x * ws, z * zs - dr) for x, z in full]
        st.append((y0 + f * (y1 - y0), pr))
    b.add(nd, shell_m, chamfer(loft(st), bev) if bev else loft(st))


def part_finger_rig(b, s):
    """Faceted fingers (rd-h3b). Nodes <f>_prox/_mid/_dist with pivots at MCP/PIP/DIP.
    fingers {name: {mcp [x,y,z], fan (deg about Z, + = toward -X/ulnar), piv [PIP, DIP, TIP] (mm along
    the axis from MCP), w [base, tip] (linear taper), bands [{length, width, lines}] x3 (MCP, PIP, DIP;
    each owned by the distal node), shells [[start, len] prox, [start, len] mid] (abs. axis pos.),
    cap [start, len], spine [[a0,a1] x3]}}; rest_flex [mcp, pip, dip]; section = digit section."""
    sec = s["section"]
    rf = s.get("rest_flex", [0, 0, 0])
    for key, D in s["fingers"].items():
        P0, P1, P2, TIP = 0.0, D["piv"][0], D["piv"][1], D["piv"][2]
        prox = b.node(f"{key}_prox", "palm", T(*D["mcp"]) @ R(D["fan"], 'Z') @ R(-rf[0], 'X'))
        mid = b.node(f"{key}_mid", prox, T(0, P1, 0) @ R(-rf[1], 'X'))
        dist = b.node(f"{key}_dist", mid, T(0, P2 - P1, 0) @ R(-rf[2], 'X'))
        wb, wt = D["w"]
        wf = (lambda wb_, wt_, L_: (lambda a: wb_ + (wt_ - wb_) * max(0.0, min(1.0, a / L_))))(wb, wt, TIP)
        DD = {"bands": D["bands"], "spine": D["spine"], "shells": D["shells"] + [None], "cap": D["cap"]}
        _digit(b, DD, [prox, mid, dist], [P0, P1, P2, TIP], wf, sec)


def _thumb_basis(direction, roll):
    """Rotation whose Y = direction, Z = world +Z made orthogonal, then rolled by `roll` deg about Y
    (positive turns Z toward +X)."""
    y = Vector(direction).normalized()
    z0 = (Vector((0, 0, 1)) - y * y.z).normalized()
    x0 = y.cross(z0)
    c, s_ = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    z = z0 * c + x0 * s_
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_4x4()


def part_thumb_rig(b, s):
    """Faceted thumb (rd-h3b). Nodes thumb_meta (CMC hinge), thumb_prox (MCP), thumb_dist (IP).
    cmc [x,y,z], dir [x,y,z] (rest direction), roll_meta (deg, sets the CMC hinge axis), roll_prox
    (extra roll at MCP so the MCP/IP hinges get the full axial roll), L [meta, prox, dist],
    w [[a, width], ...] (piecewise-linear width along the axis from CMC), rest_flex [cmc, mcp, ip],
    bands [MCP, IP], shells [[start,len] prox], cap [start,len], spine [[a0,a1] x3] (abs. from CMC),
    meta {spine [a0,a1], palmar [start,len]}; section = digit section (thumb thickness)."""
    sec = s["section"]
    Lm, Lp, Ld = s["L"]
    rf = s.get("rest_flex", [0, 0, 0])
    meta = b.node("thumb_meta", "palm", T(*s["cmc"]) @ _thumb_basis(s["dir"], s["roll_meta"]) @ R(-rf[0], 'X'))
    prox = b.node("thumb_prox", meta, T(0, Lm, 0) @ R(s["roll_prox"], 'Y') @ R(-rf[1], 'X'))
    dist = b.node("thumb_dist", prox, T(0, Lp, 0) @ R(-rf[2], 'X'))
    W = s["w"]

    def wf(a):
        for (a0, w0), (a1, w1) in zip(W, W[1:]):
            if a <= a1:
                return w0 + (w1 - w0) * max(0.0, (a - a0) / (a1 - a0))
        return W[-1][1]
    # metacarpal frame (black core) + palmar block on thumb_meta
    mt = s["meta"]
    a0, a1 = mt["spine"]
    b.add(meta, sec["frame_mat"], tbox(a0, a1, wf(a0) * sec["spine_w"], wf(a1) * sec["spine_w"],
                                       sec["spine_z"][1] - sec["spine_z"][0], sec["spine_z"][1] - sec["spine_z"][0],
                                       sum(sec["spine_z"]) / 2, sum(sec["spine_z"]) / 2, sec["spine_bevel"], 1))
    q0, q1 = mt["palmar"][0], mt["palmar"][0] + mt["palmar"][1]
    st = []
    for y, k in ((q0, 1), (q0 + sec["palmar_chamfer"], 0), (q1 - sec["palmar_chamfer"], 0), (q1, 1)):
        pr = _prof_palmar(wf(y) * sec["palmar_w"], *sec["palmar_z"], sec["bottom"])
        st.append((y, _shrink(pr, 0.94, sec.get("palmar_end_scale", 0.2), 0, sec["palmar_z"][1]) if k else pr))
    b.add(meta, sec["palmar_mat"], loft(st))
    # prox + dist: shift positions so the digit helper sees MCP = 0
    sh = lambda v: v - Lm  # noqa: E731
    DD = {"bands": s["bands"], "spine": [[sh(x) for x in s["spine"][1]], [sh(x) for x in s["spine"][2]]],
          "shells": [[sh(s["shells"][0][0]), s["shells"][0][1]], None],
          "cap": [sh(s["cap"][0]), s["cap"][1]]}
    _digit(b, DD, [prox, dist], [0.0, Lp, Lp + Ld], lambda a: wf(a + Lm), sec)


def build_parts(b):
    """Run every entry of params "parts" in order (dispatch on "type")."""
    g = globals()
    for spec in b.P["parts"]:
        fn = g.get("part_" + spec["type"])
        if fn is None:
            raise ValueError("unknown part type: " + spec["type"])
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
