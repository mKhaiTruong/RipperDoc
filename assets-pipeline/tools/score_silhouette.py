"""Silhouette score: model glb vs ref sheet (IoU per view + proportions). Blender script.

  blender -b --factory-startup --python assets-pipeline/tools/score_silhouette.py -- \
      --glb frontend/public/models/cyber-hand-mk3.glb [--id rd-h3] \
      [--ref docs/design-refs/hand/hand_ver2_1.png] [--views dorsal,palm,side] [--out-dir DIR] [--self-test]

Ref sheet: 3 views left->right = dorsal, side, palm of a RIGHT hand on a uniform background.
Views are split by empty columns, masked by colour distance to the border colour (+ hole fill),
then MIRRORED (model is a LEFT hand). Model: glb imported, binary alpha masks rendered with
orthographic cameras (Cycles CPU, 1 sample): dorsal (from +back), palm (from palm), side (from
thumb side); fingers up. Both masks are cropped to their bbox, scaled to the same height (wrist
base -> middle fingertip = bbox height) and centred on a 256x256 canvas, then compared.
Proportions (from the normalized masks; see README): aspect = bbox width / length,
finger = middle-finger length / length, wrist = narrowest width in 60-90% of length / bbox width.
Writes <out-dir>/{ref,model,overlay}_<view>.png and score.json; prints "SILHOUETTE {...}" + one line.
--self-test: compare the ref against itself (must give IoU 1.0).
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
N = 256                      # normalized canvas size (px)
REF_ORDER = ["dorsal", "side", "palm"]


def arg(name, default=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a[a.index(name) + 1] if name in a else default


def flag(name):
    return "--" in sys.argv and name in sys.argv[sys.argv.index("--") + 1:]


# ------------------------------------------------------------------ image io (top-down arrays)
def load_rgba(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1]


def save_rgb(arr, path):
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr if arr.ndim == 3 else arr[..., None]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


# ------------------------------------------------------------------ mask helpers
def flood(seed, allowed):
    """Grow seed inside allowed (4-connectivity) until stable."""
    cur = seed & allowed
    while True:
        nxt = cur.copy()
        nxt[1:] |= cur[:-1]
        nxt[:-1] |= cur[1:]
        nxt[:, 1:] |= cur[:, :-1]
        nxt[:, :-1] |= cur[:, 1:]
        nxt &= allowed
        if (nxt == cur).all():
            return cur
        cur = nxt


def downsample(img, f):
    h, w = img.shape[:2]
    h, w = h - h % f, w - w % f
    return img[:h, :w].reshape(h // f, f, w // f, f, -1).mean(axis=(1, 3))


def ref_masks(path, thr=0.035):
    rgb = downsample(load_rgba(path)[..., :3], 2)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    fg = np.abs(rgb - bg).max(-1) > thr
    edge = np.zeros_like(fg)
    edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
    solid = ~flood(edge & ~fg, ~fg)                     # fill holes enclosed by the silhouette
    cols = solid.sum(0) > 2
    runs, x = [], 0
    while x < len(cols):
        if cols[x]:
            x1 = x
            while x1 < len(cols) and cols[x1]:
                x1 += 1
            runs.append((x, x1))
            x = x1
        else:
            x += 1
    runs = sorted(sorted(runs, key=lambda r: r[1] - r[0])[-3:])
    out = {}
    for name, (x0, x1) in zip(REF_ORDER, runs):
        m = np.zeros_like(solid)
        m[:, x0:x1] = solid[:, x0:x1]
        ys, xs = np.nonzero(m)
        seed = np.zeros_like(m)
        seed[ys[ys.argmin()], xs[ys.argmin()]] = True    # keep the component holding the top point
        big = flood(seed, m)
        out[name] = big[:, ::-1]                         # mirror: ref right hand -> left hand
    return out


def normalize(mask):
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = mask[y0:y1, x0:x1]
    h, w = crop.shape
    s = (N - 8) / h
    nh, nw = N - 8, max(1, min(N, int(round(w * s))))
    yi = np.minimum((np.arange(nh) / s).astype(int), h - 1)
    xi = np.minimum((np.arange(nw) / s).astype(int), w - 1)
    small = crop[yi][:, xi]
    can = np.zeros((N, N), bool)
    oy, ox = 4, (N - nw) // 2
    can[oy:oy + nh, ox:ox + nw] = small[:, :N]
    return can


def proportions(m):
    ys, xs = np.nonzero(m)
    top, bot = ys.min(), ys.max() + 1
    H = bot - top
    W = xs.max() + 1 - xs.min()
    # middle finger: follow the run under the topmost point downward until it widens (merges)
    xc = int(xs[ys == top].mean())
    widths, web = [], bot
    for y in range(top, top + int(0.6 * H)):
        row = m[y]
        if not row[xc]:
            break
        a = xc
        while a > 0 and row[a - 1]:
            a -= 1
        c = xc
        while c < len(row) - 1 and row[c + 1]:
            c += 1
        wdt = c - a + 1
        if len(widths) > 8 and wdt > 1.8 * float(np.median(widths)):
            web = y
            break
        widths.append(wdt)
        xc = (a + c) // 2
    rows = m[top + int(0.6 * H): top + int(0.9 * H)]
    wrist = min(int(r.sum()) for r in rows) if len(rows) else 0
    return {"aspect": round(W / H, 4), "finger": round((web - top) / H, 4), "wrist": round(wrist / W, 4)}


# ------------------------------------------------------------------ model masks
def model_masks(glb, views, tmp_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr, ext = (lo + hi) / 2, max(hi - lo)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    cd = bpy.data.cameras.new("cam")
    cd.type, cd.ortho_scale, cd.clip_end = 'ORTHO', ext * 1.08, 100
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # Blender frame after glTF import: dorsal +Z, fingers -Y, thumb -X (left hand)
    dirs = {"dorsal": Vector((0, 0, 1)), "palm": Vector((0, 0, -1)), "side": Vector((-1, 0, 0))}
    up = Vector((0, -1, 0))
    out = {}
    for v in views:
        pos = ctr + dirs[v] * ext * 3
        fwd = (ctr - pos).normalized()
        right = fwd.cross(up).normalized()
        cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, right.cross(fwd), -fwd)).transposed().to_4x4()
        p = os.path.join(tmp_dir, f"_raw_{v}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out[v] = load_rgba(p)[..., 3] > 0.5
        os.remove(p)
    return out


def main():
    rid = arg("--id", "rd-h3")
    ref = os.path.join(REPO, arg("--ref", "docs/design-refs/hand/hand_ver2_1.png"))
    views = arg("--views", "dorsal,palm,side").split(",")
    out_dir = os.path.abspath(arg("--out-dir", os.path.join(REPO, "assets-pipeline", "renders", rid, "masks")))
    os.makedirs(out_dir, exist_ok=True)
    R = ref_masks(ref)
    if flag("--self-test"):
        Mm = {v: R[v].copy() for v in views}
    else:
        Mm = model_masks(os.path.join(REPO, arg("--glb")) if not os.path.isabs(arg("--glb")) else arg("--glb"),
                         views, out_dir)
    res = {"id": rid, "glb": arg("--glb"), "ref": os.path.relpath(ref, REPO).replace("\\", "/"),
           "self_test": flag("--self-test"), "views": {}}
    for v in views:
        a, b = normalize(R[v]), normalize(Mm[v])
        iou = float((a & b).sum() / max(1, (a | b).sum()))
        res["views"][v] = {"iou": round(iou, 4), "ref": proportions(a), "model": proportions(b)}
        save_rgb(a.astype(np.float32), os.path.join(out_dir, f"ref_{v}.png"))
        save_rgb(b.astype(np.float32), os.path.join(out_dir, f"model_{v}.png"))
        ov = np.zeros((N, N, 3), np.float32)
        ov[..., 0], ov[..., 1] = a, b              # red = ref only, green = model only, yellow = both
        save_rgb(ov, os.path.join(out_dir, f"overlay_{v}.png"))
    vs = res["views"]
    res["iou_mean"] = round(sum(vs[v]["iou"] for v in views) / len(views), 4)
    with open(os.path.join(out_dir, "score.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print("SILHOUETTE", json.dumps(res))
    line = " ".join(f"{v}={vs[v]['iou']:.3f}" for v in views)
    pr = " ".join(f"{v}:{k}={vs[v]['ref'][k]:.2f}/{vs[v]['model'][k]:.2f}"
                  for v in views if v != "side" for k in ("aspect", "finger", "wrist"))
    print(f"SILHOUETTE_LINE {rid} IoU {line} mean={res['iou_mean']:.3f} | ref/model {pr}")


main()
