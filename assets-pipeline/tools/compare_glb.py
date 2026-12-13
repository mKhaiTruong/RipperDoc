"""Geometric comparison of two .glb files (numpy only; run with Blender's bundled Python).

  "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" \
      assets-pipeline/tools/compare_glb.py A.glb B.glb [--tol 1e-4] [--json]

Checks: triangle count, primitive count, node names + parent + TRS (pivots), world bbox,
and per primitive (matched by node name + material name) the vertex POSITION sets
(symmetric Hausdorff distance, local coords) and triangle counts. Exit 0 = equivalent.
"""
import json
import struct
import sys

import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(path):
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blen = struct.unpack("<I", data[off:off + 4])[0]
    binc = data[off + 8:off + 8 + blen]

    def acc(i):
        a = j["accessors"][i]
        bv = j["bufferViews"][a["bufferView"]]
        dt = np.dtype(CT[a["componentType"]])
        n = NC[a["type"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", 0) or dt.itemsize * n
        raw = np.frombuffer(binc, dtype=np.uint8, count=stride * (a["count"] - 1) + dt.itemsize * n, offset=start)
        out = np.lib.stride_tricks.as_strided(raw, shape=(a["count"], dt.itemsize * n), strides=(stride, 1))
        return np.ascontiguousarray(out).view(dt).reshape(a["count"], n)
    return j, acc


def trs(nd):
    if "matrix" in nd:
        return np.array(nd["matrix"], float).reshape(4, 4).T
    t = np.array(nd.get("translation", [0, 0, 0]), float)
    x, y, z, w = nd.get("rotation", [0, 0, 0, 1])
    s = np.array(nd.get("scale", [1, 1, 1]), float)
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def summarize(path):
    j, acc = load(path)
    nodes = j["nodes"]
    parent = {}
    for i, nd in enumerate(nodes):
        for c in nd.get("children", []):
            parent[c] = i
    world = {}

    def wm(i):
        if i not in world:
            world[i] = (wm(parent[i]) if i in parent else np.eye(4)) @ trs(nodes[i])
        return world[i]
    mats = [m.get("name", str(k)) for k, m in enumerate(j.get("materials", []))]
    info = {"nodes": {}, "prims": {}, "tris": 0, "nprims": 0}
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for i, nd in enumerate(nodes):
        name = nd.get("name", str(i))
        info["nodes"][name] = {"parent": nodes[parent[i]].get("name") if i in parent else None,
                               "local": trs(nd), "world": wm(i)}
        if "mesh" not in nd:
            continue
        for k, pr in enumerate(j["meshes"][nd["mesh"]]["primitives"]):
            pos = acc(pr["attributes"]["POSITION"]).astype(float)
            idx = acc(pr["indices"]).ravel() if "indices" in pr else np.arange(len(pos))
            key = f"{name}/{mats[pr['material']] if 'material' in pr else k}"
            info["prims"][key] = {"pos": pos, "tris": len(idx) // 3}
            info["tris"] += len(idx) // 3
            info["nprims"] += 1
            w = (wm(i) @ np.c_[pos, np.ones(len(pos))].T).T[:, :3]
            lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    info["bbox"] = (lo, hi)
    return info


def hausdorff(a, b, chunk=256):
    def one(p, q):
        best = 0.0
        for s in range(0, len(p), chunk):
            d = ((p[s:s + chunk, None, :] - q[None, :, :]) ** 2).sum(-1).min(1)
            best = max(best, float(np.sqrt(d.max())))
        return best
    return max(one(a, b), one(b, a))


def compare(pa, pb, tol=1e-4):
    A, B = summarize(pa), summarize(pb)
    res = {"ok": True, "issues": [], "triangles": [A["tris"], B["tris"]], "primitives": [A["nprims"], B["nprims"]]}

    def bad(msg):
        res["ok"] = False
        res["issues"].append(msg)
    if A["tris"] != B["tris"]:
        bad("triangle count differs")
    if A["nprims"] != B["nprims"]:
        bad("primitive count differs")
    if set(A["nodes"]) != set(B["nodes"]):
        bad("node names differ: %s" % sorted(set(A["nodes"]) ^ set(B["nodes"])))
    max_pivot = 0.0
    for n in set(A["nodes"]) & set(B["nodes"]):
        if A["nodes"][n]["parent"] != B["nodes"][n]["parent"]:
            bad(f"parent of {n} differs")
        max_pivot = max(max_pivot, float(np.abs(A["nodes"][n]["local"] - B["nodes"][n]["local"]).max()))
    res["max_node_matrix_diff"] = max_pivot
    if max_pivot > tol:
        bad("node transforms differ")
    bd = float(max(np.abs(A["bbox"][0] - B["bbox"][0]).max(), np.abs(A["bbox"][1] - B["bbox"][1]).max()))
    res["bbox_diff"] = bd
    if bd > tol:
        bad("bbox differs")
    if set(A["prims"]) != set(B["prims"]):
        bad("primitive keys differ: %s" % sorted(set(A["prims"]) ^ set(B["prims"])))
    worst = 0.0
    for k in sorted(set(A["prims"]) & set(B["prims"])):
        a, b = A["prims"][k], B["prims"][k]
        if a["tris"] != b["tris"]:
            bad(f"{k}: tris {a['tris']} vs {b['tris']}")
        ua, ub = np.unique(a["pos"], axis=0), np.unique(b["pos"], axis=0)
        h = hausdorff(ua, ub)
        worst = max(worst, h)
        if h > tol:
            bad(f"{k}: vertex set Hausdorff {h:.3g}")
    res["max_vertex_hausdorff"] = worst
    return res


if __name__ == "__main__":
    argv = sys.argv[1:]
    tol = float(argv[argv.index("--tol") + 1]) if "--tol" in argv else 1e-4
    files = [a for a in argv if a.endswith(".glb")]
    r = compare(files[0], files[1], tol)
    if "--json" in argv:
        print(json.dumps(r, indent=2))
    print("COMPARE_GLB %s tris=%s prims=%s node_diff=%.2e bbox_diff=%.2e vert_hausdorff=%.2e%s" % (
        "EQUIVALENT" if r["ok"] else "DIFFERENT", r["triangles"], r["primitives"], r["max_node_matrix_diff"],
        r["bbox_diff"], r["max_vertex_hausdorff"], "" if r["ok"] else " | " + "; ".join(r["issues"][:8])))
    sys.exit(0 if r["ok"] else 1)
