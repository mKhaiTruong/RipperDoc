"""RD-H3 "Hexline Grip" cyberware hand -- deterministic parametric Blender build.

Run (from repo root):
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \
      --python assets-pipeline/blender/cyber_hand_mk3.py            # build + export glb + meta.json
  ... --python assets-pipeline/blender/cyber_hand_mk3.py -- --render  # + render checks / ref comparisons

Design frame (millimetres, before export):
  X lateral (thumb side = +X), Y along the fingers (wrist joint at y=0), Z dorsal (back of hand).
At the end everything is rotated 180 deg about Z and scaled so that the glTF frame matches
frontend/public/models/hand.glb: Y up = back of hand, +Z = fingers, -Z = wrist, thumb at -X
(LEFT hand, same as hand.glb), longest side 0.57, bbox centred at the origin.

Rig: one glTF node per phalanx (pivot at the joint). Curl a finger = rotate its nodes about
their local X axis (positive angle = flex toward the palm in the exported glTF frame).
No randomness: same script -> same glb.
"""
import bpy
import bmesh
import json
import math
import os
import struct
import sys
from mathutils import Matrix, Vector

# ----------------------------------------------------------------------------- paths
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
    REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
except NameError:
    REPO = os.getcwd()
OUT_GLB = os.path.join(REPO, "frontend", "public", "models", "cyber-hand-mk3.glb")
META = os.path.join(REPO, "assets-pipeline", "cyberware", "rd-h3", "meta.json")
RENDER_DIR = os.path.join(REPO, "assets-pipeline", "renders", "rd-h3")
REF_V2 = os.path.join(REPO, "docs", "design-refs", "hand", "hand_ver2_1.png")
REF_V1 = os.path.join(REPO, "docs", "design-refs", "hand", "hand_ver1_1.png")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in ARGS

# ----------------------------------------------------------------------------- params (mm / deg)
P = {
    "version": "1.0.0",
    "fit_longest": 0.57,
    "fingers": {
        #          MCP x,  MCP y, z,   splay, width, thick, phalanx lengths (prox, mid, dist)
        "index":  {"x": 27.0,  "y": 90.0, "z": 3.0, "splay": 7.0,   "w": 18.5, "t": 16.0, "L": [40.0, 24.0, 19.0]},
        "middle": {"x": 9.0,   "y": 94.0, "z": 4.0, "splay": 1.0,   "w": 19.5, "t": 16.5, "L": [44.0, 28.0, 20.0]},
        "ring":   {"x": -9.5,  "y": 91.0, "z": 3.0, "splay": -5.0,  "w": 18.5, "t": 16.0, "L": [41.0, 27.0, 20.0]},
        "little": {"x": -27.0, "y": 83.0, "z": 1.0, "splay": -12.0, "w": 16.0, "t": 14.0, "L": [33.0, 20.0, 17.0]},
    },
    "thumb": {"cmc": [30.0, 8.0, -3.0], "splay": 30.0, "palmar_tilt": 18.0, "roll": 40.0,
              "w": 20.0, "t": 17.5, "L": [44.0, 32.0, 26.0]},
    "rest_flex_deg": 3.0,          # tiny natural flexion of mid/dist joints
    "taper": [1.0, 0.93, 0.87, 0.68],  # width factor at MCP, PIP, DIP, tip
    "band": {"length": 9.0, "pad": 3.0, "bevel": 1.4, "segments": 3},
    "light_strip": {"length": 1.0, "pad": 0.5},
    "shell_bevel_ratio": 0.34,     # bevel = ratio * min(width, thickness)
    "shell_bevel_segments": 4,
    "hard_bevel_segments": 3,
    "palm": {"outline": [[-26, -3], [26, -3], [37, 22], [42, 62], [39, 88], [22, 97], [0, 100], [-20, 96], [-36, 86],
                      [-41, 56], [-36, 20]], "z0": -13.0, "z1": 13.0, "bevel": 7.0},
    "wrist": {"rx": 25.0, "rz": 17.0, "y0": -52.0, "y1": 4.0},
    "connector": {"rx": 31.0, "rz": 27.0, "y0": -88.0, "y1": -50.0, "pins": 4, "pin_r": 2.2, "pin_len": 9.0},
    "plate": {"center": [-4.0, 43.5], "scale": 1.1, "z0": 8.0, "z1": 26.0, "inset": 4.5, "recess": 0.9,
              "text": "RIPPERDOC\nRD-H3", "text_size": 6.2},
    "cables": {"count": 5, "radius": 4.6, "spacing": 9.0, "radial_segments": 14, "step": 1.8,
               "strands": 3, "pitch": 11.0, "groove_depth": 0.13, "z_wrist": 20.0, "z_palm": 16.5},
    "palm_plates": {"seeds": [[-18, 18], [16, 14], [0, 44], [-26, 54], [26, 48], [-14, 76], [14, 76]],
                    "gap": 1.4, "z0": -16.5, "z1": -11.0},
}

# ----------------------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)

# ----------------------------------------------------------------------------- materials
MAT_DEFS = [
    # name,        base colour (linear),     metallic, roughness, emission
    ("shell_grey",  (0.36, 0.35, 0.33, 1.0), 0.45, 0.42, None),
    ("joint_black", (0.025, 0.025, 0.03, 1.0), 0.25, 0.32, None),
    ("cable_yellow", (0.56, 0.30, 0.02, 1.0), 0.0, 0.68, None),
    ("gunmetal",    (0.20, 0.20, 0.21, 1.0), 0.9, 0.30, None),
    ("copper",      (0.95, 0.52, 0.28, 1.0), 1.0, 0.25, None),
    ("light_red",   (0.9, 0.04, 0.02, 1.0), 0.0, 0.40, ((1.0, 0.05, 0.02, 1.0), 2.5)),
]
MATS = {}
MAT_ORDER = []
for name, col, met, rough, emis in MAT_DEFS:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    if emis:
        bsdf.inputs["Emission Color"].default_value = emis[0]
        bsdf.inputs["Emission Strength"].default_value = emis[1]
    m.diffuse_color = col
    MATS[name] = m
    MAT_ORDER.append(name)
MIDX = {n: i for i, n in enumerate(MAT_ORDER)}

# ----------------------------------------------------------------------------- math helpers
def T(x, y, z):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    return Matrix.Diagonal((x, y, z, 1.0))


# ----------------------------------------------------------------------------- rig nodes
class Node:
    def __init__(self, name, parent, local):
        self.name, self.parent, self.local = name, parent, local
        self.bm = bmesh.new()

    @property
    def world(self):
        return (self.parent.world if self.parent else Matrix()) @ self.local


NODES = []


def node(name, parent, local):
    n = Node(name, parent, local)
    NODES.append(n)
    return n


def add(nd, mat, bm, mtx=None):
    """Append a finished part (bmesh) to a rig node with a material."""
    if mtx is not None:
        bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = MIDX[mat]
    me = bpy.data.meshes.new("_tmp")
    bm.to_mesh(me)
    bm.free()
    nd.bm.from_mesh(me)
    bpy.data.meshes.remove(me)


# ----------------------------------------------------------------------------- primitives
def bevel(bm, off, segs, min_angle=None):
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
    return tbox(-sy / 2, sy / 2, sx, sx, sz, sz, 0, 0, bev, segs)


def ecyl(rx, rz, h, segs=32, bev=0.0, bsegs=2):
    """Elliptic cylinder along Y centred at origin; only the cap rims are bevelled."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=1.0, radius2=1.0, depth=h)
    bmesh.ops.transform(bm, matrix=R(90, 'X') @ S(rx, rz, 1.0), verts=bm.verts)
    return bevel(bm, bev, bsegs, min_angle=50)


def prism(poly, z0, z1):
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


def sector(rx, rz, thick, a0, a1, y0, y1, n=8):
    """Curved armour panel: a slice of an elliptic shell (angles in deg, around the Y axis)."""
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
    return bevel(bm, 0.8, 2, min_angle=40)


def bolt(nd, x, y, z, r=1.7, mtx=None):
    bm = ecyl(r, r, 1.6, segs=10, bev=0.35, bsegs=1)
    m = T(x, y, z) @ R(-90, 'X')        # axis -> +Z
    add(nd, "joint_black", bm, (mtx @ m) if mtx is not None else m)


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
    """Braided-look rope: tube swept along a Catmull-Rom path with helical strand grooves."""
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
    """Shrink a convex polygon by d (clip each edge inward)."""
    out = poly
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i + 1) % k]
        ex, ey = b[0] - a[0], b[1] - a[1]
        l = math.hypot(ex, ey)
        nx, ny = ey / l, -ex / l          # outward normal for CCW polygon
        out = clip_poly(out, (nx, ny), nx * a[0] + ny * a[1] - d)
    return out


# ============================================================================= BUILD
palm = node("palm", None, Matrix())
F = P["fingers"]
TP = P["taper"]


def finger_frame(f):
    return T(f["x"], f["y"], f["z"]) @ R(-f["splay"], 'Z')


# ---- palm chassis (black core): rounded prism of the palm outline -------------------
pp = P["palm"]
PALM_OUT = [tuple(v) for v in pp["outline"]]       # CCW
add(palm, "joint_black", bevel(prism(PALM_OUT, pp["z0"], pp["z1"]), pp["bevel"], 3, min_angle=5))

# ---- wrist core + connector ----------------------------------------------------
wr = P["wrist"]
add(palm, "joint_black", ecyl(wr["rx"], wr["rz"], wr["y1"] - wr["y0"], 40, 2.0, 2),
    T(0, (wr["y0"] + wr["y1"]) / 2, 0))
cn = P["connector"]
RX, RZ, Y0 = cn["rx"], cn["rz"], cn["y0"]
add(palm, "gunmetal", ecyl(RX, RZ, 9, 48, 2.0, 3), T(0, Y0 + 4.5, 0))                  # base flange
add(palm, "joint_black", ecyl(RX - 2.5, RZ - 2.5, 23, 48, 0.8, 2), T(0, Y0 + 19.5, 0))   # dark body
add(palm, "gunmetal", ecyl(RX - 1.5, RZ - 1.0, 8, 48, 1.5, 3), T(0, Y0 + 34.0, 0))      # top band
add(palm, "joint_black", ecyl(RX - 8, RZ - 7, 3, 40, 0.8, 2), T(0, Y0 - 1.0, 0))      # end disc
add(palm, "gunmetal", ecyl(RX - 15, RZ - 14, 3, 32, 0.6, 2), T(0, Y0 - 2.0, 0))       # boss
for i in range(cn["pins"]):
    x = (i - (cn["pins"] - 1) / 2) * 6.0
    add(palm, "copper", ecyl(cn["pin_r"], cn["pin_r"], cn["pin_len"], 12, 0.5, 1),
        T(x, Y0 - 3.0 - cn["pin_len"] / 2 + 1.5, 0))
# curved armour sectors around the ring; the gaps show the dark body like windows
for k in range(6):
    c = 90 + k * 60
    mat = "shell_grey" if k in (0, 3) else "gunmetal"
    add(palm, mat, sector(RX - 0.6, RZ - 0.6, 3.2, c - 24, c + 24, Y0 + 9.5, Y0 + 29.5))
    ph = math.radians(c)
    add(palm, "joint_black", rbox(7, 8, 2.0, 0.6, 2),
        T((RX - 0.2) * math.cos(ph), Y0 + 19.5, (RZ - 0.2) * math.sin(ph))
        @ R(math.degrees(math.atan2(math.cos(ph) / RX, math.sin(ph) / RZ)), 'Y'))

# ---- wrist side guards + X strap cage (extensor retinaculum) -----------------
for sx in (-1, 1):
    add(palm, "shell_grey", tbox(-46, -8, 8, 7, 28, 24, 4, 6, 2.4, 3),
        T(sx * 27.5, 0, 0) @ R(sx * -4, 'Z'))
    for y in (-40, -9):
        add(palm, "joint_black", rbox(6, 7, 15, 1.2, 2), T(sx * 23.5, y, 19))
for ang in (33, -33):
    add(palm, "joint_black", rbox(7, 54, 3.6, 1.2, 2), T(0, -24.5, 25.5) @ R(ang, 'Z'))
for y in (-40, -9):
    add(palm, "joint_black", rbox(54, 6.5, 3.6, 1.2, 2), T(0, y, 25.5))
add(palm, "joint_black", rbox(11, 11, 5.0, 1.5, 2), T(0, -24.5, 26.0))

# ---- cables (extensor tendons) ------------------------------------------------
cb = P["cables"]
targets = []
for key in ("little", "ring", "middle", "index"):
    f = F[key]
    targets.append(finger_frame(f) @ Vector((0, -8, 15.5 - f["z"])))
targets.append(Vector((26.0, 18.0, 12.0)))           # thumb: extensor pollicis -> CMC housing
for i, tgt in enumerate(targets):
    xw = (i - (cb["count"] - 1) / 2) * cb["spacing"]
    zw, zp = cb["z_wrist"], cb["z_palm"]
    pts = [(xw, -70, 14), (xw, -50, zw - 1.0), (xw, -12, zw),
           (xw + (tgt.x - xw) * 0.35, 18, zp + 0.8), (xw + (tgt.x - xw) * 0.8, 52, zp), tuple(tgt)]
    add(palm, "cable_yellow", rope(pts, cb["radius"], cb["radial_segments"], cb["step"],
                                   cb["strands"], cb["pitch"], cb["groove_depth"]))

# ---- dorsal hex plate ---------------------------------------------------------
pl = P["plate"]
PLATE = [(x * pl["scale"], y * pl["scale"]) for x, y in
         [(-28, 4), (-20, 18), (18, 18), (28, 6), (28, -8), (16, -18), (-16, -18), (-28, -6)]]
cx, cy = pl["center"]
skirt = [(x * 1.07, y * 1.1) for x, y in PLATE]
add(palm, "joint_black", bevel(prism(skirt, pl["z0"], pl["z1"] - 2.2), 1.0, 2), T(cx, cy, 0))
bm = bevel(prism(PLATE, pl["z0"], pl["z1"]), 1.6, 3)
top = max(bm.faces, key=lambda f: (f.normal.z > 0.99) * f.calc_area())
bmesh.ops.inset_region(bm, faces=[top], thickness=pl["inset"], depth=-pl["recess"], use_even_offset=True)
add(palm, "shell_grey", bm, T(cx, cy, 0))
for bx, by in ((-25, 3), (25, 3), (-13, -16), (13, -16)):
    bolt(palm, cx + bx, cy + by, pl["z1"] - 0.3, 1.4)
# engraved text (text -> mesh, low resolution)
cu = bpy.data.curves.new("plate_text", 'FONT')
cu.body = pl["text"]
cu.align_x, cu.align_y = 'CENTER', 'CENTER'
cu.size = pl["text_size"]
cu.space_line = 1.05
cu.resolution_u = 2
cu.extrude = 0.3
tob = bpy.data.objects.new("plate_text", cu)
bpy.context.scene.collection.objects.link(tob)
bpy.context.view_layer.update()
tme = bpy.data.meshes.new_from_object(tob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bm = bmesh.new()
bm.from_mesh(tme)
bpy.data.objects.remove(tob)
bpy.data.curves.remove(cu)
bpy.data.meshes.remove(tme)
add(palm, "joint_black", bm, T(cx, cy - 1.0, pl["z1"] - pl["recess"] + 0.2))
# red light slit beside the plate (thumb side)
add(palm, "light_red", rbox(2.0, 16, 2.0, 0.5, 2), T(cx + 34.5, cy + 2, pl["z1"] - 6) @ R(-12, 'Z'))

# ---- metacarpal shells + MCP knuckle housings ---------------------------------
bb = P["band"]
ls = P["light_strip"]
for key, f in F.items():
    fr = finger_frame(f)
    dz = 17.5 - f["z"]
    y0 = -(f["y"] - 52.0)
    add(palm, "shell_grey", tbox(y0, -5, f["w"] * 0.74, f["w"] * 0.84, 10, 9, dz, dz + 0.5, 3.0, 3), fr)
    bolt(palm, 0, (y0 - 5) / 2, dz + 4.6, 1.6, fr)
    w, t = f["w"] + bb["pad"], f["t"] + bb["pad"]
    add(palm, "joint_black", rbox(w, bb["length"], t, bb["bevel"], bb["segments"]), fr)
    add(palm, "light_red", rbox(w + ls["pad"], ls["length"], t + ls["pad"], 0.7, 2), fr @ T(0, 1.5, 0))

# ---- side plates, thumb CMC housing --------------------------------------------
add(palm, "shell_grey", tbox(0, 46, 9, 8, 20, 18, 0, 1, 2.6, 3), T(-39.0, 8, 0) @ R(6, 'Z'))
th = P["thumb"]
add(palm, "joint_black", rbox(20, 20, 18, 4.0, 3), T(*th["cmc"]) @ R(-th["splay"], 'Z'))
# dorsal side armour (covers the chassis rim, slanted to follow it) + thenar bridge
for sx, x, y0_, y1_, rz_ in ((1, 33.5, 16, 70, -28), (-1, -33.0, 12, 66, 28)):
    add(palm, "shell_grey", tbox(y0_, y1_, 13, 11, 8, 7, 0, 0, 2.6, 3),
        T(x, 0, 9.5) @ R(sx * -3, 'Z') @ R(rz_, 'Y'))
    bolt(palm, 0, (y0_ + y1_) / 2, 3.6, 1.5, T(x, 0, 9.5) @ R(sx * -3, 'Z') @ R(rz_, 'Y'))
add(palm, "shell_grey", rbox(16, 24, 9, 2.6, 3), T(29, 10, 8) @ R(-28, 'Z') @ R(-20, 'Y'))
add(palm, "shell_grey", tbox(0, 30, 10, 9, 18, 16, 0, 0, 3.0, 3), T(33, -10, 0) @ R(-14, 'Z'))

# ---- palmar armour plates (voronoi-ish hex tiles) ------------------------------
ppl = P["palm_plates"]
OUTLINE = poly_offset_shrink(PALM_OUT, 2.5)
seeds = ppl["seeds"]
for i, a in enumerate(seeds):
    cell = OUTLINE
    for j, b in enumerate(seeds):
        if i == j:
            continue
        n = (b[0] - a[0], b[1] - a[1])
        ln = math.hypot(*n)
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        cell = clip_poly(cell, n, n[0] * m[0] + n[1] * m[1] - ppl["gap"] / 2 * ln)
    cell = poly_offset_shrink(cell, 0.6)
    add(palm, "joint_black", bevel(prism(cell, ppl["z0"], ppl["z1"]), 1.2, 2, min_angle=30))

# ---- fingers ---------------------------------------------------------------------
def phalanx_shell(nd, L, w0, w1, t0, t1, tip=False):
    segs = P["shell_bevel_segments"]
    if tip:
        b = P["shell_bevel_ratio"] * 1.25 * min(w1, t1)
        bm = tbox(3.5, L + 1.5, w0, w1, t0, t1, 0, -t0 * 0.12, b, segs)
    else:
        b = P["shell_bevel_ratio"] * min(w1, t1)
        bm = tbox(3.5, L - 3.5, w0, w1, t0, t1, 0, 0, b, segs)
    add(nd, "shell_grey", bm)


def joint_band(nd, y, w, t):
    w, t = w + bb["pad"], t + bb["pad"]
    add(nd, "joint_black", rbox(w, bb["length"], t, bb["bevel"], bb["segments"]), T(0, y, 0))
    add(nd, "light_red", rbox(w + ls["pad"], ls["length"], t + ls["pad"], 0.7, 2), T(0, y + 1.5, 0))


fl = P["rest_flex_deg"]
for key, f in F.items():
    L1, L2, L3 = f["L"]
    w, t = f["w"], f["t"]
    prox = node(f"{key}_prox", palm, finger_frame(f))
    mid = node(f"{key}_mid", prox, T(0, L1, 0) @ R(-fl, 'X'))
    dist = node(f"{key}_dist", mid, T(0, L2, 0) @ R(-fl, 'X'))
    phalanx_shell(prox, L1, w * TP[0], w * TP[1], t * TP[0], t * TP[1])
    joint_band(prox, L1, w * TP[1], t * TP[1])
    bolt(prox, 0, L1 * 0.5, t * (TP[0] + TP[1]) / 4 - 0.4)
    phalanx_shell(mid, L2, w * TP[1], w * TP[2], t * TP[1], t * TP[2])
    joint_band(mid, L2, w * TP[2], t * TP[2])
    bolt(mid, 0, L2 * 0.5, t * (TP[1] + TP[2]) / 4 - 0.4)
    phalanx_shell(dist, L3, w * TP[2], w * TP[3], t * TP[2], t * TP[3] * 0.85, tip=True)

# ---- thumb -----------------------------------------------------------------------
L1, L2, L3 = th["L"]
w, t = th["w"], th["t"]
tmeta = node("thumb_meta", palm, T(*th["cmc"]) @ R(-th["splay"], 'Z') @ R(-th["palmar_tilt"], 'X')
             @ R(th["roll"], 'Y'))
tprox = node("thumb_prox", tmeta, T(0, L1, 0) @ R(-2 * fl, 'X'))
tdist = node("thumb_dist", tprox, T(0, L2, 0) @ R(-2 * fl, 'X'))
add(tmeta, "shell_grey", tbox(6, L1 - 4, w, w * 0.95, t, t * 0.95, 0, 0,
                              P["shell_bevel_ratio"] * t * 0.95, P["shell_bevel_segments"]))
joint_band(tprox, 0, w * 0.95, t * 0.95)
phalanx_shell(tprox, L2, w * 0.93, w * 0.87, t * 0.93, t * 0.87)
joint_band(tprox, L2, w * 0.87, t * 0.87)
bolt(tprox, 0, L2 * 0.5, t * 0.9 / 2 - 0.4)
phalanx_shell(tdist, L3, w * 0.87, w * 0.66, t * 0.87, t * 0.6, tip=True)

# ============================================================================= OBJECTS
OBJ = {}
for nd in NODES:
    used = sorted({f.material_index for f in nd.bm.faces})
    remap = {g: i for i, g in enumerate(used)}
    for f in nd.bm.faces:
        f.material_index = remap[f.material_index]
    # triangulate here (fixed methods) so the exporter never triangulates n-gons -> reproducible glb
    bmesh.ops.triangulate(nd.bm, faces=nd.bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    me = bpy.data.meshes.new(nd.name)
    nd.bm.to_mesh(me)
    nd.bm.free()
    for g in used:
        me.materials.append(MATS[MAT_ORDER[g]])
    ob = bpy.data.objects.new(nd.name, me)
    bpy.context.scene.collection.objects.link(ob)
    OBJ[nd.name] = ob
for nd in NODES:
    ob = OBJ[nd.name]
    if nd.parent:
        ob.parent = OBJ[nd.parent.name]
        ob.matrix_parent_inverse = Matrix()
    ob.matrix_basis = nd.local
bpy.context.view_layer.update()


def world_bbox():
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in OBJ.values():
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


lo_mm, hi_mm = world_bbox()
size_mm = hi_mm - lo_mm
SCALE = P["fit_longest"] / max(size_mm)
# design frame -> export frame: rotate 180 deg about Z (thumb -> -X, fingers -> -Y_blender = +Z_gltf)
M = S(SCALE, SCALE, SCALE) @ R(180, 'Z')
Minv = M.inverted()
for nd in NODES:
    ob = OBJ[nd.name]
    ob.data.transform(M)
    ob.matrix_basis = M @ ob.matrix_basis @ Minv
bpy.context.view_layer.update()
lo, hi = world_bbox()
CENTER = (lo + hi) / 2
OBJ["palm"].location -= CENTER
bpy.context.view_layer.update()


def design_to_world(v):
    return (M @ Vector(v)) - CENTER


# smooth shading + weighted normals (applied on export)
for ob in OBJ.values():
    ob.data.shade_smooth()
    wn = ob.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    wn.mode = 'FACE_AREA'
    wn.weight = 50
    wn.keep_sharp = True
    wn.thresh = 0.01

# ============================================================================= EXPORT
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in OBJ.values():
    ob.select_set(True)
export_kw = dict(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_apply=True,
                 export_yup=True, export_texcoords=False, export_normals=True, export_tangents=False,
                 export_materials='EXPORT', export_cameras=False, export_lights=False,
                 export_animations=False, export_skins=False, export_morph=False, export_extras=False)
try:
    bpy.ops.export_scene.gltf(**export_kw)
except TypeError as e:          # option renamed in this Blender version -> drop the optional ones
    print("export option fallback:", e)
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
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


STATS = glb_stats(OUT_GLB)
STATS["bbox_gltf"] = {"x": round(hi.x - lo.x, 4), "y": round(hi.z - lo.z, 4), "z": round(hi.y - lo.y, 4)}
print("RDH3_STATS", json.dumps(STATS))

# ============================================================================= RENDER CHECK
RENDERS = []
if DO_RENDER:
    import numpy as np
    os.makedirs(RENDER_DIR, exist_ok=True)
    sc = bpy.context.scene
    # Eevee crashes on the Radeon Vega iGPU (compute shaders unsupported) -> Cycles on CPU
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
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
    # hand length (pin tips -> middle fingertip) fills 950/1024 of the height, like the ref sheet
    ymid = (lo_mm.y + hi_mm.y) / 2
    cam_d.ortho_scale = size_mm.y * SCALE / (950 / 1024)

    def look(pos, tgt, up):
        pos, tgt, up = design_to_world(pos), design_to_world(tgt), (M.to_3x3() @ Vector(up)).normalized()
        fwd = (tgt - pos).normalized()
        right = fwd.cross(up).normalized()
        up2 = right.cross(fwd)
        rot = Matrix((right, up2, -fwd)).transposed().to_4x4()
        cam.matrix_world = Matrix.Translation(pos) @ rot
        cam_d.clip_end = 5000

    views = {
        "dorsal": ((0, ymid, 600), (0, ymid, 0), (0, 1, 0)),
        "palm": ((0, ymid, -600), (0, ymid, 0), (0, 1, 0)),
        "side": ((600, ymid, 0), (0, ymid, 0), (0, 1, 0)),
        "three_quarter": ((330, ymid - 140, 480), (0, ymid, 0), (0, 1, 0)),
    }
    for vname, (pos, tgt, up) in views.items():
        look(pos, tgt, up)
        out = os.path.join(RENDER_DIR, f"{vname}.png")
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        RENDERS.append(os.path.relpath(out, REPO).replace("\\", "/"))

    def load(path):
        im = bpy.data.images.load(path)
        a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(im.size[1], im.size[0], 4)

    def save(arr, path, max_side=1024):
        h, w = arr.shape[:2]
        im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
        im.pixels.foreach_set(arr.astype(np.float32).ravel())
        s = min(1.0, max_side / max(w, h))
        if s < 1.0:
            im.scale(int(w * s), int(h * s))
        im.filepath_raw = path
        im.file_format = 'PNG'
        im.save()

    v2, v1 = load(REF_V2), load(REF_V1)
    # ref sheet crops (x ranges in px); ours are mirrored horizontally (ref = right hand, ours = left)
    pairs = {"dorsal": (v2, 20), "side": (v2, 495), "palm": (v2, 966), "three_quarter": (v1, 976)}
    for vname, (ref, x0) in pairs.items():
        ours = load(os.path.join(RENDER_DIR, f"{vname}.png"))[:, ::-1]
        crop = ref[:, x0:x0 + W]
        if crop.shape[1] < W:
            crop = np.pad(crop, ((0, 0), (0, W - crop.shape[1]), (0, 0)), constant_values=1.0)
        out = os.path.join(RENDER_DIR, f"compare_{vname}.png")
        save(np.concatenate([crop, ours], axis=1), out)
        RENDERS.append(os.path.relpath(out, REPO).replace("\\", "/"))
else:
    if os.path.isdir(RENDER_DIR):
        RENDERS = sorted("assets-pipeline/renders/rd-h3/" + f for f in os.listdir(RENDER_DIR) if f.endswith(".png"))

# ============================================================================= META
meta = {
    "id": "rd-h3",
    "name": "Hexline Grip",
    "organ": "hand",
    "version": P["version"],
    "handedness": "left (matches frontend/public/models/hand.glb)",
    "refs": ["docs/design-refs/hand/hand_ver2_1.png", "docs/design-refs/hand/hand_ver1_1.png"],
    "glb": "frontend/public/models/cyber-hand-mk3.glb",
    "script": "assets-pipeline/blender/cyber_hand_mk3.py",
    "renders": RENDERS,
    "rig": {
        "nodes": [nd.name for nd in NODES],
        "curl": "rotate a finger node about its local X axis; positive = flex toward the palm",
    },
    "params": {
        "units": "mm before export; export scale = %.6f" % SCALE,
        "fingers": {k: {"phalanx_lengths": v["L"], "width": v["w"], "thickness": v["t"],
                        "splay_deg": v["splay"], "mcp": [v["x"], v["y"], v["z"]]} for k, v in F.items()},
        "thumb": {"phalanx_lengths_meta_prox_dist": th["L"], "width": th["w"], "thickness": th["t"],
                  "cmc": th["cmc"], "splay_deg": th["splay"], "palmar_tilt_deg": th["palmar_tilt"],
                  "roll_deg": th["roll"]},
        "taper_width_factors_mcp_pip_dip_tip": TP,
        "shell_bevel_ratio": P["shell_bevel_ratio"],
        "shell_bevel_segments": P["shell_bevel_segments"],
        "joint_band": P["band"],
        "cables": P["cables"],
        "palm": P["palm"],
        "connector": P["connector"],
        "palm_plates": {"count": len(seeds), "gap": ppl["gap"]},
    },
    "tags": ["cyberware", "hard-surface", "industrial", "armored", "grey-black-yellow",
             "red-light-strips", "braided-cables", "hex-plates", "procedural", "no-textures"],
    "stats": STATS,
    "replaces": [
        {"part": "phalanx shells (grey armored segments)", "anatomy": "phalanges (proximal, middle, distal)"},
        {"part": "joint bands + red light strips at PIP/DIP/IP", "anatomy": "interphalangeal joints"},
        {"part": "knuckle housings (MCP bands)", "anatomy": "metacarpophalangeal (MCP) joints"},
        {"part": "metacarpal shells", "anatomy": "metacarpal bones II-V"},
        {"part": "dorsal yellow braided cables", "anatomy": "extensor digitorum / extensor pollicis longus tendons"},
        {"part": "black X strap cage at wrist", "anatomy": "extensor retinaculum"},
        {"part": "dorsal hex plate (RIPPERDOC RD-H3)", "anatomy": "dorsal hand surface / dorsal venous network area"},
        {"part": "black palmar hex plates", "anatomy": "palmar aponeurosis (fascia), thenar & hypothenar muscles"},
        {"part": "hypothenar side plate", "anatomy": "hypothenar eminence / 5th metacarpal edge"},
        {"part": "thumb CMC housing + thumb metacarpal shell", "anatomy": "trapeziometacarpal (CMC) joint, 1st metacarpal"},
        {"part": "wrist core + side guards", "anatomy": "carpal bones, distal radius/ulna"},
        {"part": "connector ring with copper pins", "anatomy": "wrist / forearm interface (neural + power link)"},
    ],
    "rating": None,
}
os.makedirs(os.path.dirname(META), exist_ok=True)
with open(META, "w", encoding="utf-8") as fh:
    json.dump(meta, fh, indent=2)
    fh.write("\n")
print("RDH3_DONE", OUT_GLB)
